"""Load the single versioned configuration. Runtime preferences live outside the repo."""

import json
import re
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"


def load(path=ROOT / "config.json"):
    cfg = json.loads(path.read_text("utf-8-sig"))
    feed, trans, ui, anim, detect = (
        cfg[k] for k in ("feed", "translation", "ui", "animation", "detection")
    )
    if not re.fullmatch("[A-Za-z0-9_]{1,15}", feed["handle"]):
        raise ValueError("feed.handle")
    for field in ("rss", "profile", "archive"):
        if field == "archive" and not feed.get(field):
            continue
        url = urlsplit(feed[field].format(handle=feed["handle"]))
        if url.scheme != "https" or not url.hostname or url.username is not None:
            raise ValueError("feed." + field)
    for group, fields in [
        (feed, "poll_seconds timeout_seconds max_bytes latest_count"),
        (
            ui,
            "alert_seconds queue_ms list_rows preview_chars bubble_chars drag_threshold",
        ),
        (trans, "timeout_seconds max_chars"),
        (anim, "demo_slowdown"),
    ]:
        for field in fields.split():
            if type(group[field]) is not int or group[field] < 1:
                raise ValueError(field)
    for value in cfg["storage"].values():
        if not re.fullmatch(r"[\w-]+(?:\.[\w-]+)*", value):
            raise ValueError("storage")
    if (
        trans["language"] not in trans["languages"]
        or trans["source_language"] not in trans["languages"]
    ):
        raise ValueError("translation.language")
    if any(
        not isinstance(language, str) or not language or language in ("text", "ts")
        for language in trans["languages"]
    ):
        raise ValueError("translation.languages")
    if trans["reasoning_effort"] not in ("minimal", "low", "medium", "high", "xhigh"):
        raise ValueError("translation.reasoning_effort")
    for flag in [
        ui["topmost"],
        ui["bubbles"],
        trans["automatic"],
        detect["animate_new"],
    ]:
        if type(flag) is not bool:
            raise ValueError("Expected true or false")
    for key in ("idle", "sheet"):
        if Path(anim[key]).name != anim[key] or not (ASSETS / anim[key]).is_file():
            raise ValueError("animation." + key)
    if not anim["beats"] or any(
        not 0 <= pose < len(anim["centers"]) or delay < 1
        for pose, delay in anim["beats"]
    ):
        raise ValueError("animation.beats")
    for pattern in [
        detect["motion"],
        detect["quota_pattern"],
        *(p for r in detect["rules"] for p in r["patterns"]),
    ]:
        re.compile(pattern)
    return cfg


CONFIG = load()
FEED = CONFIG["feed"]
TRANSLATION = CONFIG["translation"]
UI = CONFIG["ui"]
ANIMATION = CONFIG["animation"]
DETECTION = CONFIG["detection"]
PROFILE = FEED["profile"].format(handle=FEED["handle"])
