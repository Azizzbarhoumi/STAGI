import json
from pathlib import Path

import pytest

from app.providers.cache import CachedProvider, CacheMissError, cache_key
from tests.conftest import FakeProvider

MSGS = [{"role": "system", "content": "Return JSON."}, {"role": "user", "content": "hello"}]


def test_record_then_replay_same_result(tmp_path: Path) -> None:
    inner = FakeProvider(['{"answer": 1}'])
    recorder = CachedProvider(inner, mode="record", cache_dir=tmp_path)
    chat = recorder.chat_json(MSGS)
    vecs = recorder.embed(["a text", "another text"])

    offline = FakeProvider()  # would fail if called
    replayer = CachedProvider(offline, mode="replay", cache_dir=tmp_path)
    assert replayer.chat_json(MSGS) == chat
    assert replayer.embed(["a text", "another text"]) == vecs
    assert offline.chat_calls == [] and offline.embed_calls == []


def test_replay_miss_fails_loudly(tmp_path: Path) -> None:
    replayer = CachedProvider(FakeProvider(), mode="replay", cache_dir=tmp_path)
    with pytest.raises(CacheMissError, match="AI_MODE=replay"):
        replayer.chat_json(MSGS)
    with pytest.raises(CacheMissError, match="embed"):
        replayer.embed(["never seen"])


def test_live_mode_reuses_cache(tmp_path: Path) -> None:
    inner = FakeProvider(['{"answer": 1}'])
    live = CachedProvider(inner, mode="live", cache_dir=tmp_path)
    assert live.chat_json(MSGS) == live.chat_json(MSGS)
    assert len(inner.chat_calls) == 1
    live.embed(["x"])
    live.embed(["x", "y"])
    assert inner.embed_calls == [["x"], ["y"]]  # only the miss is sent


def test_record_mode_always_calls_and_overwrites(tmp_path: Path) -> None:
    inner = FakeProvider(['{"v": 1}', '{"v": 2}'])
    rec = CachedProvider(inner, mode="record", cache_dir=tmp_path)
    rec.chat_json(MSGS)
    rec.chat_json(MSGS)
    assert len(inner.chat_calls) == 2
    assert CachedProvider(FakeProvider(), mode="replay", cache_dir=tmp_path).chat_json(MSGS) == '{"v": 2}'


def test_key_depends_on_model_and_prompt(tmp_path: Path) -> None:
    assert cache_key("chat", "m1", "p") != cache_key("chat", "m2", "p")
    assert cache_key("chat", "m1", "p") != cache_key("chat", "m1", "q")
    CachedProvider(FakeProvider(['{"a": 1}']), mode="live", cache_dir=tmp_path).chat_json(MSGS)
    files = list((tmp_path / "chat").glob("*.json"))
    assert len(files) == 1
    entry = json.loads(files[0].read_text(encoding="utf-8"))
    assert entry["model"] == "fake-chat" and entry["response"] == '{"a": 1}'


def test_unknown_mode_rejected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(ValueError):
        CachedProvider(FakeProvider(), mode="offline", cache_dir=tmp_path)
    from app.config import get_settings

    monkeypatch.setenv("AI_MODE", "offline")
    with pytest.raises(ValueError):
        get_settings()
