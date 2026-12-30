import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from tibo_reset_pet.storage import History


@unittest.skipUnless(sys.platform == "win32", "Windows UI")
class WindowsTests(unittest.TestCase):
    def test_pet(self):
        import tkinter as tk

        from tibo_reset_pet.app import App

        with tempfile.TemporaryDirectory() as folder:
            root = tk.Tk()
            self.addCleanup(root.destroy)
            app = App(root, History(folder), offline=True)
            root.update()
            canvas = app.pet.c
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

            def click(y):
                for event in ("<Motion>", "<ButtonPress-1>", "<ButtonRelease-1>"):
                    canvas.event_generate(event, x=166, y=y)
                root.update()

            click(270)
            self.assertIsNone(app.pet.countdown)
            self.assertFalse(canvas.find_withtag("bubble"))
            self.assertFalse(History(folder).state["bubbles"])
            click(355)
            self.assertTrue(canvas.find_withtag("bubble"))
            self.assertFalse(app.panel.window.winfo_viewable())
            canvas.event_generate("<ButtonPress-1>", x=166, y=355)
            canvas.event_generate("<B1-Motion>", x=146, y=355)
            canvas.event_generate("<ButtonRelease-1>", x=146, y=355)
            root.update()
            self.assertTrue(app.bubbles.get())
            self.assertIn("pos", app.history.state)
            click(85)
            self.assertTrue(app.panel.window.winfo_viewable())
            app.panel.open()
            root.update()
            self.assertTrue(app.pet.c.bind("<Button-3>"))
            app.languages.invoke("English")
            self.assertEqual(app.language.get(), "English")
            app.languages.invoke("简体中文")
            app.menu.invoke("显示消息气泡")
            self.assertFalse(app.pet.c.find_withtag("bubble"))
            app.menu.invoke("显示消息气泡")
            self.assertTrue(app.pet.c.find_withtag("bubble"))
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
