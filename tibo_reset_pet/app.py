"""Tk controller. Background workers exchange plain data with the UI thread."""

import queue
import threading
import time
import tkinter as tk
from collections import deque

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
        self.menu, self.languages = context_menu(self)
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
            self.panel.notice.config(text="本地保存失败，请检查目录权限和磁盘空间。")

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
        self.settings()
        self.request()

    def rebuild(self):
        self.panel.rebuild(self.history, self.language.get())
        self.render()

    def render(self):
        post = self.history.posts[self.current]
        language = self.language.get()
        tr = post.get(language)
        tag = classify(post["text"])["label"]
        self.panel.display(self.current, post, language, tag)
        suffix = tag or ("GPT" if tr else "")
        title = "Tibo" + ("   ·   " + suffix if suffix else "")
        title += "\n" + publication(post["ts"], compact=True)
        text = tr or (
            "正在翻译成" + language + "…"
            if (self.current, language) in self.pending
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

    def choose(self, key, fresh=False):
        self.current = key
        self.pet.reset()
        self.reacted = False
        self.render()
        self.react(fresh)
        if self.auto.get():
            self.request()

    def step(self, delta):
        keys = self.history.ids()
        self.choose(keys[(keys.index(self.current) + delta) % len(keys)])

    def request(self):
        language = self.language.get()
        job = self.current, language
        post = self.history.posts[self.current]
        if (
            self.offline
            or language == TRANSLATION["source_language"]
            or job in self.pending
            or post.get(language)
        ):
            return
        self.pending.add(job)
        self.panel.notice.config(text="正在调用 Codex…")
        self.render()
        self.jobs.put((self.current, language, post["text"]))

    def translate_worker(self):
        while True:
            key, language, text = self.jobs.get()
            try:
                result = translate(text, language)
            except Exception:
                result = ""
            self.inbox.put(("translation", (key, language, result)))

    def translated(self, key, language, text):
        self.pending.discard((key, language))
        if text:
            self.history.posts[key][language] = text
            self.persist()
            self.panel.notice.config(text="已收到译文  ·  " + language)
            self.rebuild()
            if key == self.current:
                self.react()
        else:
            self.panel.notice.config(
                text="翻译失败，请检查 Codex 登录、网络和剩余额度。"
            )
            self.render()

    def sync(self):
        if self.offline or self.busy:
            return
        self.busy = True
        self.panel.status.config(text="正在同步 X 公开动态…")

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
            self.panel.status.config(text="同步失败 · 显示本地记录，稍后自动重试")
            return
        self.alerts.extend(self.history.merge(data))
        self.persist()
        self.rebuild()
        self.panel.status.config(
            text=f"上次同步 {time.strftime('%H:%M:%S')}   ·   {len(self.history.posts)} 条   ·   每 {FEED['poll_seconds'] / 60:g} 分钟检查，源可能延迟"
        )
        if self.alert_timer is None:
            self.show_next()

    def pump(self):
        while not self.inbox.empty():
            kind, data = self.inbox.get_nowait()
            if kind == "rss":
                self.received(data)
            else:
                self.translated(*data)
        self.root.after(UI["queue_ms"], self.pump)
