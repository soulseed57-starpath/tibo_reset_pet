"""Cache format remains compatible with the first Windows releases."""

import json
import os
import time
from pathlib import Path

from .feed import expands
from .settings import ASSETS, CONFIG


def read(path):
    return json.loads(path.read_text("utf-8-sig"))


class History:
    def __init__(self, folder=None):
        cfg = CONFIG["storage"]
        directory = (
            Path(folder)
            if folder
            else Path(os.environ["LOCALAPPDATA"]) / cfg["directory"]
        )
        self.path = directory / cfg["filename"]
        self.state = {}
        if self.path.exists():
            try:
                state = read(self.path)
                if not isinstance(state, dict) or not isinstance(
                    state.get("posts"), dict
                ):
                    raise ValueError()
                for key, row in state["posts"].items():
                    if (
                        not key.isdigit()
                        or not isinstance(row, dict)
                        or not isinstance(row.get("text"), str)
                        or not isinstance(row.get("ts"), int)
                    ):
                        raise ValueError()
                self.state = state
            except ValueError:
                self.path.rename(self.path.with_suffix(f".{time.time_ns()}.bak"))
        self.posts = self.state.setdefault("posts", {})
        for key, post in read(ASSETS / "seed.json").items():
            cached = self.posts.setdefault(key, post)
            if cached["text"] == post["text"]:
                cached.setdefault("简体中文", post["简体中文"])

    def ids(self):
        return sorted(self.posts, key=int, reverse=True)

    def merge(self, items):
        newest = max(map(int, self.posts), default=0)
        fresh = sorted(
            (i for i in items if i not in self.posts and int(i) > newest), key=int
        )
        for i, post in items.items():
            cached = self.posts.get(i)
            if cached is None or expands(cached["text"], post["text"]):
                # Translations belong to the exact source text, never its preview.
                self.posts[i] = post
        return fresh

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.state, ensure_ascii=False), "utf8")
        tmp.replace(self.path)
