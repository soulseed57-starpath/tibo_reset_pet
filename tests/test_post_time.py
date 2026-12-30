import unittest
from datetime import datetime, timezone

from tibo_reset_pet.post_time import publication, schedule


class TimeTests(unittest.TestCase):
    def test_sample(self):
        post = {"ts": 1798594623, "text": "Will be propagated by 6pm PST."}
        event = schedule(post)
        self.assertIn("12-29 17:37 PST", publication(post["ts"], compact=True))
        self.assertEqual(event.target.timestamp(), 1798596000)
        self.assertIn("00:22:57", event.display(post["ts"]))
        self.assertIn("已到最晚生效时间", event.display(event.target.timestamp()))

    def test_tomorrow_in_pacific(self):
        post = {"ts": 1798594623, "text": "Reset tomorrow at 12:30am PT"}
        event = schedule(post)
        self.assertEqual(event.target.isoformat(), "2026-12-30T00:30:00-08:00")
        self.assertIn("按公告已生效", event.display(event.target.timestamp()))

    def test_calendar_date(self):
        for date in ("January 1", "Jan 1st, 2027", "2027-01-01"):
            post = {"ts": 1798594623, "text": f"Reset on {date} at 16:00 PT"}
            self.assertEqual(schedule(post).target.isoformat(), "2027-01-01T16:00:00-08:00")

    def test_dst(self):
        ts = datetime(2026, 3, 7, 20, tzinfo=timezone.utc).timestamp()
        post = {"ts": ts, "text": "Reset tomorrow at 4pm PT"}
        self.assertEqual(schedule(post).target.tzname(), "PDT")
        post["text"] = "Reset tomorrow at 2:30am PT"
        self.assertIsNone(schedule(post))

    def test_skip_unclear(self):
        for text in (
            "At 4pm PST today, something was pressed.",
            "Reset by 6pm", "Reset at 4pm PT or by 6pm PT",
            "No reset at 4pm PST", "Reset at 4pm PST?",
            "Reset by EOD", "Meeting at 4pm PST",
        ):
            self.assertIsNone(schedule({"ts": 1798594623, "text": text}), text)
