"""Load ``config/ats_weights.yaml`` (path overridable with ATS_WEIGHTS_FILE)."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Any

import yaml

from app.config import MODULE_ROOT

DEFAULT_PATH = MODULE_ROOT / "config" / "ats_weights.yaml"


def weights_path() -> Path:
    return Path(os.getenv("ATS_WEIGHTS_FILE", str(DEFAULT_PATH)))


def load_weights() -> dict[str, Any]:
    """Read and sanity-check the weights (blocks of each mode must sum to 100)."""
    data = yaml.safe_load(weights_path().read_text(encoding="utf-8"))
    for mode in ("offer_mode", "generic_mode"):
        total = sum(data[mode]["blocks"].values())
        if abs(total - 100) > 1e-6:
            raise ValueError(f"{mode} blocks must sum to 100, got {total}")
    return data


def weights_hash() -> str:
    """Short sha256 of the weights file, reported by /ai/health."""
    return hashlib.sha256(weights_path().read_bytes()).hexdigest()[:12]
