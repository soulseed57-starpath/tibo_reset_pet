"""Public RSS with an optional JSON fallback. Never follow links from posts."""

import json
import re
from datetime import datetime
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from http.client import HTTPException
from urllib import request
from urllib.parse import urlsplit
from xml.etree import ElementTree

from .settings import FEED, PROFILE

FEED_ERRORS = (OSError, HTTPException, ElementTree.ParseError, ValueError, LookupError)


def link(post_id):
    return f"{PROFILE}/status/{int(post_id)}"


def expands(preview, full):
    """Mirrors may flatten line breaks or clip the title mid-word."""
    if not preview.endswith(("…", "...")):
        return False
    prefix = " ".join(preview.rstrip(".…").split())
    body = " ".join(full.rstrip(".…").split())
    return bool(prefix) and len(body) > len(prefix) and body.startswith(prefix)


class _Description(HTMLParser):
    """Read the author's text only, stopping before embedded quotes."""

    def __init__(self):
        super().__init__()
        self.parts = []
        self.done = False

    def handle_starttag(self, tag, attrs):
        if tag in ("hr", "blockquote", "footer", "script", "style"):
            self.done = True
        elif not self.done and tag == "br":
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if not self.done and tag == "p":
            self.parts.append("\n\n")

    def handle_data(self, data):
        if not self.done:
            self.parts.append(data)


def _post_text(title, description):
    if not description:
        return title
    parser = _Description()
    parser.feed(re.sub(r"(<br\s*/?>)\r?\n", r"\1", description, flags=re.I))
    parser.close()
    body = "".join(parser.parts).strip()
    if expands(title, body) or " ".join(title.split()) == " ".join(body.split()):
        return body
    return title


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
        posts[key] = {
            "text": _post_text(text, item.findtext("description")),
            "ts": stamp,
        }
    if not posts:
        raise ValueError("No matching posts")
    return posts


def parse_archive(data):
    """Only original tweet records belong here, never event summaries."""
    if len(data) > FEED["max_bytes"]:
        raise ValueError("Oversize feed")
    payload = json.loads(data)
    if (
        not isinstance(payload, dict)
        or payload.get("stale") is not False
        or not isinstance(payload.get("profile"), dict)
        or payload["profile"].get("handle") != FEED["handle"]
        or not isinstance(payload.get("tweets"), list)
    ):
        raise ValueError("Invalid or stale archive")
    posts = {}
    for item in payload["tweets"]:
        if not isinstance(item, dict):
            continue
        key, text, at = item.get("id"), item.get("text"), item.get("at")
        if (
            not isinstance(key, str)
            or not re.fullmatch(r"[0-9]{10,22}", key)
            or item.get("url") != link(key)
            or not isinstance(text, str)
            or not text.strip()
            or text.startswith("RT by ")
            or not isinstance(at, str)
        ):
            continue
        try:
            published = datetime.fromisoformat(at.replace("Z", "+00:00"))
            if published.tzinfo is None:
                continue
            stamp = int(published.timestamp())
        except (ValueError, OverflowError, OSError):
            continue
        posts[key] = {"text": text.strip(), "ts": stamp}
    if not posts:
        raise ValueError("No matching posts")
    return posts


def _read(template):
    url = template.format(handle=FEED["handle"])
    req = request.Request(url, headers={"User-Agent": FEED["user_agent"]})
    with request.urlopen(req, timeout=FEED["timeout_seconds"]) as response:
        return response.read(FEED["max_bytes"] + 1)


def fetch():
    archive = FEED.get("archive")
    try:
        posts = parse(_read(FEED["rss"]))
    except FEED_ERRORS:
        if not archive:
            raise
        return parse_archive(_read(archive))

    if archive and any(p["text"].endswith(("…", "...")) for p in posts.values()):
        try:
            extra = parse_archive(_read(archive))
        except FEED_ERRORS:
            return posts
        for key in posts.keys() & extra.keys():
            if expands(posts[key]["text"], extra[key]["text"]):
                posts[key] = extra[key]
    return posts
