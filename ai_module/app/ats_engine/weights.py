"""Load ``config/ats_checklist.yaml`` (path overridable with ATS_CHECKLIST_FILE)."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Any

import yaml

from app.config import MODULE_ROOT

DEFAULT_PATH = MODULE_ROOT / "config" / "ats_checklist.yaml"


def weights_path() -> Path:
    return Path(os.getenv("ATS_CHECKLIST_FILE", str(DEFAULT_PATH)))


def _check(name: str, items: dict[str, float], expected: float) -> None:
    total = sum(items.values())
    if abs(total - expected) > 1e-6:
        raise ValueError(f"{name} items must sum to {expected}, got {total}")


def load_weights() -> dict[str, Any]:
    """Read and sanity-check the checklist: blocks sum to 100, items sum to their block."""
    data = yaml.safe_load(weights_path().read_text(encoding="utf-8"))
    for mode in ("offer", "generic"):
        blocks = data["blocks"][mode]
        _check(f"{mode} blocks", blocks, 100)
        _check("parsing", data["parsing"]["items"], blocks["parsing"])
        _check("content", data["content"]["items"], blocks["content"])
        _check(f"skills ({mode})", data["skills"][f"{mode}_items"], blocks["skills"])
    ids = (set(data["parsing"]["items"]) | set(data["content"]["items"]) | set(data["skills"]["offer_items"])
           | set(data["skills"]["generic_items"]) | {"stuffing"})
    lm = data["layout_multipliers"]
    if not all(0 < lm[k] <= 1 for k in ("multi_column", "content_table")):
        raise ValueError("layout_multipliers factors must be in (0, 1]")
    if not 0 < data["improvement"]["potential_cap"] <= 100:
        raise ValueError("improvement.potential_cap must be in (0, 100]")
    effort = data["improvement"]["effort"]
    if ids - set(effort) or set(effort.values()) - {"quick", "medium", "long"}:
        raise ValueError(f"improvement.effort needs quick/medium/long for every item; missing: {sorted(ids - set(effort))}")
    return data


def weights_hash() -> str:
    """Short sha256 of the checklist file, reported by /ai/health."""
    return hashlib.sha256(weights_path().read_bytes()).hexdigest()[:12]
