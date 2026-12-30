"""Transparent pet window. The renderer can also emit frames for the demo."""

import math
import re
import time
import tkinter as tk
from tkinter.font import Font

from PIL import Image, ImageTk

from .i18n import DEFAULT, translate_ui
from .post_time import live_clocks
from .settings import ANIMATION as anim
from .settings import ASSETS, UI


def font(size=10, bold=False):
    return (UI["font"], size, "bold" if bold else "normal")


def wrap_chinese(text, measure):
    lines = []
    line = ""
    for word in re.findall(r"[0-9]+ ?[点时分天]?|[a-zA-Z0-9]+|.", text, re.DOTALL):
        if word == "\n" or (
            line and measure(line + word) > 272 and word not in "。！？、，；：”"
        ):
            lines.append(line.rstrip())
            line = ""
        if word != "\n":
            line += word
    return "\n".join(lines + [line])


class Pet:
    def __init__(
        self, root, position, save_position, open_list, toggle_bubbles, record=False
    ):
        self.root = root
        self.language = DEFAULT
        self.open_list = open_list
        self.toggle_bubbles = toggle_bubbles
        self.save_position = save_position
        self.on_frame = None
        self.on_finish = None
        self.timer = None
        self.countdown = None
        root.title("Tibo Reset Pet")
        root.overrideredirect(True)
        root.configure(bg=UI["transparent"])
        if not record:
            root.attributes("-transparentcolor", UI["transparent"])
        root.attributes("-topmost", UI["topmost"])
        self.screen = (root.winfo_screenwidth(), root.winfo_screenheight())
        w, h = UI["window"]
        if not position:
            position = [
                s - length - offset
                for s, length, offset in zip(self.screen, UI["window"], UI["margin"])
            ]
        self.has_bubble = False
        self.animating = False
        self.c = tk.Canvas(
            root, width=w, height=h, bg=UI["transparent"], highlightthickness=0
        )
        # The demo captures a single canvas. On desktop, resizing a color-keyed
        # window can expose its black backing surface for one frame.
        self.bubble_window = None
        self.bubble_canvas = self.c
        if not record:
            window = self.bubble_window = tk.Toplevel(root, bg=UI["transparent"])
            window.withdraw()
            window.overrideredirect(True)
            window.attributes("-transparentcolor", UI["transparent"])
            window.attributes("-topmost", UI["topmost"])
            self.bubble_canvas = tk.Canvas(
                window, width=w, height=202, bg=UI["transparent"], highlightthickness=0
            )
            self.bubble_canvas.pack()
        self.body_font = Font(root, font=font(11))
        sheet = Image.open(ASSETS / anim["sheet"]).convert("RGBA")
        self.poses = []
        width, height = anim["crop"]
        for cx, y in anim["centers"]:
            x = cx - width // 2
            tile = sheet.crop((x, y, x + width, y + height))
            self.poses.append(
                ImageTk.PhotoImage(
                    tile.resize(anim["pose_size"], Image.Resampling.LANCZOS)
                )
            )
        idle = Image.open(ASSETS / anim["idle"]).convert("RGBA")
        idle.thumbnail(anim["idle_size"], Image.Resampling.LANCZOS)
        self.idle = ImageTk.PhotoImage(idle)
        self.item = self.c.create_image(*anim["anchor"], image=self.idle, tags="pet")
        x, y = self.c.bbox(self.item)[:2]
        left, top, right, bottom = idle.getchannel("A").getbbox()
        self.idle_bounds = x + left, y + top, x + right, y + bottom
        self.pet_geometry = None
        self.place(*position)
        self.c.tag_bind("pet", "<ButtonPress-1>", self.start)
        self.c.tag_bind("pet", "<B1-Motion>", self.drag)
        self.c.tag_bind("pet", "<ButtonRelease-1>", self.end)

    def place(self, x, y):
        self.position = x, y
        self.layout()

    def layout(self):
        # Saved positions and pointer events use the full canvas origin.
        # Only the visible part of that canvas needs a desktop window.
        if self.bubble_window is None:
            left, top, right, bottom = 0, 0, *UI["window"]
        elif self.animating:
            left, top = 0, anim["anchor"][1] - anim["pose_size"][1] // 2
            right, bottom = UI["window"]
        else:
            left, top, right, bottom = self.idle_bounds
        w, h = right - left, bottom - top
        sw, sh = self.screen
        x, y = self.position
        if self.has_bubble:
            full_w, full_h = UI["window"]
            x = max(0, min(sw - full_w, x))
            y = max(0, min(sh - full_h - 40, y))
            if self.bubble_window is not None:
                self.bubble_window.geometry(f"+{x}+{y}")
        else:
            x = max(-left, min(sw - right, x))
            y = max(-top, min(sh - bottom - 40, y))
        self.visible_origin = x, y
        geometry = f"{w}x{h}+{x + left}+{y + top}"
        if geometry != self.pet_geometry:
            self.c.place(x=-left, y=-top)
            self.root.geometry(geometry)
            self.pet_geometry = geometry

    def start(self, event):
        self.anchor = event.x, event.y, event.x_root, event.y_root
        self.dragging = False

    def drag(self, event):
        dx = event.x_root - self.anchor[2]
        dy = event.y_root - self.anchor[3]
        if not self.dragging and abs(dx) + abs(dy) < UI["drag_threshold"]:
            return
        self.dragging = True
        self.place(event.x_root - self.anchor[0], event.y_root - self.anchor[1])

    def end(self, event):
        self.drag(event)
        if self.dragging:
            self.position = self.visible_origin
            self.save_position(list(self.position))
        else:
            self.toggle_bubbles()

    @staticmethod
    def box(canvas, x, y, w, h, r, col, tag):
        canvas.create_polygon(
            x + r,
            y,
            x + w - r,
            y,
            x + w,
            y,
            x + w,
            y + r,
            x + w,
            y + h - r,
            x + w,
            y + h,
            x + w - r,
            y + h,
            x + r,
            y + h,
            x,
            y + h,
            x,
            y + h - r,
            x,
            y + r,
            x,
            y,
            fill=col,
            smooth=True,
            splinesteps=20,
            tags=tag,
        )

    def bubble(self, title, text, language, event=None):
        self.language = language
        c = self.bubble_canvas
        if self.countdown is not None:
            self.root.after_cancel(self.countdown)
            self.countdown = None
        if not title:
            if self.has_bubble:
                if self.bubble_window is not None:
                    self.bubble_window.withdraw()
                self.has_bubble = False
                self.layout()
            c.delete("bubble")
            return
        c.delete("bubble")
        self.box(c, 2, 4, 328, 181, 22, UI["ink"], "bubble")
        self.box(c, 4, 6, 324, 177, 21, UI["paper"], "bubble")
        c.create_polygon(147, 181, 166, 201, 185, 181, fill=UI["paper"], tags="bubble")
        header = c.create_text(
            20,
            12,
            anchor="nw",
            text=title, width=292,
            font=font(-12, True),
            fill=UI["accent"],
            tags="bubble",
        )
        clocks = c.create_text(
            312, 173, anchor="se", justify="right", font=font(-11, True),
            fill=UI["ink"], tags="bubble",
        )
        if event:
            footer = c.create_text(
                20, 173, anchor="sw", font=font(-11, True),
                fill=UI["accent"], tags="bubble",
            )

        def tick():
            now = time.time()
            c.itemconfigure(clocks, text=live_clocks(now, language))
            if event:
                c.itemconfigure(footer, text=event.display(now, language))
                size = 11
                c.itemconfigure(footer, font=font(-size, True))
                while c.bbox(footer)[2] + 4 >= c.bbox(clocks)[0] and size > 8:
                    size -= 1
                    c.itemconfigure(footer, font=font(-size, True))
            self.countdown = self.root.after(1000 - int(now % 1 * 1000), tick)

        tick()
        bottom = c.bbox(clocks)[1] - 9
        c.create_line(20, bottom + 4, 312, bottom + 4, fill=UI["soft"], tags="bubble")
        short = text[: UI["bubble_chars"]]
        if language in ("简体中文", "繁體中文"):
            short = wrap_chinese(short, self.body_font.measure)
        obj = c.create_text(
            20,
            c.bbox(header)[3] + 5,
            anchor="nw",
            text=short + ("…" if len(text) > UI["bubble_chars"] else ""),
            width=292,
            font=self.body_font,
            fill=UI["ink"],
            tags="bubble",
        )
        while len(short) > 3 and c.bbox(obj)[3] > bottom:
            short = short[:-3]
            c.itemconfigure(obj, text=short + "…")
        c.tag_bind("bubble", "<Button-1>", lambda e: self.open_list())
        if not self.has_bubble:
            self.has_bubble = True
            self.layout()
            if self.bubble_window is not None:
                self.bubble_window.deiconify()

    def reset(self):
        if self.timer is not None:
            self.root.after_cancel(self.timer)
        self.timer = None
        self.c.delete("impact")
        self.c.itemconfigure(self.item, image=self.idle)
        if self.animating:
            self.animating = False
            self.layout()

    def play(self, message):
        self.reset()
        self.animating = True
        self.layout()
        self.frame(0, message)

    def frame(self, index, message):
        self.timer = None
        self.c.delete("impact")
        if index == len(anim["beats"]):
            self.reset()
            if self.on_finish:
                self.on_finish()
            return
        pose, delay = anim["beats"][index]
        self.c.itemconfigure(self.item, image=self.poses[pose])
        caption = translate_ui(self.language, message)
        badge_font = font(-13, True)
        width = max(94, Font(font=badge_font).measure(caption) + 16)
        self.box(self.c, 326 - width, 257, width, 30, 14, UI["badge"], "impact")
        self.c.create_text(
            326 - width / 2, 272, text=caption, font=badge_font, fill="white", tags="impact"
        )
        if index in anim["impact_frames"]:
            radius = 76 + 9 * anim["impact_frames"].index(index)
            for side in (-1, 1):
                for angle in (-0.48, 0, 0.48):
                    dx, dy = side * math.cos(angle), math.sin(angle)
                    self.c.create_line(
                        166 + radius * dx,
                        367 + radius * dy,
                        166 + (radius + 18) * dx,
                        367 + (radius + 18) * dy,
                        width=5,
                        fill=UI["spark"],
                        capstyle="round",
                        tags="impact",
                    )
        if self.on_frame:
            self.on_frame(delay)
        self.timer = self.root.after(delay, self.frame, index + 1, message)
