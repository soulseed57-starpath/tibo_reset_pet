"""Tk controller. Background workers exchange plain data with the UI thread."""

import queue
import threading
import time
import tkinter as tk
from collections import deque

from .codex_cli import CodexError, ensure_login
from .detector import classify, reaction
from .feed import fetch
from .panel import Panel, context_menu
from .pet import Pet
from .post_time import publication, schedule
from .settings import FEED, TRANSLATION, UI
from .translation import translate


class App:
    def __init__(self, root, history, offline=False, record=False):
        self.root = root
        self.history = history
        self.offline = offline
        state = history.state
        language = state.get("lang", TRANSLATION["language"])
        if language not in TRANSLATION["languages"]:
            language = TRANSLATION["language"]
        self.language = tk.StringVar(root, value=language)
        self.auto = tk.BooleanVar(
            root, value=state.get("auto", TRANSLATION["automatic"])
        )
        self.bubbles = tk.BooleanVar(root, value=state.get("bubbles", UI["bubbles"]))
        self.current = history.ids()[0]
        self.reacted = False
        self.busy = False
        self.signing_in = False
        self.inbox = queue.Queue()
        self.jobs = queue.Queue()
        self.pending = set()
        self.alerts = deque()
        self.alert_timer = None
        self.panel = Panel(root, self.choose)
        self.pet = Pet(
            root,
            state.get("pos"),
            self.save_position,
            self.panel.open,
            self.toggle_bubbles,
            record,
        )
        self.menu, self.languages, self.localize_menu = context_menu(self)
        self.panel.localize(language)
        self.localize_menu()
        self.panel.search.trace_add("write", lambda *_: self.rebuild())
        self.rebuild()
        if not offline:
            threading.Thread(target=self.translate_worker, daemon=True).start()
            if self.auto.get():
                self.request()
            self.pump()
            self.poll()

    def persist(self):
        try:
            self.history.save()
        except OSError:
            self.panel.set_notice("本地保存失败，请检查目录权限和磁盘空间。")

    def save_position(self, pos):
        self.history.state["pos"] = pos
        self.persist()

    def toggle_bubbles(self):
        self.bubbles.set(not self.bubbles.get())
        self.history.state["bubbles"] = self.bubbles.get()
        self.persist()
        self.render()

    def settings(self):
        self.history.state.update(
            lang=self.language.get(), auto=self.auto.get(), bubbles=self.bubbles.get()
        )
        self.persist()
        self.rebuild()

    def change_language(self):
        language = self.language.get()
        self.panel.localize(language)
        self.localize_menu()
        self.update_notice()
        self.settings()
        self.request()

    def rebuild(self):
        self.panel.rebuild(self.history, self.language.get())
        self.render()

    def render(self):
        post = self.history.posts[self.current]
        language = self.language.get()
        tr = post.get(language)
        tag = self.panel.tr(classify(post["text"])["label"])
        self.panel.display(self.current, post, language, tag)
        suffix = tag or ("GPT" if tr else "")
        title = "Tibo" + ("   ·   " + suffix if suffix else "")
        title += "\n" + publication(post["ts"], compact=True, language=language)
        text = tr or (
            self.panel.tr("正在翻译成{lang}…", lang=language)
            if self.translation_job() in self.pending
            else post["text"]
        )
        self.pet.bubble(
            title if self.bubbles.get() else "", text.strip(), language, schedule(post)
        )

    def react(self, fresh=False):
        if self.reacted:
            return
        message = reaction(self.history.posts[self.current], fresh)
        if message:
            self.reacted = True
            self.pet.play(message)

    def update_notice(self):
        language = self.language.get()
        if self.translation_job() in self.pending:
            self.panel.set_notice("正在调用 Codex…")
        elif self.history.posts[self.current].get(language):
            self.panel.set_notice("已收到译文")
        else:
            self.panel.set_notice("翻译使用本机 Codex 额度，译文保存在本地。")

    def choose(self, key, fresh=False):
        self.current = key
        self.update_notice()
        self.pet.reset()
        self.reacted = False
        self.render()
        self.react(fresh)
        if self.auto.get():
            self.request()

    def step(self, delta):
        keys = self.history.ids()
        self.choose(keys[(keys.index(self.current) + delta) % len(keys)])

    def translation_job(self):
        key = self.current
        return key, self.language.get(), self.history.posts[key]["text"]

    def request(self):
        job = self.translation_job()
        key, language, _ = job
        if (
            self.offline
            or language == TRANSLATION["source_language"]
            or job in self.pending
            or self.history.posts[key].get(language)
        ):
            return
        self.pending.add(job)
        self.panel.set_notice("正在调用 Codex…")
        self.render()
        self.jobs.put(job)

    def translate_worker(self):
        while True:
            key, language, text = self.jobs.get()
            error = None
            try:
                result = translate(text, language)
            except CodexError as exc:
                result, error = "", str(exc)
            except Exception:
                result = ""
            self.inbox.put(("translation", (key, language, result, error, text)))

    def translated(self, key, language, text, error=None, source=None):
        current_text = self.history.posts[key]["text"]
        if source is None:
            source = current_text
        self.pending.discard((key, language, source))
        if current_text != source:
            return
        if text:
            self.history.posts[key][language] = text
            self.persist()
            if language == self.language.get() and key == self.current:
                self.panel.set_notice("已收到译文")
            self.rebuild()
            if key == self.current:
                self.react()
        elif language == self.language.get() and key == self.current:
            self.panel.set_notice(error or "翻译失败，请重试或检查 Codex CLI。")
            self.render()

    def login_and_sync(self):
        self.panel.open()
        if self.offline or self.signing_in:
            return
        self.signing_in = True
        self.panel.set_account("正在检查 Codex 登录状态…")

        def browser():
            self.inbox.put(("browser", None))

        def run():
            try:
                ensure_login(browser)
            except CodexError as exc:
                error = str(exc)
            except Exception:
                error = "登录未完成，请重试或运行 codex login"
            else:
                error = None
            self.inbox.put(("login", error))

        threading.Thread(target=run, daemon=True).start()

    def login_finished(self, error):
        self.signing_in = False
        if error:
            self.panel.set_account(error)
            return
        self.panel.set_account("Codex 已登录")
        self.sync()
        self.request()

    def sync(self):
        if self.offline or self.busy:
            return
        self.busy = True
        self.panel.set_status("正在同步 X 公开动态…")

        def run():
            try:
                data = fetch()
            except Exception:
                data = None
            self.inbox.put(("rss", data))

        threading.Thread(target=run, daemon=True).start()

    def poll(self):
        self.sync()
        self.root.after(FEED["poll_seconds"] * 1000, self.poll)

    def show_next(self):
        self.alert_timer = None
        if self.alerts:
            self.choose(self.alerts.popleft(), fresh=True)
            self.alert_timer = self.root.after(
                UI["alert_seconds"] * 1000, self.show_next
            )

    def received(self, data):
        self.busy = False
        if not data:
            self.panel.set_status("同步失败 · 显示本地记录，稍后自动重试")
            return
        previous = self.translation_job()
        self.alerts.extend(self.history.merge(data))
        self.persist()
        self.rebuild()
        self.panel.set_status(
            "上次同步 {time} · {count} 条 · 每 {minutes} 分钟检查，源可能延迟",
            time=time.strftime("%H:%M:%S"),
            count=len(self.history.posts),
            minutes=f"{FEED['poll_seconds'] / 60:g}",
        )
        if self.alert_timer is None:
            self.show_next()
        if self.current == previous[0] and self.translation_job() != previous:
            self.update_notice()
            if self.auto.get() or previous in self.pending:
                self.request()

    def pump(self):
        while not self.inbox.empty():
            kind, data = self.inbox.get_nowait()
            if kind == "rss":
                self.received(data)
            elif kind == "browser":
                self.panel.set_account("请在浏览器中完成 Codex 登录")
            elif kind == "login":
                self.login_finished(data)
            else:
                self.translated(*data)
        self.root.after(UI["queue_ms"], self.pump)
