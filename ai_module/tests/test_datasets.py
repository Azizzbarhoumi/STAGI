"""Datasets: registry and --dataset defaults, CV rendering, cache protection, expectations."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import fitz
import pytest

from app.providers.cache import cache_key
from app.skills import reference_labels
from tests.conftest import FakeProvider

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import datasets  # noqa: E402
import make_cvs_from_spec  # noqa: E402
import record_dataset  # noqa: E402

DOMAIN_OFFERS = {"genai": {101, 102}, "vision": {103, 104}, "data_eng": {105, 106}, "fullstack": {107, 108},
                 "embedded": {109}, "bi": {110}, "cyber": {111}, "mlops": {112}}


# ---- --dataset ------------------------------------------------------------------------------------
def test_default_dataset_is_demo_v1_and_unchanged():
    assert datasets.DEFAULT == "demo-v1"
    demo = datasets.load()
    assert demo.name == "demo-v1"
    assert demo.offers_path == ROOT / "data" / "offers.json"
    assert demo.cvs_dir == ROOT / "data" / "cvs"
    assert demo.candidates() == [] and demo.demo() is None
    assert [o["id"] for o in demo.offers()] == list(range(1, 9))


def test_extended_dataset_files():
    ext = datasets.load("extended-v1")
    assert ext.offers_path == ROOT / "data" / "sets" / "extended-v1" / "offers.json"
    assert ext.cvs_dir == ROOT / "data" / "sets" / "extended-v1" / "cvs"
    assert len(ext.offers()) == 12 and len(ext.candidates()) == 10
    for c in ext.candidates():
        assert (ext.cvs_dir / c["file"]).is_file()


def test_unknown_dataset_is_refused():
    with pytest.raises(SystemExit, match="unknown dataset"):
        datasets.load("nope")


def test_evaluate_cli_defaults_to_demo_v1():
    out = subprocess.run([sys.executable, str(ROOT / "scripts" / "evaluate.py"), "--help"],
                         capture_output=True, text=True, encoding="utf-8", check=True).stdout
    assert "--dataset" in out and "default demo-v1" in " ".join(out.split())


# ---- CV rendering --------------------------------------------------------------------------------
@pytest.mark.parametrize("cid", ["c01", "c07"])  # a standard CV and one with non-standard French headings
def test_spec_renders_one_page_pdf(tmp_path, cid):
    spec = next(c for c in datasets.load("extended-v1").candidates() if c["id"] == cid)
    out = tmp_path / "cv.pdf"
    make_cvs_from_spec.render(spec, out)
    assert make_cvs_from_spec.check(spec, out) == []
    doc = fitz.open(out)
    assert doc.page_count == 1
    text = doc[0].get_text()
    assert spec["contact"]["email"] in text and spec["name"].upper() in text


def test_too_long_spec_is_refused(tmp_path):
    spec = json.loads(json.dumps(datasets.load("extended-v1").candidates()[0]))
    spec["entries"] = spec["entries"] * 6
    with pytest.raises(make_cvs_from_spec.PageFull):
        make_cvs_from_spec.render(spec, tmp_path / "cv.pdf")


def test_committed_pdfs_match_their_spec():
    ext = datasets.load("extended-v1")
    for spec in ext.candidates():
        assert make_cvs_from_spec.check(spec, ext.cvs_dir / spec["file"]) == [], spec["id"]


# ---- expectations --------------------------------------------------------------------------------
def test_offers_are_valid():
    labels = set(reference_labels())
    offers = datasets.load("extended-v1").offers()
    assert len({o["id"] for o in offers}) == 12
    for o in offers:
        assert len(o["required_skills"]) == 5 and set(o["required_skills"]) <= labels, o["id"]
        assert set(o.get("nice_to_have_skills", [])) <= labels, o["id"]


def test_candidate_expectations_are_consistent():
    ext = datasets.load("extended-v1")
    offer_ids = {o["id"] for o in ext.offers()}
    cands = ext.candidates()
    assert len({c["id"] for c in cands}) == len(cands)
    tiers = [c["expectations"]["quality_tier"] for c in cands]
    assert (tiers.count("strong"), tiers.count("medium"), tiers.count("weak")) == (2, 4, 4)
    assert sorted(c.get("lang") for c in cands).count("fr") == 2
    covered = set()
    for c in cands:
        e = c["expectations"]
        assert e["expected_top1"] in offer_ids and set(e["expected_top3"]) <= offer_ids, c["id"]
        assert e["expected_top1"] in e["expected_top3"] and len(e["expected_top3"]) <= 3, c["id"]
        lo, hi = e["expected_ats_range"]
        assert 0 <= lo < hi <= 100, c["id"]
        assert e["domain"] in DOMAIN_OFFERS, c["id"]
        assert e["expected_top1"] in DOMAIN_OFFERS[e["domain"]], c["id"]
        covered.add(e["domain"])
        for d in e.get("cross_domain", []):  # a cross-domain top 3 has offers of every domain
            assert DOMAIN_OFFERS[d] & set(e["expected_top3"]), (c["id"], d)
    assert covered == set(DOMAIN_OFFERS)
    assert sum(1 for c in cands if c["expectations"].get("cross_domain")) == 2
    demo = ext.demo()
    ids = {c["id"] for c in cands}
    assert demo["offer"] in offer_ids and demo["student"] in demo["applicants"] and set(demo["applicants"]) <= ids


# ---- cache protection ----------------------------------------------------------------------------
class SkillsFake(FakeProvider):
    """Answers every chat with an empty skill list (valid for the skill extraction call)."""

    cache_tag = "fake-chat"

    def __init__(self):
        super().__init__(lambda messages: '{"skills": []}')


def test_protected_cache_never_overwrites(tmp_path):
    msgs = [{"role": "user", "content": "x"}]
    key = cache_key("chat", "fake-chat", json.dumps(msgs, ensure_ascii=False, sort_keys=True))
    existing = tmp_path / "chat" / f"{key}.json"
    existing.parent.mkdir(parents=True)
    existing.write_text('{"response": "old"}', encoding="utf-8")

    inner = SkillsFake()
    cache = record_dataset.ProtectedCache(inner, tmp_path)
    assert cache.chat_json(msgs) == "old" and inner.chat_calls == []  # a hit is never re-asked
    with pytest.raises(record_dataset.ProtectedEntryError):
        cache._write("chat", key, {"response": "new"})
    assert existing.read_text(encoding="utf-8") == '{"response": "old"}'
    cache.chat_json([{"role": "user", "content": "y"}])  # a miss is added
    assert len(cache.written) == 1 and not list(tmp_path.glob("*/*.tmp"))


def test_recording_only_adds_entries(tmp_path, capsys):
    """A recording pass in a temporary cache: pre-existing entries stay byte-identical."""
    ext = datasets.load("extended-v1")
    inner = SkillsFake()
    # pre-existing entries: one unrelated, one the dataset needs (an offer embedding)
    from app.matching import offer_text
    from app.schemas import Offer

    offer = Offer(**ext.offers()[0])
    pre = {
        tmp_path / "chat" / ("0" * 64 + ".json"): '{"response": "unrelated"}',
        tmp_path / "embed" / f"{cache_key('embed', inner.embed_model, offer_text(offer))}.json":
            json.dumps({"vector": [0.5, 0.5, 0.5]}),
    }
    for path, body in pre.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    before = record_dataset.snapshot(tmp_path)

    code = record_dataset.run_once(ext, inner, tmp_path, "en", max_phase=1, only_estimate=False)
    out = capsys.readouterr().out
    assert code == 0, out
    assert "pre-existing entries: all byte-identical" in out
    assert record_dataset.verify(before, tmp_path) == []
    for path, body in pre.items():
        assert path.read_text(encoding="utf-8") == body
    after = record_dataset.snapshot(tmp_path)
    assert len(after) > len(before)  # the dataset's embeddings and skill answers were added
    # the offer whose embedding was already cached was never sent again
    assert all(offer_text(offer) not in batch for batch in inner.embed_calls)
    # a second pass finds nothing to do and sends nothing
    calls = len(inner.chat_calls) + len(inner.embed_calls)
    assert record_dataset.run_once(ext, inner, tmp_path, "en", max_phase=1, only_estimate=False) == 0
    assert len(inner.chat_calls) + len(inner.embed_calls) == calls
