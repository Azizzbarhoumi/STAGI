"""Evaluation of a dataset with candidates.yaml (``evaluate.py --dataset extended-v1``).

Prints the score matrix, the top 3 offers per candidate (semantic part and skill coverage), the
ATS table (generic mode, plus offer mode against the expected top-1 offer), the summary metrics
and the pass criteria. ``--csv DIR`` writes ``<dataset>_matching.csv`` and ``<dataset>_ats.csv``.

Replay cache misses never crash the run: a candidate whose embeddings are missing has no
matching row, an ATS LLM item whose answer is missing scores 0 (the ATS says so in its notes),
and the number of misses is printed at the end.
"""
from __future__ import annotations

import csv
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.ats import analyse_cv  # noqa: E402
from app.ats_engine.weights import weights_hash  # noqa: E402
from app.matching import recommend  # noqa: E402
from app.pdf import extract_text  # noqa: E402
from app.providers.base import LLMProvider  # noqa: E402
from app.providers.cache import CacheMissError  # noqa: E402
from app.schemas import ATSReport, MatchResult, Offer  # noqa: E402
from app.skills import extract_skills, match_skills  # noqa: E402

TIER_RANK = {"weak": 1, "medium": 2, "strong": 3}
PASS = {"top1": 0.80, "top3": 0.90, "ats_in_range": 0.80}


class MissCounter(LLMProvider):
    """Delegates to a provider and counts the replay cache misses it raises."""

    def __init__(self, inner: LLMProvider) -> None:
        self.inner = inner
        self.chat_model = inner.chat_model
        self.embed_model = inner.embed_model
        self.misses = {"chat": 0, "embed": 0}

    def chat_json(self, messages):
        try:
            return self.inner.chat_json(messages)
        except CacheMissError:
            self.misses["chat"] += 1
            raise

    def embed(self, texts):
        try:
            return self.inner.embed(texts)
        except CacheMissError:
            self.misses["embed"] += 1
            raise


@dataclass
class Row:
    spec: dict
    skills: list[str] = field(default_factory=list)
    skills_note: str = ""
    results: list[MatchResult] | None = None  # None: embeddings missing
    generic: ATSReport | None = None
    offer: ATSReport | None = None

    @property
    def exp(self) -> dict:
        return self.spec["expectations"]

    @property
    def ranking(self) -> list[int]:
        return [r.offer_id for r in self.results or []]

    @property
    def top1_ok(self) -> bool | None:
        return None if self.results is None else self.ranking[0] == self.exp["expected_top1"]

    @property
    def top3_ok(self) -> bool | None:
        return None if self.results is None else self.exp["expected_top1"] in self.ranking[:3]

    @property
    def ats_ok(self) -> bool | None:
        if self.generic is None:
            return None
        lo, hi = self.exp["expected_ats_range"]
        return lo <= self.generic.score_ats <= hi


def run_candidate(spec: dict, cvs_dir: Path, offers: list[Offer], provider: LLMProvider, lang: str) -> Row:
    """Skills, ranking and the two ATS reports of one candidate (what the evaluation shows)."""
    row = Row(spec)
    data = (cvs_dir / spec["file"]).read_bytes()
    text = extract_text(data).text
    try:
        row.skills = extract_skills(text, provider=provider)
    except CacheMissError:
        row.skills, row.skills_note = match_skills(text), "skills pass 2 missing from the cache (pass 1 only)"
    try:
        row.results = recommend(text, row.skills, offers, provider=provider)
    except CacheMissError:
        row.results = None
    by_id = {o.id: o for o in offers}
    row.generic = analyse_cv(data, lang=lang, provider=provider)
    row.offer = analyse_cv(data, by_id[spec["expectations"]["expected_top1"]], lang=lang, provider=provider)
    return row


