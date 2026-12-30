"""Local interface translations, keyed by the original Simplified Chinese text."""

import csv
from pathlib import Path

DEFAULT = "简体中文"
with Path(__file__).with_name("messages.csv").open(encoding="utf-8", newline="") as f:
    MESSAGES = {row[DEFAULT]: row for row in csv.DictReader(f, delimiter="|")}


def translate_ui(language, message, **values):
    row = MESSAGES.get(message)
    if not row:
        return message
    return row.get(language, row["English"]).format(**values)
