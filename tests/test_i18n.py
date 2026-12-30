import sys
import tempfile
import unittest
from string import Formatter
from unittest.mock import patch

from tibo_reset_pet.i18n import MESSAGES
from tibo_reset_pet.settings import DETECTION, TRANSLATION
from tibo_reset_pet.storage import History


class TranslationTests(unittest.TestCase):
    def test_catalog(self):
        def fields(text):
            return sorted(name for _, name, _, _ in Formatter().parse(text) if name)

        for rule in DETECTION["rules"]:
            self.assertIn(rule["label"], MESSAGES)
        for key, row in MESSAGES.items():
            self.assertEqual(set(row), set(TRANSLATION["languages"]))
            for text in row.values():
                self.assertTrue(text, key)
                self.assertEqual(fields(key), fields(text))

    @unittest.skipUnless(sys.platform == "win32", "Windows UI")
    def test_switch_open_panel(self):
        import tkinter as tk

        from tibo_reset_pet.app import App

        with tempfile.TemporaryDirectory() as folder:
            root = tk.Tk()
            self.addCleanup(root.destroy)
            app = App(root, History(folder), offline=True)
            self.addCleanup(app.pet.reset)
            self.addCleanup(app.toggle_bubbles)
            panel = app.panel
            panel.open()
            app.received(dict(app.history.posts))
            panel.search.set("#额度")
            visible = panel.visible.copy()
            canvas = app.pet.bubble_canvas
            for language in TRANSLATION["languages"]:
                with self.subTest(language=language), patch(
                    "tibo_reset_pet.pet.time.time", return_value=1798594623
                ):
                    app.languages.invoke(language)
                    root.update_idletasks()
                    self.assertEqual(panel.visible, visible)
                    self.assertIn(MESSAGES["动态记录"][language], panel.window.title())
                    self.assertEqual(app.menu.entrycget(0, "label"), MESSAGES["动态列表"][language])
                    self.assertEqual(panel.search.get(), "#" + MESSAGES["额度"][language])
                    self.assertIn(MESSAGES["原文"][language], panel.detail.get("1.0", "end"))
                    self.assertIn(MESSAGES["美西参考"][language], panel.stamp.cget("text"))
                    self.assertIn(MESSAGES["正在生效"][language], panel.listbox.get(0))
                    header, clocks, footer, body = [
                        item for item in canvas.find_withtag("bubble")
                        if canvas.type(item) == "text"
                    ]
                    self.assertLess(canvas.bbox(header)[2], 328)
                    self.assertLess(canvas.bbox(footer)[2], canvas.bbox(clocks)[0])
                    self.assertLess(canvas.bbox(body)[3], canvas.bbox(footer)[1])
                    self.assertIn(MESSAGES["倒计时"][language], canvas.itemcget(footer, "text"))
            app.languages.invoke("한국어")
            self.assertIn("마지막 동기화", panel.status.cget("text"))
            app.translated(app.current, "简体中文", "旧任务")
            self.assertNotIn("简体中文", panel.notice.cget("text"))
            app.received(None)
            self.assertIn("동기화 실패", panel.status.cget("text"))
            self.assertEqual(History(folder).state["lang"], "한국어")
