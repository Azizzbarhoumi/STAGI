"""Run the full pipeline on the test CVs (and fill the cache for a replay demo).

For each CV: PDF extraction, skills, generic ATS analysis, recommendations, then for the top
offers the offer-mode ATS analysis, the company explanation and the student advice.

Usage (from ai_module/):
    python scripts/demo.py                       # top 3 offers per CV, French
    python scripts/demo.py --top 8 --lang fr en  # every pair, both languages
    AI_MODE=replay python scripts/demo.py        # same run, cache only (no network)
"""
from __future__ import annotations

import argparse
import json
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from app.ats import analyse_cv  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.explain import advice_for_student, explain_for_company  # noqa: E402
from app.matching import recommend  # noqa: E402
from app.pdf import extract_text  # noqa: E402
from app.providers import get_provider  # noqa: E402
from app.schemas import Offer  # noqa: E402
from app.skills import extract_skills  # noqa: E402


# The 3 generated test CVs (other PDFs dropped in data/cvs/ are not part of the replay demo).
TEST_CVS = ["karim_mansour.pdf", "sami_ben_salah.pdf", "yasmine_trabelsi.pdf"]


def _wrap(text: str) -> str:
    return textwrap.fill(text, width=100, initial_indent="      ", subsequent_indent="      ")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--top", type=int, default=3, help="explain the N best offers per CV")
    parser.add_argument("--lang", nargs="+", default=["fr"], choices=["fr", "en"])
    parser.add_argument("--quiet", action="store_true", help="print a short progress line only")
    args = parser.parse_args()

    provider = get_provider()
    print(f"AI_MODE={get_settings().ai_mode}  chat={get_settings().chat_provider}:{provider.chat_model}")
    offers = [Offer(**o) for o in json.loads((ROOT / "data" / "offers.json").read_text(encoding="utf-8"))]
    by_id = {o.id: o for o in offers}
    for pdf in [ROOT / "data" / "cvs" / f for f in TEST_CVS]:
        data = pdf.read_bytes()
        cv = extract_text(data)
        skills = extract_skills(cv.text, provider=provider)
        print(f"\n=== {pdf.name}  ({len(cv.text)} chars, {len(skills)} skills)")
        if not args.quiet:
            print("  skills:", ", ".join(skills))
        results = recommend(cv.text, skills, offers, provider=provider)
        for lang in args.lang:
            ats = analyse_cv(data, lang=lang, provider=provider)
            print(f"  ATS [{lang}] generic: {ats.score_ats}/100 {ats.subscores}")
            if not args.quiet:
                for s in ats.suggestions:
                    print(_wrap("- " + s))
            for res in results[: args.top]:
                offer = by_id[res.offer_id]
                ats_offer = analyse_cv(data, offer, lang=lang, provider=provider)
                company = explain_for_company(res, cv.text, offer, lang=lang, provider=provider)
                student = advice_for_student(res, cv.text, offer, lang=lang, provider=provider)
                print(f"  -> #{offer.id} {offer.title}: match {res.score:.1f}, ATS {ats_offer.score_ats}  [{lang}]")
                if not args.quiet:
                    print("    company:\n" + _wrap(company))
                    print("    student:\n" + _wrap(student))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
