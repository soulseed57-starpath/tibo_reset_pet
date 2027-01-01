import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from tibo_reset_pet.storage import History


@unittest.skipUnless(sys.platform == "win32", "Windows UI")
class WindowsTests(unittest.TestCase):
    def test_full_post_replaces_in_flight_preview(self):
        import tkinter as tk

        from tibo_reset_pet.app import App

        with tempfile.TemporaryDirectory() as folder:
            root = tk.Tk()
            self.addCleanup(root.destroy)
            app = App(root, History(folder), offline=True)
            key = app.current
            app.toggle_bubbles()
            app.offline = False
            app.history.posts[key] = dict(text="Shi…", ts=1)
            app.request()
            full = "Shipping now.\n" * 50 + "Last paragraph."
            app.received({key: dict(text=full, ts=1)})
            self.assertEqual(app.jobs.get_nowait(), (key, "简体中文", "Shi…"))
            self.assertEqual(app.jobs.get_nowait(), (key, "简体中文", full))
            app.translated(key, "简体中文", "旧译文", source="Shi…")
            app.request()
            self.assertTrue(app.jobs.empty())
            self.assertNotIn("简体中文", app.history.posts[key])
            app.translated(key, "简体中文", "完整译文", source=full)
            app.panel.open()
            root.update()
            detail = app.panel.detail
            self.assertIn("完整译文", detail.get("1.0", "end"))
            self.assertIn("Last paragraph.", detail.get("1.0", "end"))
            self.assertLess(detail.yview()[1], 1)
            detail.yview_moveto(1)
            self.assertEqual(detail.yview()[1], 1)
            self.assertEqual(History(folder).posts[key]["简体中文"], "完整译文")

    def test_login_and_sync_menu(self):
        import tkinter as tk

        from tibo_reset_pet.app import App
        from tibo_reset_pet.codex_cli import CodexError

        with tempfile.TemporaryDirectory() as folder:
            root = tk.Tk()
            self.addCleanup(root.destroy)
            app = App(root, History(folder), offline=True)
            app.offline = False
            app.auto.set(False)
            app.sync = Mock()
            app.history.posts[app.current].pop("简体中文", None)
            self.assertTrue(app.panel.detail.bind("<Button-3>"))
            with (
                patch("tibo_reset_pet.app.ensure_login") as login,
                patch("tibo_reset_pet.app.threading.Thread") as thread,
                patch.object(root, "after"),
            ):
                thread.return_value.start.side_effect = lambda: thread.call_args.kwargs["target"]()
                login.side_effect = CodexError("无法检查 Codex 登录状态")
                app.menu.invoke("Codex 登录并同步")
                app.pump()
                self.assertIn("无法检查", app.panel.account.cget("text"))
                app.sync.assert_not_called()
                self.assertTrue(app.jobs.empty())
                login.side_effect = lambda browser: browser()
                app.menu.invoke("Codex 登录并同步")
                app.menu.invoke("Codex 登录并同步")
                app.pump()
                app.sync.assert_called_once()
                self.assertEqual(login.call_count, 2)
                self.assertEqual(app.jobs.qsize(), 1)
                self.assertIn("已登录", app.panel.account.cget("text"))
                app.translated(app.current, "简体中文", "译文")
                app.menu.invoke("Codex 登录并同步")
                app.pump()
                self.assertEqual(app.jobs.qsize(), 1)
                app.languages.invoke("English")
                self.assertEqual(app.panel.account.cget("text"), "Signed in to Codex")

    def test_closed_bubble_reaches_top_right(self):
        import tkinter as tk

        from tibo_reset_pet.app import App
        from tibo_reset_pet.settings import UI

        with tempfile.TemporaryDirectory() as folder:
            root = tk.Tk()
            self.addCleanup(root.destroy)
            app = App(root, History(folder), offline=True)
            root.update()
            pet = app.pet
            app.toggle_bubbles()
            root.update()
            sw = root.winfo_screenwidth()
            for event in ("<Motion>", "<ButtonPress-1>"):
                pet.c.event_generate(event, x=166, y=316)
            for event in ("<B1-Motion>", "<ButtonRelease-1>"):
                pet.c.event_generate(event, x=166, y=316, rootx=sw - 1, rooty=0)
                root.update()

            def check_corner():
                root.update()
                self.assertEqual(root.winfo_y(), 0)
                self.assertEqual(root.winfo_x() + root.winfo_width(), sw)
                self.assertLess(root.winfo_width(), 160)
                self.assertLess(root.winfo_height(), 230)
                self.assertEqual(pet.c.winfo_rooty() + pet.idle_bounds[1], 0)
                self.assertEqual(pet.c.winfo_rootx() + pet.idle_bounds[2], sw)

            check_corner()
            app.toggle_bubbles()
            root.update()
            self.assertTrue(pet.bubble_window.winfo_viewable())
            self.assertEqual(pet.bubble_window.winfo_x() + UI["window"][0], sw)
            self.assertEqual(pet.bubble_window.winfo_y(), 0)
            self.assertLess(root.winfo_width(), 160)
            app.toggle_bubbles()
            check_corner()
            pet.play("动作预览")
            root.update()
            pet.reset()
            check_corner()
            self.doCleanups()
            root = tk.Tk()
            self.addCleanup(root.destroy)
            pet = App(root, History(folder), offline=True).pet
            check_corner()

    def test_pet(self):
        import tkinter as tk

        from tibo_reset_pet.app import App

        with tempfile.TemporaryDirectory() as folder:
            root = tk.Tk()
            self.addCleanup(root.destroy)
            app = App(root, History(folder), offline=True)
            root.update()
            canvas = app.pet.bubble_canvas
            with patch("tibo_reset_pet.pet.time.time", return_value=1798594623):
                app.render()
                header, clocks, footer, body = [
                    obj for obj in canvas.find_withtag("bubble")
                    if canvas.type(obj) == "text"
                ]
                self.assertIn("00:22:57", canvas.itemcget(footer, "text"))
                self.assertIn("美西 12-29 17:37:03", canvas.itemcget(clocks, "text"))
                self.assertIn("本地 ", canvas.itemcget(clocks, "text"))
                self.assertLess(canvas.bbox(footer)[2], canvas.bbox(clocks)[0])
                self.assertLess(canvas.bbox(header)[2], 328)
                self.assertLess(canvas.bbox(body)[3], canvas.bbox(footer)[1])
                self.assertIsNotNone(app.pet.countdown)
            with patch("tibo_reset_pet.pet.time.time", return_value=1798596001):
                app.render()
                self.assertIsNotNone(app.pet.countdown)

            def click(widget, y):
                for event in ("<Motion>", "<ButtonPress-1>", "<ButtonRelease-1>"):
                    widget.event_generate(event, x=166, y=y)
                root.update()

            changes = []
            root.bind("<Configure>", lambda e: changes.append(e.widget))
            click(app.pet.c, 270)
            self.assertFalse(canvas.winfo_viewable())
            self.assertIsNone(app.pet.countdown)
            self.assertFalse(canvas.find_withtag("bubble"))
            self.assertFalse(History(folder).state["bubbles"])
            click(app.pet.c, 355)
            self.assertTrue(canvas.winfo_viewable())
            self.assertNotIn(root, changes)
            self.assertNotIn(app.pet.c, changes)
            self.assertTrue(canvas.find_withtag("bubble"))
            self.assertFalse(app.panel.window.winfo_viewable())
            app.pet.c.event_generate("<ButtonPress-1>", x=166, y=355)
            app.pet.c.event_generate("<B1-Motion>", x=146, y=355)
            app.pet.c.event_generate("<ButtonRelease-1>", x=146, y=355)
            root.update()
            self.assertEqual(canvas.winfo_rootx(), app.pet.c.winfo_rootx())
            self.assertTrue(app.bubbles.get())
            self.assertIn("pos", app.history.state)
            click(canvas, 85)
            self.assertTrue(app.panel.window.winfo_viewable())
            app.panel.open()
            root.update()
            self.assertTrue(app.pet.c.bind("<Button-3>"))
            app.languages.invoke("English")
            self.assertEqual(app.language.get(), "English")
            app.languages.invoke("简体中文")
            app.menu.invoke("显示消息气泡")
            self.assertFalse(canvas.find_withtag("bubble"))
            app.menu.invoke("显示消息气泡")
            self.assertTrue(canvas.find_withtag("bubble"))
            app.panel.search.set("#额度")
            self.assertTrue(app.panel.visible)
            app.received(None)
            self.assertIn("失败", app.panel.status.cget("text"))
            app.pet.play = Mock()
            fresh = {"9999999999999999999": dict(text="Hello", ts=1)}
            app.received(fresh)
            app.received(fresh)
            self.assertTrue(any(
                "美西 " in canvas.itemcget(item, "text")
                for item in canvas.find_withtag("bubble") if canvas.type(item) == "text"
            ))
            app.pet.play.assert_called_once()
            app.choose(app.history.ids()[6])
            self.assertFalse(app.reacted)
            app.translated(app.current, "简体中文", "按下按钮")
            self.assertTrue(app.reacted)
            self.assertIn("按下按钮", app.panel.detail.get("1.0", "end"))
            app.offline = False
            app.request()
            self.assertTrue(app.jobs.empty())
            app.language.set("日本語")
            app.request()
            app.request()
            self.assertEqual(app.jobs.qsize(), 1)
