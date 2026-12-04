"""Evaluate matching on the 3 test CVs and the ATS checklist on every test CV.

Usage (from ai_module/):
    python scripts/evaluate.py                 # matching matrix + ATS checklist report + PASS/FAIL
    python scripts/evaluate.py -v              # + s_sem, c_comp, raw cosine, skills, every ATS item
    python scripts/evaluate.py --no-ats        # matching only
    python scripts/evaluate.py my_cvs/         # ATS report for each PDF in a folder (or given files)
    python scripts/evaluate.py my_cvs/ --offer 1   # ... also against offer #1
    python scripts/evaluate.py --dataset extended-v1 [--csv out/]   # another dataset (data/sets/)

Exit code 0 when every expectation passes, 1 otherwise. The ATS checks are: scanned <= 10,
bad_generic <= 35, bad_layout at least 15 below clean, and only the intentionally strong CV
(Sami's, and `clean`, the same CV regenerated) above 80 (both modes).
Section 6 prints the skill gaps and the improvement plan of the 3 test CVs and checks them:
no CV skill among its gaps, the top gap raises the match score of an affected offer, plan
points = max - earned with the biggest losses first, example bullets found in the CV and no
invented figure (a number outside [brackets] that the original bullet does not contain).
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
from app.schemas import ATSReport, Offer  # noqa: E402
from app.skills import extract_skills  # noqa: E402

CVS = ROOT / "data" / "cvs"
# (label, file, expected ranking prefix). Only the first offer is a hard PASS/FAIL check.
EXPECTATIONS = [
    ("Sami Ben Salah (GenAI)", "sami_ben_salah.pdf", [1, 6, 7]),
    ("Student B (vision)", "yasmine_trabelsi.pdf", [2]),
    ("Student C (data/web)", "karim_mansour.pdf", [3, 4]),
]
# ATS test set: (name, path, offer id for the offer-mode run)
ATS_SET = [
    ("sami", CVS / "sami_ben_salah.pdf", 1),
    ("yasmine", CVS / "yasmine_trabelsi.pdf", 2),
    ("karim", CVS / "karim_mansour.pdf", 3),
] + [(v, CVS / "variants" / f"{v}.pdf", 1) for v in (
    "clean", "bad_layout", "bad_generic", "scanned", "two_column", "table_graphics", "keyword_stuffed", "weak_content")]
STRONG = {"sami", "clean"}  # the intentionally strong CV (clean is Sami's CV regenerated)
OTHERS_MAX = 80
SCANNED_MAX = 10
BAD_GENERIC_MAX = 35
BAD_LAYOUT_GAP = 15


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="*", help="PDF files or folders: ATS report only, for your own CVs")
    parser.add_argument("-v", "--verbose", action="store_true", help="show matching details and every ATS item")
    parser.add_argument("--no-ats", action="store_true", help="skip the ATS part (and the guidance part)")
    parser.add_argument("--offer", type=int, help="with paths: also run the ATS against this offer id")
    parser.add_argument("--lang", default="en", choices=["fr", "en"], help="language of the ATS texts")
    parser.add_argument("--dataset", default="demo-v1",
                        help="dataset of data/sets/registry.yaml (default demo-v1: the checks below)")
    parser.add_argument("--csv", type=Path, help="with --dataset other than demo-v1: write the tables as CSV here")
    args = parser.parse_args()

    if args.dataset != "demo-v1":
        import datasets
        from eval_dataset import evaluate_dataset

        return evaluate_dataset(datasets.load(args.dataset), get_provider(), args)

    s = get_settings()
    provider = get_provider()
    offers = [Offer(**o) for o in json.loads((ROOT / "data" / "offers.json").read_text(encoding="utf-8"))]
    by_id = {o.id: o for o in offers}
    print(f"AI_MODE={s.ai_mode}  chat={s.chat_provider}:{provider.chat_model}  embed={s.embed_model}")

    if args.paths:
        files = []
        for p in map(Path, args.paths):
            files += sorted(p.glob("*.pdf")) if p.is_dir() else [p]
        cvs = [(f.stem, f, args.offer) for f in files]
        reports = ats_reports(cvs, by_id, provider, args.lang)
        print_ats(reports, verbose=True)
        return 0

    ok = matching(offers, provider, args.verbose)
    if not args.no_ats:
        reports = ats_reports(ATS_SET, by_id, provider, args.lang)
        print_ats(reports, args.verbose)
        ok &= ats_checks(reports)
        ok &= guidance(reports, offers, provider, args.lang)
    print(f"\nRESULT: {'ALL EXPECTATIONS PASS' if ok else 'SOME EXPECTATIONS FAIL'}")
    return 0 if ok else 1


# ---- matching ----------------------------------------------------------------------------------
def matching(offers: list[Offer], provider, verbose: bool) -> bool:
    s = get_settings()
    ids = [o.id for o in offers]
    print(f"weights: w_sem={s.w_sem} w_comp={s.w_comp}  cosine band=[{s.sem_cos_low}, {s.sem_cos_high}]\n")
    rows, all_cos = [], []
    for label, filename, expected in EXPECTATIONS:
        cv = extract_text((CVS / filename).read_bytes())
        skills = extract_skills(cv.text, provider=provider)
        results = recommend(cv.text, skills, offers, provider=provider)
        cosines = dict(zip(ids, semantic_cosines(cv.text, offers, provider)))
        all_cos.extend(cosines.values())
        rows.append((label, expected, skills, results, cosines))

    name_w = max(len(r[0]) for r in rows) + 2
    print("1. Match score matrix (0-100), CVs x offers")
    print(" " * name_w + "".join(f"{'#' + str(i):>8}" for i in ids))
    for label, _, _, results, cosines in rows:
        by = {r.offer_id: r for r in results}
        print(f"{label:<{name_w}}" + "".join(f"{by[i].score:>8.1f}" for i in ids))
        if verbose:
            print(f"{'  s_sem':<{name_w}}" + "".join(f"{by[i].s_sem:>8.2f}" for i in ids))
            print(f"{'  c_comp':<{name_w}}" + "".join(f"{by[i].c_comp:>8.2f}" for i in ids))
            print(f"{'  cosine':<{name_w}}" + "".join(f"{cosines[i]:>8.3f}" for i in ids))
    if verbose:
        print(f"\nobserved raw cosine range: min={min(all_cos):.3f} max={max(all_cos):.3f}")
        for label, _, skills, *_ in rows:
            print(f"  skills {label}: {', '.join(skills)}")

    titles = {o.id: o.title for o in offers}
    print("\n2. Top 3 offers per CV")
    for label, _, _, results, _ in rows:
        print(f"  {label}: " + ", ".join(f"#{r.offer_id} {titles[r.offer_id]} ({r.score:.1f})" for r in results[:3]))

    print("\n3. Matching expectations")
    all_ok = True
    for label, expected, _, results, _ in rows:
        ranking = [r.offer_id for r in results]
        ok = ranking[0] == expected[0]
        all_ok &= ok
        print(f"  [{'PASS' if ok else 'FAIL'}] {label}: expected top-1 #{expected[0]}, got #{ranking[0]}")
        if len(expected) > 1:
            ok2 = ranking[: len(expected)] == expected
            got = ", ".join(f"#{i}" for i in ranking[: len(expected)])
            want = ", ".join(f"#{i}" for i in expected)
            print(f"  [{'pass' if ok2 else 'info'}] {label}: expected order {want}, got {got} (secondary)")
    return all_ok


# ---- ATS checklist -----------------------------------------------------------------------------
def ats_reports(cvs, by_id: dict[int, Offer], provider, lang: str) -> list[tuple]:
    """(name, generic report, offer-mode report or None, offer id or None) per CV."""
    from app.ats import analyse_cv

    out = []
    for name, path, offer_id in cvs:
        data = path.read_bytes()
        generic = analyse_cv(data, lang=lang, provider=provider)
        offer = analyse_cv(data, by_id[offer_id], lang=lang, provider=provider) if offer_id else None
        out.append((name, generic, offer, offer_id))
    return out


def _blocks(r: ATSReport) -> str:
    b = r.blocks
    return (f"{r.score_ats:>4} {r.label:<10} {b['parsing']['earned']:>5.1f}/25 {b['content']['earned']:>5.1f}/35 "
            f"{b['skills']['earned']:>5.1f}/40")


def print_ats(reports, verbose: bool) -> None:
    from app.ats_engine.weights import weights_hash

    print(f"\n4. ATS checklist  (config/ats_checklist.yaml {weights_hash()})")
    print(f"  {'CV':<16}{'generic: total label':<22}{'parsing':>8}{'content':>9}{'skills':>9}    "
          f"{'offer mode: total label':<26}{'skills':>6}")
    for name, g, o, oid in reports:
        line = f"  {name:<16}{_blocks(g)}"
        if o is not None:
            off = o.blocks["skills"]["earned"]
            line += f"    vs #{oid:<3}{o.score_ats:>4} {o.label:<10}       {off:>5.1f}/40"
        print(line)
    print("\n  Lost points per CV (generic items, then the offer-mode skills items tagged 'offer'):")
    for name, g, o, oid in reports:
        print(f"\n  -- {name}: generic {g.score_ats} ({g.label})"
              + (f", offer mode vs #{oid} {o.score_ats} ({o.label})" if o else ""))
        lost = lambda i: verbose or i.earned < i.max or i.max == 0  # noqa: E731
        rows = [(i, "") for i in g.items if lost(i)]
        if o is not None:
            rows += [(i, "offer") for i in o.items if i.block == "skills" and lost(i)]
        for i, tag in rows:
            print(f"     {i.block:<8}{i.id:<22}{i.earned:>6.2f}/{i.max:<3g}{tag:<6}{i.how_checked:<10}{(i.evidence or '')[:95]}")
        for m in g.multipliers:
            print(f"     multiplier: {m.id} x{m.factor:g} on {'/'.join(m.blocks)} ({m.evidence[:70]})")
        for n in dict.fromkeys(g.notes + (o.notes if o else [])):
            print(f"     note: {n}")


def ats_checks(reports) -> bool:
    print("\n5. ATS expectations")
    by = {n: (g, o) for n, g, o, _ in reports}
    checks = []
    for mode, k in (("generic", 0), ("offer", 1)):
        sc = {n: v[k].score_ats for n, v in by.items() if v[k] is not None}
        checks += [
            (f"scanned <= {SCANNED_MAX} ({mode}: {sc['scanned']})", sc["scanned"] <= SCANNED_MAX),
            (f"bad_generic <= {BAD_GENERIC_MAX} ({mode}: {sc['bad_generic']})", sc["bad_generic"] <= BAD_GENERIC_MAX),
            (f"bad_layout at least {BAD_LAYOUT_GAP} below clean ({mode}: {sc['bad_layout']} vs {sc['clean']})",
             sc["clean"] - sc["bad_layout"] >= BAD_LAYOUT_GAP),
        ]
        others = {n: v for n, v in sc.items() if n not in STRONG}
        top = max(others, key=others.get)
        checks.append((f"only the strong CV above {OTHERS_MAX} ({mode}: highest other {top} {others[top]}, "
                       f"sami {sc['sami']})", others[top] <= OTHERS_MAX))
    for text, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {text}")
    return all(ok for _, ok in checks)


# ---- skill gaps and improvement plan -----------------------------------------------------------
def guidance(reports, offers: list[Offer], provider, lang: str) -> bool:
    from app.guidance import improvement_plan, skill_gaps
    from app.ats_engine.llm import verified
    from app.guidance_llm import invented_numbers
    from app.matching import _canon

    print("\n6. Skill gaps (top 5 offers) and CV improvement plan (generic ATS report)")
    generic = {n: g for n, g, _, _ in reports}
    checks = []
    for (label, filename, _), name in zip(EXPECTATIONS, ("sami", "yasmine", "karim")):
        cv = extract_text((CVS / filename).read_bytes())
        skills = extract_skills(cv.text, provider=provider)
        gaps = skill_gaps(cv.text, skills, offers, top_n=5, lang=lang, provider=provider)
        print(f"\n  -- {label}: offers considered {', '.join('#' + str(i) for i in gaps.offers_considered)}")
        print(f"     {'skill':<22}{'offers':>7}  {'ids':<12}{'gain':>6}  how to learn")
        for g in gaps.gaps[:5]:
            ids = ",".join(str(i) for i in g.offer_ids)
            print(f"     {g.skill:<22}{g.offers_affected:>7}  {ids:<12}{g.score_gain:>+6.1f}  {(g.how_to_learn or '-')[:70]}")
        for n in gaps.notes:
            print(f"     note: {n}")
        have = {_canon(x) for x in skills}
        checks.append((f"{name}: no CV skill among its gaps", not any(_canon(g.skill) in have for g in gaps.gaps)))
        if gaps.gaps:
            top = gaps.gaps[0]
            before = {r.offer_id: r.score for r in recommend(cv.text, skills, offers, provider=provider)}
            after = {r.offer_id: r.score for r in recommend(cv.text, skills + [top.skill], offers, provider=provider)}
            up = [i for i in top.offer_ids if after[i] > before[i]]
            checks.append((f"{name}: adding {top.skill} raises the match score of offer(s) {up}", bool(up)))

        report = generic[name]
        plan = improvement_plan(report, cv.text, lang=lang, provider=provider)
        print(f"     plan: score {plan.score_ats} -> potential {plan.potential_label} (steps worth +{plan.potential_gain:g}); "
              f"{plan.disclaimer}")
        for st in plan.steps:
            print(f"     {st.item_id:<22}{st.points_gain:>+6.2f}  {st.effort:<7}{st.action[:80]}")
            if st.example:
                print(f"{'':>36}e.g. \"{st.example.original[:60]}\"")
                print(f"{'':>36} ->  \"{st.example.suggested[:60]}\"")
        for n in plan.notes:
            print(f"     note: {n}")
        items = {i.id: i for i in report.items}
        lost = sorted((i.max - i.earned for i in report.items if i.earned < i.max), reverse=True)
        gains = [st.points_gain for st in plan.steps]
        checks.append((f"{name}: plan points = max - earned",
                       all(abs(st.points_gain - (items[st.item_id].max - items[st.item_id].earned)) < 0.01
                           for st in plan.steps)))
        checks.append((f"{name}: biggest losses first", gains == sorted(gains, reverse=True)
                       and [round(x, 2) for x in gains] == [round(x, 2) for x in lost[: len(gains)]]))
        examples = [st.example for st in plan.steps if st.example]
        checks.append((f"{name}: {len(examples)} example(s), originals in the CV, no invented figure",
                       all(verified(ex.original, cv.text) for ex in examples)
                       and not any(invented_numbers(ex.suggested, ex.original) for ex in examples)))
    print("\n7. Guidance expectations")
    for text, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {text}")
    return all(ok for _, ok in checks)


if __name__ == "__main__":
    raise SystemExit(main())
