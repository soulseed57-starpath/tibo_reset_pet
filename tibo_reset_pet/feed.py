"""Public RSS only. Status URLs are rebuilt from numeric IDs."""

import re
from email.utils import parsedate_to_datetime
from urllib import request
from urllib.parse import urlsplit
from xml.etree import ElementTree

from .settings import FEED, PROFILE


def link(post_id):
    return f"{PROFILE}/status/{int(post_id)}"


def parse(data):
    if len(data) > FEED["max_bytes"] or b"<!DOCTYPE" in data.upper() or b"\0" in data:
        raise ValueError("Unsafe feed")
    posts = {}
    for item in ElementTree.fromstring(data).findall("./channel/item"):
        key = item.findtext("guid", "").strip()
        text = item.findtext("title", "").strip()
        if (
            not re.fullmatch(r"[0-9]{10,22}", key)
            or not text
            or text.startswith("RT by ")
        ):
            continue
        try:
            if (
                urlsplit(item.findtext("link", "")).path.rstrip("/")
                != f"/{FEED['handle']}/status/{key}"
            ):
                continue
            stamp = int(parsedate_to_datetime(item.findtext("pubDate", "")).timestamp())
        except (ValueError, TypeError, OverflowError, OSError):
            continue
        posts[key] = {"text": text, "ts": stamp}
    if not posts:
        raise ValueError("No matching posts")
    return posts


def fetch():
    url = FEED["rss"].format(handle=FEED["handle"])
    req = request.Request(url, headers={"User-Agent": FEED["user_agent"]})
    with request.urlopen(req, timeout=FEED["timeout_seconds"]) as response:
        return parse(response.read(FEED["max_bytes"] + 1))
