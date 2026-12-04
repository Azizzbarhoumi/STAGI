"""Record the replay cache entries of a dataset: resumable, additive only, budget aware.

Usage (from ai_module/, keys in .env; phases 1-5 by default):
    python scripts/record_dataset.py --dataset extended-v1 --estimate   # what is missing, nothing sent
    python scripts/record_dataset.py --dataset extended-v1               # record phases 1-4 in order
    python scripts/record_dataset.py --dataset extended-v1 --max-phase 2 # stop after the ATS items
    python scripts/record_dataset.py --dataset extended-v1 --retry-every 30 --max-rounds 12
                                      # background use: when a rate limit stops it, wait and resume

Safety:
- Only the dataset's own calls are made (its CVs and offers), in live mode: a call whose answer
  is already cached is answered from the cache and nothing is sent.
- Entries are only ever added. The cache wrapper refuses to write a file that already exists
  (hard link of a temp file: atomic, never overwrites), so pre-existing entries cannot change.
- At the start it hashes every existing entry, at the end it checks those hashes again and
  prints the result. ``--baseline FILE`` also compares against a saved {path: sha256} snapshot.

Priority (a phase starts only when the previous ones are complete):
    1. matching inputs: embeddings of each CV and offer, skill extraction (LLM pass 2)
    2. ATS LLM items: the reading checks (generic mode, shared by offer mode) and the near-miss
       check against the expected top-1 offer
    3. company-facing explanation against the expected top-1 offer
    4. student advice against the expected top-1 offer, skill gaps, improvement plan
    5. what the backend demo needs on top (``demo:`` block of candidates.yaml): the advice on
       the demo student's first recommendations and the explanations of the other applicants
When a limit is hit (HTTP 429 that outlasts the retries, or any provider error) it stops cleanly
and prints the tasks that remain; re-running resumes where it stopped.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

from app.ats import analyse_cv  # noqa: E402
from app.explain import advice_for_student, explain_for_company  # noqa: E402
from app.guidance import improvement_plan, skill_gaps  # noqa: E402
from app.matching import match, recommend, semantic_cosines  # noqa: E402
from app.pdf import extract_text  # noqa: E402
from app.providers.base import LLMError, LLMOutputError, LLMProvider  # noqa: E402
from app.providers.cache import CachedProvider, CacheMissError, cache_key  # noqa: E402
from app.schemas import Offer  # noqa: E402
from app.skills import extract_skills, match_skills  # noqa: E402

PHASES = {
    1: "matching inputs (embeddings, skill extraction)",
    2: "ATS LLM items (reading checks, near misses vs expected top-1)",
    3: "company explanation vs expected top-1",
    4: "student advice vs expected top-1, skill gaps, improvement plan",
    5: "backend demo extras (advice on the demo student's top offers, other applicants)",
}
GAPS_TOP_N = 5  # same as the backend (ai_skill_gaps_top_n)


# ---- cache wrappers -------------------------------------------------------------------------------
class ProtectedEntryError(RuntimeError):
    """A write would have replaced an existing cache entry."""


class ProtectedCache(CachedProvider):
    """Live mode that can only add entries: writing over an existing file raises."""

    def __init__(self, inner: LLMProvider, cache_dir: Path) -> None:
        super().__init__(inner, mode="live", cache_dir=cache_dir)
        self.written: list[Path] = []

    def _write(self, kind: str, key: str, entry: dict) -> None:
        path = self._path(kind, key)
        if path.exists():
            raise ProtectedEntryError(f"refusing to overwrite existing cache entry {path}")
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f"{path.stem}.{os.getpid()}.tmp")
        tmp.write_text(json.dumps(entry, ensure_ascii=False), encoding="utf-8")
        try:
            os.link(tmp, path)  # fails if the target exists: never replaces a file
        except FileExistsError as exc:
            raise ProtectedEntryError(f"refusing to overwrite existing cache entry {path}") from exc
        finally:
            tmp.unlink(missing_ok=True)
        self.written.append(path)


class Probe(LLMProvider):
    """Estimate mode: records the chat payloads that would be sent; fake embeddings, never cached."""

    def __init__(self, chat_tag: str, chat_model: str, embed_model: str) -> None:
        self.chat_model, self.embed_model, self.cache_tag = chat_model, embed_model, chat_tag
        self.chats: dict[str, int] = {}  # cache key -> payload chars
        self.embeds: set[str] = set()

    def chat_json(self, messages):
        payload = json.dumps(messages, ensure_ascii=False, sort_keys=True)
        self.chats.setdefault(cache_key("chat", self.cache_tag, payload), len(payload))
        raise CacheMissError("estimate")  # the AI code treats it like a replay miss

    def embed(self, texts):
        self.embeds.update(texts)
        return [[1.0, 0.0] for _ in texts]


class ErrorTap(LLMProvider):
    """Keeps the last provider error, even when the AI code turns it into a note."""

    def __init__(self, inner: LLMProvider) -> None:
        self.inner, self.chat_model, self.embed_model = inner, inner.chat_model, inner.embed_model
        self.cache_tag = getattr(inner, "cache_tag", inner.chat_model)
        self.last_error = ""

    def chat_json(self, messages):
        try:
            return self.inner.chat_json(messages)
        except LLMError as exc:
            self.last_error = str(exc)
            raise

    def embed(self, texts):
        try:
            return self.inner.embed(texts)
        except LLMError as exc:
            self.last_error = str(exc)
            raise


def suggested_wait(error: str) -> float | None:
    """Seconds asked by a Groq 429 message ("Please try again in 7m12.5s"), if any."""
    m = re.search(r"try again in (?:(\d+)h)?(?:(\d+)m)?([\d.]+)s", error)
    if not m:
        return None
    h, mi, sec = m.groups()
    return int(h or 0) * 3600 + int(mi or 0) * 60 + float(sec)


class NoWriteCache(CachedProvider):
    def _write(self, kind, key, entry):  # estimate mode never stores anything
        pass


# ---- tasks -----------------------------------------------------------------------------------------
@dataclass
class Task:
    phase: int
    cid: str
    name: str
    run: Callable[[LLMProvider, bool], None]  # (provider, estimating)

    @property
    def label(self) -> str:
        return f"[{self.phase}] {self.cid} {self.name}"


def _skills(text: str, p: LLMProvider, estimating: bool) -> list[str]:
    try:
        return extract_skills(text, provider=p)
    except CacheMissError:
        if estimating:  # size the later prompts with the pass-1 skills
            return match_skills(text)
        raise


def build_tasks(ds, lang: str) -> list[Task]:
    offers = [Offer(**o) for o in ds.offers()]
    by_id = {o.id: o for o in offers}
    tasks: list[Task] = []
    for spec in ds.candidates():
        cid = spec["id"]
        data = (ds.cvs_dir / spec["file"]).read_bytes()
        text = extract_text(data).text
        top1 = by_id[spec["expectations"]["expected_top1"]]

        def t_embed(p, est, text=text):
            semantic_cosines(text, offers, p)

        def t_skills(p, est, text=text):
            _skills(text, p, est)

        def t_ats(p, est, data=data):
            analyse_cv(data, lang=lang, provider=p)

        def t_ats_offer(p, est, data=data, top1=top1):
            analyse_cv(data, top1, lang=lang, provider=p)

        def _match(p, est, text, top1):
            return match(text, _skills(text, p, est), top1, p)

        def t_company(p, est, text=text, top1=top1):
            explain_for_company(_match(p, est, text, top1), text, top1, lang=lang, provider=p)

        def t_advice(p, est, text=text, top1=top1):
            advice_for_student(_match(p, est, text, top1), text, top1, lang=lang, provider=p)

        def t_gaps(p, est, text=text):
            skill_gaps(text, _skills(text, p, est), offers, top_n=GAPS_TOP_N, lang=lang, provider=p)

        def t_plan(p, est, data=data, text=text):
            improvement_plan(analyse_cv(data, lang=lang, provider=p), text, lang=lang, provider=p)

        tasks += [
            Task(1, cid, "embeddings (CV + offers)", t_embed),
            Task(1, cid, "skills pass 2", t_skills),
            Task(2, cid, "ATS reading checks (generic)", t_ats),
            Task(2, cid, f"ATS near misses vs #{top1.id}", t_ats_offer),
            Task(3, cid, f"company explanation vs #{top1.id}", t_company),
            Task(4, cid, f"student advice vs #{top1.id}", t_advice),
            Task(4, cid, "skill gaps", t_gaps),
            Task(4, cid, "improvement plan", t_plan),
        ]
    tasks += demo_tasks(ds, offers, lang)
    return sorted(tasks, key=lambda t: t.phase)  # stable: candidate order inside a phase


def demo_tasks(ds, offers: list[Offer], lang: str) -> list[Task]:
    """Phase 5: the answers the backend demo asks for beyond phases 1-4."""
    demo = ds.demo()
    if not demo:
        return []
    by_id = {o.id: o for o in offers}
    specs = {c["id"]: c for c in ds.candidates()}
    offer = by_id[demo["offer"]]
    tasks = []

    def text_of(cid):
        return extract_text((ds.cvs_dir / specs[cid]["file"]).read_bytes()).text

    main_text = text_of(demo["student"])
    for rank in range(demo.get("advice_top_n", 5)):
        def t_advice(p, est, rank=rank, text=main_text):
            results = recommend(text, _skills(text, p, est), offers, provider=p)
            r = results[rank]
            advice_for_student(r, text, by_id[r.offer_id], lang=lang, provider=p)

        tasks.append(Task(5, demo["student"], f"student advice on recommendation {rank + 1}", t_advice))
    for cid in demo["applicants"]:
        def t_company(p, est, text=text_of(cid)):
            explain_for_company(match(text, _skills(text, p, est), offer, p), text, offer, lang=lang, provider=p)

        tasks.append(Task(5, cid, f"company explanation vs #{offer.id} (demo application)", t_company))
    return tasks


class _Counting(LLMProvider):
    """Counts the cache misses (even those the AI code catches and turns into a note)."""

    def __init__(self, inner: LLMProvider) -> None:
        self.inner, self.chat_model, self.embed_model, self.misses = inner, inner.chat_model, inner.embed_model, 0

    def chat_json(self, messages):
        try:
            return self.inner.chat_json(messages)
        except CacheMissError:
            self.misses += 1
            raise

    def embed(self, texts):
        try:
            return self.inner.embed(texts)
        except CacheMissError:
            self.misses += 1
            raise


def is_complete(task: Task, replay: LLMProvider) -> bool:
    """True when the task runs from the cache alone (replay, no network)."""
    counting = _Counting(replay)
    try:
        task.run(counting, False)
    except CacheMissError:
        return False
    return counting.misses == 0


# ---- snapshot ---------------------------------------------------------------------------------------
def snapshot(cache_dir: Path) -> dict[str, str]:
    """{kind/file.json: sha256 of the bytes} for every entry."""
    out = {}
    for path in sorted(Path(cache_dir).glob("*/*.json")):
        out[path.relative_to(cache_dir).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return out


def combined(snap: dict[str, str]) -> str:
    return hashlib.sha256(json.dumps(snap, sort_keys=True).encode()).hexdigest()[:16]


def verify(before: dict[str, str], cache_dir: Path) -> list[str]:
    """Pre-existing entries that are missing or changed now."""
    now = snapshot(cache_dir)
    return [k for k, h in before.items() if now.get(k) != h]


# ---- estimate ---------------------------------------------------------------------------------------
def avg_answer_tokens(cache_dir: Path) -> int:
    """Average answer size of the cached chat entries (chars / 3.5), plus ~400 reasoning tokens."""
    sizes = []
    for path in Path(cache_dir).glob("chat/*.json"):
        try:
            sizes.append(len(json.loads(path.read_text(encoding="utf-8"))["response"]))
        except (ValueError, KeyError):
            continue
    return int((sum(sizes) / len(sizes) if sizes else 1500) / 3.5) + 400


def estimate(missing: list[Task], replay: CachedProvider, cache_dir: Path) -> None:
    out_tokens = avg_answer_tokens(cache_dir)
    seen: set[str] = set()
    seen_embeds: set[str] = set()
    print(f"Estimate (input = payload chars / 3.5, answer ~{out_tokens} tokens incl. reasoning; "
          "calls that depend on an answer not yet known are sized with stand-ins):")
    total_calls = total_tokens = 0
    for phase in PHASES:
        tasks = [t for t in missing if t.phase == phase]
        probe = Probe(replay._chat_tag, replay.chat_model, replay.embed_model)
        est = NoWriteCache(probe, mode="live", cache_dir=cache_dir)
        for t in tasks:
            try:
                t.run(est, True)
            except CacheMissError:
                pass
        new = {k: v for k, v in probe.chats.items() if k not in seen}
        seen.update(new)
        tokens = sum(int(c / 3.5) + out_tokens for c in new.values())
        embeds = [x for x in probe.embeds - seen_embeds
                  if not (cache_dir / "embed" / f"{cache_key('embed', replay.embed_model, x)}.json").exists()]
        seen_embeds.update(probe.embeds)
        total_calls += len(new)
        total_tokens += tokens
        print(f"  phase {phase} {PHASES[phase]:<66} tasks {len(tasks):>3}  chat calls {len(new):>3}  "
              f"~{tokens:>7,} tokens" + (f"  embeddings {len(embeds)} texts" if embeds else ""))
    print(f"  total: {total_calls} chat calls, ~{total_tokens:,} Groq tokens "
          "(+ about 1 retry call in 10 for invalid JSON or wrong language)")


# ---- run ---------------------------------------------------------------------------------------------
def run_once(ds, inner: LLMProvider, cache_dir: Path, lang: str, max_phase: int, only_estimate: bool,
             baseline: dict[str, str] | None = None) -> int:
    """One recording pass. Returns 0 when every task up to max_phase is complete, 2 when stopped
    by a provider limit/error, 3 when a protection check failed."""
    cache_dir = Path(cache_dir)
    before = snapshot(cache_dir)
    print(f"cache {cache_dir}: {len(before)} existing entries, combined hash {combined(before)}")
    if baseline is not None:
        changed = [k for k, h in baseline.items() if before.get(k) != h]
        print(f"baseline ({len(baseline)} entries): " + ("identical" if not changed else f"{len(changed)} CHANGED"))
        if changed:
            return 3

    tasks = [t for t in build_tasks(ds, lang) if t.phase <= max_phase]
    replay = CachedProvider(inner, mode="replay", cache_dir=cache_dir)
    missing = [t for t in tasks if not is_complete(t, replay)]
    print(f"dataset {ds.name}: {len(tasks)} tasks in phases 1-{max_phase}, {len(missing)} missing")
    estimate(missing, replay, cache_dir)
    if only_estimate or not missing:
        return 0 if not missing else 2

    live = ProtectedCache(inner, cache_dir)
    stopped, code = None, 0
    for phase in PHASES:
        if phase > max_phase or stopped:
            break
        todo = [t for t in missing if t.phase == phase]
        if todo:
            print(f"\nphase {phase}: {PHASES[phase]} ({len(todo)} tasks)")
        for t in todo:
            t0 = time.time()
            try:
                t.run(live, False)
            except ProtectedEntryError as exc:
                print(f"  STOP {t.label}: {exc}")
                stopped, code = t, 3
                break
            except LLMOutputError as exc:  # bad JSON twice: skip this task, keep going
                print(f"  skip {t.label}: {str(exc)[:160]}")
                continue
            except LLMError as exc:
                print(f"  STOP {t.label}: {str(exc)[:240]}")
                stopped, code = t, 2
                break
            ok = is_complete(t, replay)
            print(f"  {'done' if ok else 'INCOMPLETE'} {t.label} ({time.time() - t0:.0f}s, {len(live.written)} new entries so far)")
            if not ok and getattr(inner, "last_error", ""):
                print(f"    provider error: {inner.last_error[:300]}")
            if not ok:  # the AI code caught a provider error and degraded (e.g. a note): stop here
                stopped, code = t, 2
                break
        if not stopped and any(not is_complete(t, replay) for t in todo):
            stopped, code = todo[0], 2

    remaining = [t for t in tasks if not is_complete(t, replay)]
    print(f"\nnew entries written: {len(live.written)}")
    if remaining:
        print(f"remaining ({len(remaining)} tasks):")
        for t in remaining:
            print(f"  {t.label}")
    else:
        print(f"all tasks of phases 1-{max_phase} are in the cache")
    changed = verify(before, cache_dir)
    print("pre-existing entries: " + ("all byte-identical" if not changed else f"{len(changed)} CHANGED: {changed[:5]}"))
    if changed:
        return 3
    return code if remaining else 0


def main() -> int:
    import datasets
    from app.config import get_settings
    from app.providers import get_provider

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dataset", default="extended-v1")
    ap.add_argument("--lang", default="en", choices=["fr", "en"], help="language of the texts (backend default: en)")
    ap.add_argument("--max-phase", type=int, default=5, choices=sorted(PHASES))
    ap.add_argument("--estimate", action="store_true", help="only print what is missing and the estimate")
    ap.add_argument("--baseline", type=Path, help="JSON {kind/file.json: sha256} that must still match")
    ap.add_argument("--retry-every", type=float, default=0, help="minutes to wait before resuming after a limit")
    ap.add_argument("--max-rounds", type=int, default=1)
    args = ap.parse_args()

    s = get_settings()
    if s.ai_mode == "record":
        raise SystemExit("AI_MODE=record overwrites entries: this script always uses its own additive live mode")
    ds = datasets.load(args.dataset)
    if ds.candidates_path is None:
        raise SystemExit(f"{ds.name} has no candidates.yaml")
    inner = ErrorTap(get_provider().inner)  # the network providers; the cache wrapper is ours
    baseline = json.loads(args.baseline.read_text(encoding="utf-8")) if args.baseline else None
    code = 2
    for rnd in range(1, args.max_rounds + 1):
        print(f"\n===== round {rnd}/{args.max_rounds}  {time.strftime('%Y-%m-%d %H:%M:%S')} =====")
        code = run_once(ds, inner, s.cache_dir, args.lang, args.max_phase, args.estimate, baseline)
        if code != 2 or args.estimate or rnd == args.max_rounds or not args.retry_every:
            break
        asked = suggested_wait(inner.last_error)
        wait = max(60.0, asked + 30) if asked is not None else args.retry_every * 60
        print(f"stopped by a limit: waiting {wait / 60:.1f} min before resuming"
              + (" (as asked by the provider)" if asked is not None else ""))
        inner.last_error = ""
        time.sleep(wait)
    return code


if __name__ == "__main__":
    sys.exit(main())
