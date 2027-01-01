import argparse
import ctypes
import tempfile
import time

from .feed import fetch, link
from .i18n import DEFAULT, translate_ui
from .post_time import publication, schedule
from .settings import FEED
from .storage import History


def latest(history):
    language = history.state.get("lang", DEFAULT)
    try:
        history.merge(fetch())
        print("Public feed · local time")
    except Exception:
        print("Offline cache · local time")
    for key in history.ids()[: FEED["latest_count"]]:
        post = history.posts[key]
        print(
            publication(post["ts"], language=language),
            link(key),
            post["text"],
        )
        event = schedule(post)
        if event:
            print(f"{translate_ui(language, '公告时间')} {event.target:%Y-%m-%d %H:%M %Z}")
            print(event.display(time.time(), language))


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    for arg in ["latest", "test", "preview"]:
        group.add_argument("--" + arg, action="store_true")
    args = parser.parse_args()
    if args.latest:
        latest(History())
        return
    import tkinter as tk

    from .app import App

    if args.test:
        with tempfile.TemporaryDirectory() as folder:
            root = tk.Tk()
            try:
                app = App(root, History(folder), offline=True)
                app.panel.open()
                app.step(1)
                app.pet.play("动作预览")
                root.update()
                if not app.pet.c.bind("<Button-3>") or not app.panel.visible:
                    raise RuntimeError("UI smoke test failed")
            finally:
                root.destroy()
        return
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.restype = ctypes.c_void_p
    kernel.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
    handle = kernel.CreateMutexW(None, False, "Local\\TiboDesk")
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        if ctypes.get_last_error() == 183:
            return
        root = tk.Tk()
        app = App(root, History())
        if args.preview:
            root.after(700, app.pet.play, "动作预览")
        root.mainloop()
    finally:
        kernel.CloseHandle(ctypes.c_void_p(handle))


if __name__ == "__main__":
    main()
