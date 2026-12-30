"""Render the actual pet using an isolated history, without RSS or Codex calls."""

import tempfile
import tkinter as tk
from pathlib import Path

from PIL import Image, ImageColor, ImageGrab

from tibo_reset_pet.app import App
from tibo_reset_pet.settings import ANIMATION, UI
from tibo_reset_pet.storage import History


def record(target):
    with tempfile.TemporaryDirectory() as folder:
        root = tk.Tk()
        app = App(root, History(folder), offline=True, record=True)
        app.bubbles.set(True)
        frames = []
        durations = []
        key = ImageColor.getrgb(UI["transparent"])

        def snap(delay):
            root.update_idletasks()
            rgb = ImageGrab.grab(window=app.pet.c.winfo_id()).convert("RGB")
            if rgb.getpixel((0, 0)) != key:
                raise RuntimeError("Cannot capture the pet window")
            frame = rgb.quantize(colors=255, dither=Image.Dither.NONE)
            mask = Image.new("L", rgb.size)
            pixels = (
                rgb.get_flattened_data()
                if hasattr(rgb, "get_flattened_data")
                else rgb.getdata()
            )
            mask.putdata([255 if pixel == key else 0 for pixel in pixels])
            frame.paste(255, mask=mask)
            frame.info["transparency"] = 255
            frames.append(frame)
            durations.append(delay * ANIMATION["demo_slowdown"])

        def finish():
            snap(250)
            frames[0].save(
                target,
                save_all=True,
                append_images=frames[1:],
                duration=durations,
                loop=0,
                disposal=2,
                transparency=255,
                background=255,
                optimize=False,
            )
            root.quit()

        def start():
            app.choose(app.history.ids()[5])
            snap(750)
            app.pet.on_frame = snap
            app.pet.on_finish = finish
            app.choose(app.history.ids()[4])
            if not app.reacted:
                app.pet.play("动作预览")

        root.after(250, start)
        root.after(30000, root.quit)
        root.mainloop()
        root.destroy()
        if len(frames) != len(ANIMATION["beats"]) + 2:
            raise RuntimeError("Incomplete animation")


if __name__ == "__main__":
    record(Path(__file__).with_name("Demo.gif"))
