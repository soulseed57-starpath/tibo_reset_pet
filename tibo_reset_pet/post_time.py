"""Publication clocks and explicit reset schedules. RSS has no author location."""

import calendar
import math
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from .detector import classify
from .i18n import DEFAULT, translate_ui

PACIFIC = ZoneInfo("America/Los_Angeles")
ZONES = {
    "PT": PACIFIC,
    "PST": timezone(timedelta(hours=-8), "PST"),
    "PDT": timezone(timedelta(hours=-7), "PDT"),
    "UTC": timezone.utc,
    "GMT": timezone.utc,
}
CLOCK = re.compile(
    r"\b(?P<hour>[01]?\d|2[0-3])(?::(?P<minute>[0-5]\d))?\s*"
    r"(?P<period>am|pm)?\s*(?P<zone>PST|PDT|PT|UTC|GMT)\b", re.I
)


def live_clocks(ts, language=DEFAULT):
    now = datetime.fromtimestamp(ts, timezone.utc)
    return (
        f"{translate_ui(language, '本地')} {now.astimezone():%m-%d %H:%M:%S}\n"
        f"{translate_ui(language, '美西')} {now.astimezone(PACIFIC):%m-%d %H:%M:%S}"
    )


def publication(ts, compact=False, language=DEFAULT):
    local = datetime.fromtimestamp(ts, timezone.utc).astimezone()
    west = datetime.fromtimestamp(ts, PACIFIC)
    here = translate_ui(language, "本地")
    pacific = translate_ui(language, "美西" if compact else "美西参考")
    if compact:
        return f"{here} {local:%m-%d %H:%M}  /  {pacific} {west:%m-%d %H:%M %Z}"
    return f"{here} {local:%Y-%m-%d %H:%M %z}\n{pacific} {west:%Y-%m-%d %H:%M %Z}"


@dataclass(frozen=True)
class Schedule:
    target: datetime
    deadline: bool

    def display(self, now, language=DEFAULT):
        local = self.target.astimezone()
        label = "最晚生效" if self.deadline else "预计生效"
        seconds = math.ceil(self.target.timestamp() - now)
        if seconds > 0:
            hours, rest = divmod(seconds, 3600)
            minutes, seconds = divmod(rest, 60)
            status = f"{translate_ui(language, '倒计时')} {hours:02}:{minutes:02}:{seconds:02}"
        else:
            status = "已到最晚生效时间" if self.deadline else "按公告已生效"
            status = translate_ui(language, status)
        return f"{translate_ui(language, label)} · {translate_ui(language, '本地')} {local:%m-%d %H:%M}\n{status}"


MONTHS = {name.lower(): i for i, name in enumerate(calendar.month_name) if i}
MONTHS.update({name[:3]: i for name, i in MONTHS.items()})
DATE = re.compile(
    r"\b(?:(?P<iso>\d{4}-\d{2}-\d{2})|(?P<month>"
    + "|".join(MONTHS)
    + r")\.?\s+(?P<day>\d{1,2})(?:st|nd|rd|th)?(?:,?\s+(?P<year>\d{4}))?)\b"
)


def announcement_day(text, published):
    dates = list(DATE.finditer(text))
    if not dates:
        return published + timedelta(days=int("tomorrow" in text))
    if len(dates) != 1 or re.search(r"\b(today|tomorrow|tonight)\b", text):
        return None
    match = dates[0]
    try:
        if match["iso"]:
            return datetime.fromisoformat(match["iso"]).date()
        month = MONTHS[match["month"]]
        year = int(match["year"] or published.year)
        if not match["year"] and published.month == 12 and month == 1:
            year += 1
        return published.replace(year=year, month=month, day=int(match["day"]))
    except ValueError:
        return None


def schedule(post):
    """Only infer a day from the post in the announced zone, never from now."""
    text = " ".join(post["text"].lower().replace("’", "'").split())
    clocks = list(CLOCK.finditer(text))
    if len(clocks) != 1 or not re.search(
        r"\b(resets?|propagated|takes? effect|goes? live)\b", text
    ):
        return None
    if classify(text)["id"] in ("question", "excluded"):
        return None
    if re.search(
        r"\?|\b(no|not|won't|maybe|if|cancelled|canceled|postponed|pressed|password|"
        r"yesterday|next|monday|tuesday|wednesday|thursday|friday|saturday|sunday|"
        r"jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\b"
        r"|\d[-/]\d", DATE.sub("", text)
    ):
        return None
    clock = clocks[0]
    prefix = text[:clock.start()]
    when = re.search(r"\b(at|by|before|for)\s*$", prefix)
    if not when:
        return None
    hour = int(clock["hour"])
    if clock["period"]:
        if not 1 <= hour <= 12:
            return None
        hour = hour % 12 + (12 if clock["period"] == "pm" else 0)
    elif not clock["minute"]:
        return None
    zone = ZONES[clock["zone"].upper()]
    day = announcement_day(text, datetime.fromtimestamp(post["ts"], zone).date())
    if day is None or not 1971 <= day.year <= 9998:
        return None
    target = datetime(
        day.year, day.month, day.day, hour, int(clock["minute"] or 0), tzinfo=zone
    )
    # Ambiguous or nonexistent wall time at a DST transition needs clarification.
    if target.utcoffset() != target.replace(fold=1).utcoffset():
        return None
    return Schedule(target, when[1] in ("by", "before"))
