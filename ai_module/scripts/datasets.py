"""Dataset registry (data/sets/registry.yaml): which offers, CVs and expectations to use.

Scripts only: the API does not read datasets (the backend sends the offers it stores).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "data" / "sets" / "registry.yaml"
DEFAULT = "demo-v1"


@dataclass(frozen=True)
class Dataset:
    name: str
    description: str
    offers_path: Path
    cvs_dir: Path
    candidates_path: Path | None

    def offers(self) -> list[dict]:
        return json.loads(self.offers_path.read_text(encoding="utf-8"))

    def _spec(self) -> dict:
        if self.candidates_path is None:
            return {}
        return yaml.safe_load(self.candidates_path.read_text(encoding="utf-8")) or {}

    def candidates(self) -> list[dict]:
        return self._spec().get("candidates", [])

    def demo(self) -> dict | None:
        """The backend demo block of candidates.yaml (student, offer, applicants), if any."""
        return self._spec().get("demo")


def names() -> list[str]:
    return list(yaml.safe_load(REGISTRY.read_text(encoding="utf-8")))


def load(name: str = DEFAULT) -> Dataset:
    reg = yaml.safe_load(REGISTRY.read_text(encoding="utf-8"))
    if name not in reg:
        raise SystemExit(f"unknown dataset {name!r}; known: {', '.join(reg)}")
    d = reg[name]
    return Dataset(
        name=name, description=d["description"], offers_path=ROOT / d["offers"], cvs_dir=ROOT / d["cvs"],
        candidates_path=ROOT / d["candidates"] if d.get("candidates") else None,
    )
