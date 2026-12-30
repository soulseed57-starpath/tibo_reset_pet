"""Deterministic local classification and a separate, less strict motion trigger."""

import html
import re
from functools import lru_cache

from .settings import DETECTION as cfg
from .settings import TRANSLATION

motion = re.compile(cfg["motion"], re.IGNORECASE)
quota = re.compile(cfg["quota_pattern"], re.IGNORECASE)
compiled = [
    (r, [re.compile(p, re.IGNORECASE) for p in r["patterns"]]) for r in cfg["rules"]
]
triggers = frozenset(t.casefold() for t in cfg["triggers"])


@lru_cache(maxsize=4096)
def classify(text):
    text = " ".join(html.unescape(text).lower().replace("’", "'").split())
    text = re.sub(r"https?://\S+", "", text).strip()
    for rule, patterns in compiled:
        for n, pattern in enumerate(patterns):
            if pattern.search(text):
                return dict(
                    id=rule["id"],
                    label=rule["label"],
                    confidence=rule["confidence"],
                    pattern=n,
                )
    return dict(id="none", label="", confidence="none")


def trigger_word(text):
    clean = re.sub(r"https?://\S+|@\w+", " ", text, flags=re.IGNORECASE)
    return next(
        (w for w in re.findall(r"[a-z]+", clean.casefold()) if w in triggers), None
    )


def quota_related(text):
    return classify(text)["confidence"] in cfg["signal_levels"] or bool(
        quota.search(text)
    )


def reaction(post, fresh=False):
    result = classify(post["text"])
    words = " ".join(
        [
            post["text"],
            *(post.get(language, "") for language in TRANSLATION["languages"]),
        ]
    )
    if (
        (fresh and cfg["animate_new"])
        or trigger_word(words)
        or motion.search(words)
        or result["confidence"] in cfg["signal_levels"]
    ):
        if result["confidence"] != "none":
            return result["label"]
        return "新动态" if fresh else "按下按钮"
    return None
