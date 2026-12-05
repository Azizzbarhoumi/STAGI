"""A fake AI module behind httpx.MockTransport (same routes and shapes, no network)."""
from __future__ import annotations

import json
from collections import Counter

import httpx

SKILLS = {
    "sami_ben_salah.pdf": ["Python", "RAG", "LLM", "FastAPI", "Vector databases", "LangChain"],
    "yasmine_trabelsi.pdf": ["Python", "OpenCV", "PyTorch", "Deep learning"],
    "karim_mansour.pdf": ["SQL", "PostgreSQL", "React"],
}


class FakeAI:
    def __init__(self):
        self.calls: Counter = Counter()
        self.down = False          # connection refused
        self.miss: set[str] = set()  # paths answering 503 cache_miss

    def _match(self, cv_skills, offer):
        req = offer["required_skills"]
        have = [s for s in req if s in cv_skills]
        c_comp = len(have) / len(req) if req else 0.0
        return {"offer_id": offer["id"], "score": round(100 * (0.6 * 0.5 + 0.4 * c_comp), 2), "s_sem": 0.5,
                "c_comp": c_comp, "matching_skills": have, "missing_skills": [s for s in req if s not in have]}

    def handler(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if self.down:
            raise httpx.ConnectError("refused", request=request)
        self.calls[path] += 1
        if path in self.miss:
            return httpx.Response(503, json={"detail": "cache_miss"})
        if path == "/ai/health":
            return httpx.Response(200, json={"mode": "replay", "chat_model": "fake", "cache_entries": 0})
        if path == "/ai/cv/analyse":
            body = request.content
            name = next((n for n in SKILLS if n.encode() in body), "other.pdf")
            lang = request.url.params.get("lang", "fr")
            if b"%PDF-broken" in body:
                return httpx.Response(422, json={"detail": "unreadable PDF"})
            report = {
                "score_ats": 80, "label": "good", "mode": "generic",
                "blocks": {"parsing": {"earned": 20, "max": 25}, "content": {"earned": 27, "max": 35},
                           "skills": {"earned": 33, "max": 40}},
                "items": [{"block": "content", "id": "quantified", "label": "Quantified results", "earned": 5,
                           "max": 10, "evidence": "2 of 5", "fix": f"Add numbers [{lang}]"},
                          {"block": "parsing", "id": "email", "label": "Email", "earned": 2, "max": 2,
                           "evidence": "x@y", "fix": None}],
                "ats_view": {"name": "Test", "skills": SKILLS.get(name, [])},
            }
            plan = {"score_ats": 80, "steps": [{"item_id": "quantified", "points_gain": 5}], "potential_gain": 5,
                    "potential_score": 85, "potential_label": f"up to 85 [{lang}]", "disclaimer": "potential", "notes": []}
            return httpx.Response(200, json={"text": f"CV text of {name}", "skills": SKILLS.get(name, []),
                                             "analysis": report, "plan": plan})
        data = json.loads(request.content or b"{}")
        if path == "/ai/recommendations":
            res = [self._match(data["cv_skills"], o) for o in data["offers"]]
            return httpx.Response(200, json=sorted(res, key=lambda m: -m["score"]))
        if path == "/ai/match":
            return httpx.Response(200, json=self._match(data["cv_skills"], data["offer"]))
        if path == "/ai/explain":
            return httpx.Response(200, json={"text": f"{data['audience']} text for offer {data['offer']['id']} [{data['lang']}]"})
        if path == "/ai/skill-gaps":
            return httpx.Response(200, json={"offers_considered": [o["id"] for o in data["offers"]][:data["top_n"]],
                                             "gaps": [{"skill": "Docker", "priority": 1, "offers_affected": 1,
                                                       "offer_ids": [3], "score_gain": 8.0, "how_to_learn": f"Practise [{data['lang']}]"}],
                                             "notes": []})
        return httpx.Response(404, json={"detail": "not found"})
