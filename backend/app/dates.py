"""Dates shown to people: Africa/Tunis time (UTC+1 all year), "10 déc. 2026, 10:00" or "10 Dec 2026, 10:00"."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

TUNIS = timezone(timedelta(hours=1), "Africa/Tunis")
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def format_tunis(d: datetime, lang: str = "fr") -> str:
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    t = d.astimezone(TUNIS)
    mois = MONTHS if lang == "en" else MOIS
    return f"{t.day} {mois[t.month - 1]} {t.year}, {t:%H:%M}"
