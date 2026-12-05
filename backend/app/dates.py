"""Dates shown to people: Africa/Tunis time (UTC+1 all year), French format "10 déc. 2026, 10:00"."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

TUNIS = timezone(timedelta(hours=1), "Africa/Tunis")
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


def format_tunis(d: datetime) -> str:
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    t = d.astimezone(TUNIS)
    return f"{t.day} {MOIS[t.month - 1]} {t.year}, {t:%H:%M}"
