"""Searchable post history and the pet's single context menu."""

import tkinter as tk
import webbrowser
from datetime import datetime
from tkinter import ttk

from .detector import classify, quota_related
from .feed import link
from .pet import font
from .post_time import publication
from .settings import FEED, PROFILE, TRANSLATION, UI


def date(post):
    return datetime.fromtimestamp(post["ts"]).strftime("%Y-%m-%d %H:%M")


class Panel:
    def __init__(self, root, choose):
        panel = self.window = tk.Toplevel(root)
        panel.withdraw()
        panel.title("Tibo Reset Pet   /   动态记录")
        panel.attributes("-topmost", UI["topmost"])
        paper, green, ink = UI["paper"], UI["accent"], UI["ink"]
        panel.configure(bg=paper)
        w, h = UI["panel_size"]
        panel.geometry(
            f"{w}x{min(h, root.winfo_screenheight() - 100)}+{max(0, root.winfo_screenwidth() - w - 370)}+30"
        )
        panel.protocol("WM_DELETE_WINDOW", panel.withdraw)

        def bar():
            f = tk.Frame(panel, bg=paper)
            f.pack(fill="x", padx=18, pady=5)
            return f

        def label(parent, text, size=10, col=ink):
            widget = tk.Label(
                parent, text=text, font=font(size, True), fg=col, bg=paper
            )
            widget.pack(side="left")
            return widget

        def btn(parent, title, callback):
            b = tk.Button(
                parent,
                text=title,
                font=font(10, True),
                command=callback,
                relief="flat",
                bg=UI["soft"],
                fg=green,
                cursor="hand2",
                padx=10,
                pady=4,
            )
            b.pack(side="right", padx=3)

        top = bar()
        label(top, "Tibo", 19)
        label(top, f"   @{FEED['handle']}   /   X", 10, green)
        self.status = label(bar(), "正在读取本地记录", 9, green)
        self.search = tk.StringVar()
        f = bar()
        label(f, "搜索  ")
        tk.Entry(f, textvariable=self.search, relief="solid", bd=1, font=font(11)).pack(
            side="left", fill="x", expand=True
        )
        btn(f, "额度", lambda: self.search.set("#额度"))
        btn(f, "全部", lambda: self.search.set(""))
        f = bar()
        self.listbox = tk.Listbox(
            f,
            height=UI["list_rows"],
            font=font(),
            bg=UI["list_bg"],
            fg=ink,
            selectbackground=green,
            selectforeground="white",
            highlightthickness=0,
            bd=0,
            activestyle="none",
            exportselection=False,
        )
        scroll = ttk.Scrollbar(f, command=self.listbox.yview)
        scroll.pack(side="right", fill="y")
        self.listbox.configure(yscrollcommand=scroll.set)
        self.listbox.pack(fill="x")
        f = bar()
        self.stamp = label(f, "", 10, green)
        btn(f, "原帖 ↗", lambda: webbrowser.open(link(self.current)))
        self.notice = label(
            bar(), "翻译使用本机 Codex 额度，译文保存在本地。", 9, green
        )
        self.detail = tk.Text(
            panel,
            wrap="word",
            font=font(11),
            padx=14,
            pady=12,
            spacing2=5,
            bd=0,
            bg="white",
            fg=ink,
        )
        self.detail.pack(fill="both", expand=True, padx=18, pady=(0, 15))
        self.detail.tag_config("head", foreground=green, font=font(10, True))
        self.visible = []

        def pick(event):
            selection = self.listbox.curselection()
            if selection:
                choose(self.visible[selection[0]])

        self.listbox.bind("<<ListboxSelect>>", pick)

    def open(self):
        self.window.deiconify()
        self.window.lift()
        self.mark()

    def rebuild(self, history, language):
        query = self.search.get().strip().casefold()
        self.visible.clear()
        self.listbox.delete(0, "end")
        for key in history.ids():
            post = history.posts[key]
            original = post["text"]
            text = post.get(language, original)
            if query == "#额度":
                if not quota_related(original):
                    continue
            elif query not in (text + " " + original).casefold():
                continue
            self.visible.append(key)
            tag = classify(original)["label"]
            prefix = f"【{tag}】" if tag else ""
            self.listbox.insert(
                "end",
                f"  {date(post)[5:]}  "
                + prefix
                + text.replace("\n", " ")[: UI["preview_chars"]],
            )

    def mark(self):
        self.listbox.selection_clear(0, "end")
        if self.current in self.visible:
            n = self.visible.index(self.current)
            self.listbox.selection_set(n)
            self.listbox.see(n)

    def display(self, key, post, language, tag):
        self.current = key
        self.stamp.config(text=publication(post["ts"]) + "    " + tag, justify="left")
        self.detail.config(state="normal")
        self.detail.delete("1.0", "end")
        if post.get(language):
            self.detail.insert("end", language + "   ·   GPT\n", "head")
            self.detail.insert("end", post[language] + "\n\n")
        self.detail.insert("end", "原文   /   X\n", "head")
        self.detail.insert("end", post["text"])
        self.detail.config(state="disabled")
        self.mark()


def context_menu(app):
    def new(parent):
        return tk.Menu(
            parent,
            tearoff=False,
            font=font(),
            bg=UI["paper"],
            fg=UI["ink"],
            activebackground=UI["accent"],
            activeforeground="white",
        )

    menu = new(app.root)
    languages = new(menu)
    for language in TRANSLATION["languages"]:
        languages.add_radiobutton(
            label=language,
            variable=app.language,
            value=language,
            command=app.change_language,
        )
    menu.add_command(label="动态列表", command=app.panel.open)
    menu.add_command(label="立即刷新", command=app.sync)
    menu.add_separator()
    menu.add_command(label="上一条", command=lambda: app.step(1))
    menu.add_command(label="下一条", command=lambda: app.step(-1))
    menu.add_command(label="回到最新", command=lambda: app.choose(app.history.ids()[0]))
    menu.add_separator()
    menu.add_cascade(label="翻译语言", menu=languages)
    language_index = menu.index("end")
    menu.add_command(label="翻译当前动态", command=app.request)
    menu.add_checkbutton(label="自动翻译新帖", variable=app.auto, command=app.settings)
    menu.add_separator()
    menu.add_checkbutton(
        label="显示消息气泡", variable=app.bubbles, command=app.settings
    )
    menu.add_command(label="预览双手按压", command=lambda: app.pet.play("动作预览"))
    menu.add_command(label="打开 Tibo 主页", command=lambda: webbrowser.open(PROFILE))
    menu.add_separator()
    menu.add_command(label="退出桌宠", command=app.root.destroy)

    def popup(event):
        menu.entryconfigure(language_index, label="翻译语言  ·  " + app.language.get())
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    app.pet.c.bind("<Button-3>", popup)
    app.pet.bubble_canvas.bind("<Button-3>", popup)
    return menu, languages
