import json
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

from tibo_reset_pet import detector, feed, settings, translation
from tibo_reset_pet.storage import History

RSS = b"""<rss><channel><item/><item>
<title>Hello &amp; world</title><guid>12345678901</guid>
<link>https://mirror/thsottiaux/status/12345678901</link>
<pubDate>Wed, 30 Dec 2026 01:37:03 GMT</pubDate>
</item></channel></rss>"""

TWEET = {
    "id": "12345678901",
    "url": "https://x.com/thsottiaux/status/12345678901",
    "text": "Hello & world",
    "at": "2026-12-30T01:37:03.000Z",
}
ARCHIVE = {"stale": False, "profile": {"handle": "thsottiaux"}, "tweets": [TWEET]}


class LocalTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def test_legacy_cache(self):
        cache = History(self.folder)
        key = cache.ids()[0]
        cache.state.update(pos=[12, 20], auto=False, lang="日本語")
        cache.posts[key]["日本語"] = "保存"
        cache.save()
        restored = History(self.folder)
        self.assertEqual(cache.state, restored.state)
        self.assertEqual(restored.merge({key: {"text": "changed"}}), [])
        self.assertEqual(restored.posts[key]["日本語"], "保存")

    def test_corrupt_cache(self):
        path = self.folder / "history.json"
        path.write_text("{")
        self.assertTrue(History(self.folder).posts)
        self.assertTrue(list(self.folder.glob("*.bak")))

    def test_expand_preview_once_without_alert_or_stale_translations(self):
        h = History(self.folder)
        key = h.ids()[0]
        preview = {"text": "First.\n\nShi…", "ts": 1, "简体中文": "旧", "日本語": "旧"}
        h.posts[key] = preview.copy()
        h.merge({key: dict(text="First. Shi...", ts=1)})
        h.merge({key: dict(text="Different post", ts=1)})
        self.assertEqual(h.posts[key], preview)
        full = {"text": "First. Shipping now.", "ts": 1}
        self.assertEqual(h.merge({key: full.copy()}), [])
        self.assertEqual(h.posts[key], full)
        h.posts[key]["简体中文"] = "新"
        h.merge({key: preview})
        h.merge({key: full})
        h.save()
        self.assertEqual(History(self.folder).posts[key], {**full, "简体中文": "新"})

    def test_order_and_dedupe(self):
        h = History(self.folder)
        newest = int(h.ids()[0])
        entries = {
            str(i): {"text": "sample", "ts": 1} for i in (newest + 2, 1, newest + 1)
        }
        self.assertEqual(h.merge(entries), [str(newest + 1), str(newest + 2)])
        self.assertEqual(h.merge(entries), [])
        self.assertIn("1", h.posts)

    def test_config_guards(self):
        path = self.folder / "config.json"
        for group, key, value in [
            ("feed", "poll_seconds", 0),
            ("feed", "rss", "http://bad"),
            ("feed", "archive", "http://bad"),
            ("translation", "language", ""),
            ("storage", "directory", "../bad"),
            ("animation", "beats", [[9, -1]]),
        ]:
            with self.subTest(key=key):
                config = settings.load()
                config[group][key] = value
                path.write_text(json.dumps(config), "utf8")
                with self.assertRaises(ValueError):
                    settings.load(path)

    def test_feed(self):
        xml = RSS
        self.assertEqual(feed.parse(xml)["12345678901"]["text"], "Hello & world")
        for bad in [
            b"<!DOCTYPE rss>" + xml,
            xml.replace(b"thsottiaux", b"someone"),
            xml.replace(b"12345678901", b"1234567xxx1"),
        ]:
            with self.assertRaises(ValueError):
                feed.parse(bad)

    def test_feed_full_text_excludes_quoted_post(self):
        description = (
            b"<description><![CDATA[<p>Hello &amp; world<br>\n<br>"
            b"Shipping <b>today</b>.</p><hr/><blockquote>Reset tomorrow</blockquote>"
            b"]]></description></item>"
        )
        xml = RSS.replace(b"</item>", description)
        for title in ("Hello &amp; world Shi…", "Hello &amp; world Shipping today."):
            data = xml.replace(b"Hello &amp; world</title>", title.encode() + b"</title>")
            self.assertEqual(
                feed.parse(data)["12345678901"]["text"], "Hello & world\n\nShipping today."
            )
        self.assertEqual(feed.parse(xml)["12345678901"]["text"], "Hello & world")

    def test_archive_rejects_unrelated_or_stale_data(self):
        for bad in (
            {"stale": True},
            {"profile": {"handle": "someone"}},
            {"events": [TWEET], "tweets": []},
            {"tweets": [dict(TWEET, id="12345678902")]},
            {"tweets": [dict(TWEET, at="2026-12-30T01:37:03")]},
            {"tweets": [dict(TWEET, url=TWEET["url"].replace("x.com", "example.org"))]},
        ):
            with self.assertRaises(ValueError):
                feed.parse_archive(json.dumps({**ARCHIVE, **bad}).encode())

    def test_feed_failover(self):
        with patch.dict(
            feed.FEED,
            rss="https://first/{handle}/rss",
            archive="https://second/api/feed",
        ):
            for error in (
                HTTPError("url", 403, "Forbidden", {}, None),
                BytesIO(b"<html>"),
                BytesIO(b"<rss/>"),
            ):
                with patch.object(
                    feed.request, "urlopen", side_effect=[error, BytesIO(json.dumps(ARCHIVE).encode())]
                ) as get:
                    self.assertEqual(feed.fetch(), feed.parse(RSS))
                    self.assertEqual(
                        [call.args[0].full_url for call in get.call_args_list],
                        ["https://first/thsottiaux/rss", "https://second/api/feed"],
                    )
            with patch.object(feed.request, "urlopen", return_value=BytesIO(RSS)) as get:
                feed.fetch()
                get.assert_called_once()
            with patch.object(feed.request, "urlopen", side_effect=TimeoutError) as get:
                with self.assertRaises(TimeoutError):
                    feed.fetch()
                self.assertEqual(get.call_count, 2)
            with (
                patch.dict(feed.FEED, archive=""),
                patch.object(feed.request, "urlopen", side_effect=TimeoutError) as get,
                self.assertRaises(TimeoutError),
            ):
                feed.fetch()
            get.assert_called_once()

    def test_archive_only_supplements_matching_previews(self):
        preview = RSS.replace(b"world", b"wo...")
        with patch.object(feed, "_read", side_effect=[preview, json.dumps(ARCHIVE).encode()]):
            self.assertEqual(feed.fetch(), feed.parse(RSS))
        with patch.object(feed, "_read", side_effect=[preview, TimeoutError]):
            self.assertEqual(feed.fetch(), feed.parse(preview))

    def test_translation_isolation(self):
        def run(cmd, **kwargs):
            self.assertIn("--ephemeral", cmd)
            self.assertIn("read-only", cmd)
            self.assertNotIn("untrusted post", cmd)
            self.assertEqual(
                json.loads(kwargs["input"].decode().split("\n")[-1]), "untrusted post"
            )
            self.assertEqual(list(Path(kwargs["cwd"]).iterdir()), [])
            output = Path(cmd[cmd.index("-o") + 1])
            output.write_text("译文", "utf8")

        with (
            patch("shutil.which", return_value="codex.exe"),
            patch("subprocess.run", side_effect=run),
        ):
            self.assertEqual(
                translation.translate("untrusted post", "简体中文"), "译文"
            )

    def test_motion(self):
        self.assertIsNone(detector.reaction({"text": "Morning"}))
        self.assertTrue(detector.reaction({"text": "Morning"}, fresh=True))
        self.assertTrue(detector.reaction({"text": "Morning", "简体中文": "按钮"}))
        self.assertTrue(detector.reaction({"text": "No reset tomorrow"}))
        self.assertFalse(detector.quota_related("No reset tomorrow"))

    def test_license(self):
        for name in ("LICENSE", "LICENSE.zh-CN.md"):
            self.assertEqual(
                (settings.ROOT / name).read_bytes(),
                (settings.ROOT.parent / name).read_bytes(),
            )

    def test_single_words(self):
        for word in detector.triggers:
            self.assertEqual(detector.trigger_word("(" + word.upper() + "!)"), word)
        for example in [
            "impressed",
            "preset",
            "press home",
            "@reset https://host/button",
            "Done",
            "landing",
            "usage limits",
            "buttons",
        ]:
            self.assertIsNone(detector.trigger_word(example))
