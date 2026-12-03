"""Run the 3 test CVs against the 8 test offers, then the ATS variants, and check expectations.

Usage (from ai_module/):
    python scripts/evaluate.py            # score matrix, top 3, ATS variants table, PASS/FAIL
    python scripts/evaluate.py -v         # + s_sem, c_comp, raw cosine, skills and ATS issues
    python scripts/evaluate.py --no-ats   # matching only

Exit code 0 when every top-1 matching expectation and every ATS ordering passes, 1 otherwise.
If an ATS ordering fails, tune the penalties in config/ats_weights.yaml, not the code.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from app.config import get_settings  # noqa: E402
from app.matching import recommend, semantic_cosines  # noqa: E402
from app.pdf import extract_text  # noqa: E402
from app.providers import get_provider  # noqa: E402
from app.schemas import Offer  # noqa: E402
from app.skills import extract_skills  # noqa: E402

# The six variants of Sami's CV (scripts/make_test_cvs.py), all scored against offer 1.
VARIANTS = ["clean", "two_column", "table_graphics", "scanned", "keyword_stuffed", "weak_content"]
VARIANT_OFFER = 1
# (a, b): total(a) > total(b). ("scanned", 10) is checked separately as total <= 10.
ORDERINGS = [("clean", "weak_content"), ("weak_content", "table_graphics"), ("clean", "two_column"),
             ("clean", "keyword_stuffed")]
SCANNED_MAX = 10

# (label, file, expected ranking prefix). Only the first offer is a hard PASS/FAIL check;
# the following positions are reported as secondary checks.
EXPECTATIONS = [
    ("Sami Ben Salah (GenAI)", "sami_ben_salah.pdf", [1, 6, 7]),
    ("Student B (vision)", "yasmine_trabelsi.pdf", [2]),
    ("Student C (data/web)", "karim_mansour.pdf", [3, 4]),
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-v", "--verbose", action="store_true", help="show s_sem, c_comp, cosine and skills")
    parser.add_argument("--no-ats", action="store_true", help="skip the ATS part")
    args = parser.parse_args()

    s = get_settings()
    provider = get_provider()
    offers = [Offer(**o) for o in json.loads((ROOT / "data" / "offers.json").read_text(encoding="utf-8"))]
    ids = [o.id for o in offers]
    print(f"AI_MODE={s.ai_mode}  chat={s.chat_provider}:{provider.chat_model}  embed={s.embed_model}")
    print(f"weights: w_sem={s.w_sem} w_comp={s.w_comp}  cosine band=[{s.sem_cos_low}, {s.sem_cos_high}]\n")

    rows = []
    all_cos: list[float] = []
    for label, filename, expected in EXPECTATIONS:
        cv = extract_text((ROOT / "data" / "cvs" / filename).read_bytes())
        if not cv.format_valid:
            print(f"{label}: invalid CV ({cv.reason_if_invalid})")
            return 1
        skills = extract_skills(cv.text, provider=provider)
        results = recommend(cv.text, skills, offers, provider=provider)
        cosines = dict(zip(ids, semantic_cosines(cv.text, offers, provider)))
        all_cos.extend(cosines.values())
        ats = None
        if not args.no_ats:
            from app.ats import analyse_cv

            data = (ROOT / "data" / "cvs" / filename).read_bytes()
            best = next(o for o in offers if o.id == expected[0])
            ats = (analyse_cv(data, lang="fr", provider=provider).score_ats,
                   analyse_cv(data, best, lang="fr", provider=provider).score_ats)
        rows.append((label, expected, skills, results, cosines, ats))

    # 1. Score matrix
    name_w = max(len(r[0]) for r in rows) + 2
    print("1. Score matrix (0-100), CVs x offers")
    print(" " * name_w + "".join(f"{'#' + str(i):>8}" for i in ids))
    for label, _, _, results, cosines, _ in rows:
        by_id = {r.offer_id: r for r in results}
        print(f"{label:<{name_w}}" + "".join(f"{by_id[i].score:>8.1f}" for i in ids))
        if args.verbose:
            print(f"{'  s_sem':<{name_w}}" + "".join(f"{by_id[i].s_sem:>8.2f}" for i in ids))
            print(f"{'  c_comp':<{name_w}}" + "".join(f"{by_id[i].c_comp:>8.2f}" for i in ids))
            print(f"{'  cosine':<{name_w}}" + "".join(f"{cosines[i]:>8.3f}" for i in ids))
    if args.verbose:
        print(f"\nobserved raw cosine range: min={min(all_cos):.3f} max={max(all_cos):.3f}")
        print("\nDetected skills:")
        for label, _, skills, *_ in rows:
            print(f"  {label}: {', '.join(skills)}")

    # 2. Top 3
    titles = {o.id: o.title for o in offers}
    print("\n2. Top 3 offers per CV")
    for label, expected, _, results, _, ats in rows:
        top = ", ".join(f"#{r.offer_id} {titles[r.offer_id]} ({r.score:.1f})" for r in results[:3])
        print(f"  {label}: {top}"
              + (f"   [ATS generic {ats[0]}, vs #{expected[0]} {ats[1]}]" if ats else ""))

    # 3. Expectations
    print("\n3. Expectations")
    all_ok = True
    for label, expected, _, results, _, _ in rows:
        ranking = [r.offer_id for r in results]
        ok = ranking[0] == expected[0]
        all_ok &= ok
        print(f"  [{'PASS' if ok else 'FAIL'}] {label}: expected top-1 #{expected[0]}, got #{ranking[0]}")
        if len(expected) > 1:
            ok2 = ranking[: len(expected)] == expected
            got = ", ".join(f"#{i}" for i in ranking[: len(expected)])
            want = ", ".join(f"#{i}" for i in expected)
            print(f"  [{'pass' if ok2 else 'info'}] {label}: expected order {want}, got {got} (secondary)")
    if not args.no_ats:
        all_ok &= ats_variants(offers, provider, args.verbose)
    print(f"\nRESULT: {'ALL EXPECTATIONS PASS' if all_ok else 'SOME EXPECTATIONS FAIL'}")
    return 0 if all_ok else 1


def ats_variants(offers: list[Offer], provider, verbose: bool) -> bool:
    """Score the six Sami variants against offer 1, print a table and check the orderings."""
    from app.ats import analyse_cv
    from app.ats_engine.weights import weights_hash

    offer = next(o for o in offers if o.id == VARIANT_OFFER)
    reports = {}
    for name in VARIANTS:
        path = ROOT / "data" / "cvs" / "variants" / f"{name}.pdf"
        if not path.exists():
            print(f"\nmissing {path}: run python scripts/make_test_cvs.py")
            return False
        reports[name] = analyse_cv(path.read_bytes(), offer, lang="fr", provider=provider)
    print(f"\n4. ATS variants of Sami's CV vs offer #{offer.id} {offer.title}  (weights {weights_hash()})")
    print(f"  {'variant':<17}{'total':>6}{'parsing':>9}{'keywords':>10}{'content':>9}{'issues':>8}")
    print(f"  {'(max)':<17}{100:>6}{30:>9}{50:>10}{20:>9}")
    for name, r in reports.items():
        sc = r.subscores
        print(f"  {name:<17}{r.score_ats:>6}{sc['parsing']:>9.1f}{sc['keywords']:>10.1f}{sc['content']:>9.1f}"
              f"{len(r.parsing_issues):>8}")
        if verbose:
            for i in r.parsing_issues:
                print(f"      - [{i.severity}] -{i.penalty:g} {i.message}")
            for n in r.notes:
                print(f"      note: {n}")
    print("\n5. ATS orderings")
    ok_all = True
    for a, b in ORDERINGS:
        ok = reports[a].score_ats > reports[b].score_ats
        ok_all &= ok
        print(f"  [{'PASS' if ok else 'FAIL'}] {a} ({reports[a].score_ats}) > {b} ({reports[b].score_ats})")
    ok = reports["scanned"].score_ats <= SCANNED_MAX
    ok_all &= ok
    print(f"  [{'PASS' if ok else 'FAIL'}] scanned ({reports['scanned'].score_ats}) <= {SCANNED_MAX}")
    return ok_all


if __name__ == "__main__":
    raise SystemExit(main())