# ---- statistics -----------------------------------------------------------------------------------
def _ranks(values: list[float]) -> list[float]:
    """Average ranks (1-based), ties share the mean of their positions."""
    order = sorted(range(len(values)), key=values.__getitem__)
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        for k in range(i, j + 1):
            ranks[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return ranks


def spearman(x: list[float], y: list[float]) -> float | None:
    """Spearman rho: Pearson correlation of the average ranks (handles ties)."""
    if len(x) < 2:
        return None
    rx, ry = _ranks(x), _ranks(y)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    vx = sum((a - mx) ** 2 for a in rx) ** 0.5
    vy = sum((b - my) ** 2 for b in ry) ** 0.5
    return None if vx == 0 or vy == 0 else cov / (vx * vy)


def _share(flags: list[bool | None]) -> tuple[float | None, int, int]:
    known = [f for f in flags if f is not None]
    return (sum(known) / len(known) if known else None), sum(known), len(known)


def _pct(v: float | None) -> str:
    return "n/a" if v is None else f"{100 * v:.0f}%"


def lost_items(r: ATSReport) -> int:
    return sum(1 for i in r.items if i.earned < i.max)


# ---- report ---------------------------------------------------------------------------------------
def evaluate_dataset(ds, provider: LLMProvider, args) -> int:
    from app.config import get_settings

    s = get_settings()
    counter = MissCounter(provider)
    offers = [Offer(**o) for o in ds.offers()]
    ids = [o.id for o in offers]
    titles = {o.id: o.title for o in offers}
    specs = ds.candidates()
    print(f"dataset={ds.name}  {len(specs)} candidates x {len(offers)} offers  AI_MODE={s.ai_mode}  "
          f"chat={s.chat_provider}:{provider.chat_model}  embed={s.embed_model}  ats_config={weights_hash()}")
    rows = [run_candidate(spec, ds.cvs_dir, offers, counter, args.lang) for spec in specs]

    name_w = max(len(f"{r.spec['id']} {r.spec['name']}") for r in rows) + 2
    print("\n1. Match score matrix (0-100), candidates x offers  (* = expected top-1)")
    print(" " * name_w + "".join(f"{'#' + str(i):>7}" for i in ids))
    for r in rows:
        label = f"{r.spec['id']} {r.spec['name']}"
        if r.results is None:
            print(f"{label:<{name_w}}  (embeddings missing from the cache)")
            continue
        by = {m.offer_id: m for m in r.results}
        cells = "".join(f"{by[i].score:>6.1f}{'*' if i == r.exp['expected_top1'] else ' '}" for i in ids)
        print(f"{label:<{name_w}}{cells}")

    print("\n   Top 3 per candidate: offer score (semantic part s_sem, skill coverage c_comp)")
    for r in rows:
        head = f"  {r.spec['id']} {r.spec['name']:<16} exp #{r.exp['expected_top1']:<4}"
        if r.results is None:
            print(head + " n/a")
            continue
        top = "  ".join(f"#{m.offer_id} {m.score:.1f} ({m.s_sem:.2f}, {m.c_comp:.2f})" for m in r.results[:3])
        mark = "ok " if r.top1_ok else ("top3" if r.top3_ok else "MISS")
        print(f"{head} [{mark}] {top}")
        if getattr(args, "verbose", False):
            print(f"      skills: {', '.join(r.skills)}" + (f"  ({r.skills_note})" if r.skills_note else ""))
            print("      top 3: " + "; ".join(titles[i] for i in r.ranking[:3]))

    print("\n2. ATS table (generic mode; offer mode against the expected top-1 offer)")
    print(f"  {'candidate':<22}{'tier':<8}{'total':>6} {'label':<11}{'parsing':>9}{'content':>9}{'skills':>9}"
          f"{'lost':>6}  {'range':<9}{'in':<5}{'offer mode':>12}")
    for r in rows:
        g, o = r.generic, r.offer
        b = g.blocks
        lo, hi = r.exp["expected_ats_range"]
        rng, vs = f"[{lo},{hi}]", f"#{r.exp['expected_top1']} {o.score_ats}"
        print(f"  {r.spec['id'] + ' ' + r.spec['name']:<22}{r.exp['quality_tier']:<8}{g.score_ats:>6} {g.label:<11}"
              f"{b['parsing']['earned']:>9.1f}{b['content']['earned']:>9.1f}{b['skills']['earned']:>9.1f}"
              f"{lost_items(g):>6}  {rng:<9}{'yes' if r.ats_ok else 'NO':<5}{vs:>12}")
    if getattr(args, "verbose", False):
        for r in rows:
            lost = [f"{i.id} {i.earned:g}/{i.max:g}" for i in r.generic.items if i.earned < i.max]
            print(f"   {r.spec['id']} lost: {', '.join(lost)}")
            for n in dict.fromkeys(r.generic.notes):
                print(f"      note: {n}")

    # ---- metrics
    top1, n1, d1 = _share([r.top1_ok for r in rows])
    top3, n3, d3 = _share([r.top3_ok for r in rows])
    inr, ni, di = _share([r.ats_ok for r in rows])
    tiers = [TIER_RANK[r.exp["quality_tier"]] for r in rows]
    scores = [r.generic.score_ats for r in rows]
    rho = spearman(tiers, scores)
    means = {}
    for tier in ("strong", "medium", "weak"):
        vals = [r.generic.score_ats for r in rows if r.exp["quality_tier"] == tier]
        means[tier] = sum(vals) / len(vals) if vals else None
    order_ok = None not in means.values() and means["strong"] > means["medium"] > means["weak"]

    print("\n3. Summary metrics")
    print(f"  top-1 accuracy             {_pct(top1):>5}  ({n1}/{d1})")
    print(f"  top-3 accuracy             {_pct(top3):>5}  ({n3}/{d3})   expected top-1 inside the predicted top 3")
    print(f"  ATS in expected range      {_pct(inr):>5}  ({ni}/{di})")
    print(f"  Spearman tier vs ATS        {'n/a' if rho is None else f'{rho:.2f}'}")
    print("  tier mean ATS              " + "  ".join(
        f"{t} {'n/a' if m is None else f'{m:.1f}'}" for t, m in means.items()))

    checks = [
        (f"top-1 accuracy >= {PASS['top1']:.0%}", top1 is not None and top1 >= PASS["top1"]),
        (f"top-3 accuracy >= {PASS['top3']:.0%}", top3 is not None and top3 >= PASS["top3"]),
        (f"ATS in range >= {PASS['ats_in_range']:.0%}", inr is not None and inr >= PASS["ats_in_range"]),
        ("tier means strong > medium > weak", order_ok),
    ]
    print("\n4. Pass criteria")
    for label, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {label}")
    misses = [r for r in rows if r.top1_ok is False or r.ats_ok is False]
    if misses:
        print("\n   Misses:")
        for r in misses:
            what = []
            if r.top1_ok is False:
                what.append(f"top-1 #{r.ranking[0]} instead of #{r.exp['expected_top1']}"
                            + (" (expected in top 3)" if r.top3_ok else " (not in top 3)"))
            if r.ats_ok is False:
                what.append(f"ATS {r.generic.score_ats} outside {r.exp['expected_ats_range']}")
            print(f"   - {r.spec['id']} {r.spec['name']}: " + "; ".join(what))

    total = counter.misses["chat"] + counter.misses["embed"]
    print(f"\nReplay cache misses during this run: {total} "
          f"(chat {counter.misses['chat']}, embed {counter.misses['embed']})")

    if getattr(args, "csv", None):
        write_csv(Path(args.csv), ds.name, rows, ids)
    ok = all(ok for _, ok in checks)
    print(f"\nRESULT: {'ALL CRITERIA PASS' if ok else 'SOME CRITERIA FAIL'}")
    return 0 if ok else 1


def write_csv(out: Path, name: str, rows: list[Row], ids: list[int]) -> None:
    out.mkdir(parents=True, exist_ok=True)
    m_path, a_path = out / f"{name}_matching.csv", out / f"{name}_ats.csv"
    with m_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["candidate", "name", "domain", "tier", "expected_top1", "expected_top3",
                    *[f"offer_{i}" for i in ids],
                    "top1", "top1_score", "top1_s_sem", "top1_c_comp", "top2", "top2_score", "top2_s_sem",
                    "top2_c_comp", "top3", "top3_score", "top3_s_sem", "top3_c_comp", "top1_ok", "top3_ok"])
        for r in rows:
            base = [r.spec["id"], r.spec["name"], r.exp["domain"], r.exp["quality_tier"], r.exp["expected_top1"],
                    " ".join(map(str, r.exp["expected_top3"]))]
            if r.results is None:
                w.writerow(base + [""] * (len(ids) + 14))
                continue
            by = {m.offer_id: m for m in r.results}
            top = []
            for m in r.results[:3]:
                top += [m.offer_id, m.score, m.s_sem, m.c_comp]
            w.writerow(base + [by[i].score for i in ids] + top + [r.top1_ok, r.top3_ok])
    with a_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["candidate", "name", "lang", "tier", "ats_total", "label", "parsing", "content", "skills",
                    "lost_items", "range_min", "range_max", "in_range", "offer_id", "offer_mode_total",
                    "offer_mode_skills"])
        for r in rows:
            g, o = r.generic, r.offer
            lo, hi = r.exp["expected_ats_range"]
            w.writerow([r.spec["id"], r.spec["name"], r.spec.get("lang", "en"), r.exp["quality_tier"], g.score_ats,
                        g.label, g.blocks["parsing"]["earned"], g.blocks["content"]["earned"],
                        g.blocks["skills"]["earned"], lost_items(g), lo, hi, r.ats_ok, r.exp["expected_top1"],
                        o.score_ats, o.blocks["skills"]["earned"]])
    print(f"\nCSV written: {m_path}\n             {a_path}")
