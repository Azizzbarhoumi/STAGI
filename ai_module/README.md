# STAGI – AI module

Standalone FastAPI module for the STAGI internship platform. It reads a PDF CV, detects
skills, scores the CV for ATS-friendliness, matches a CV against internship offers, ranks
offers, and writes short explanations for companies and students. No database, no
authentication: the CRUD backend calls these endpoints and stores the results.

```
ai_module/
  app/                 FastAPI app and the AI logic
    providers/         LLMProvider interface, Mistral implementation, disk cache
  data/                skills.json (60 skills), offers.json (8 offers), cvs/ (3 test PDFs)
  cache/               recorded LLM + embedding answers (committed: used by AI_MODE=replay)
  scripts/             make_test_cvs.py, evaluate.py, demo.py
  tests/               offline pytest suite (fake provider, no network)
```

## Setup

Python 3.11+ (developed on 3.13).

```bash
cd ai_module
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Environment variables

Put your keys in `ai_module/.env` (git-ignored; `.env.example` lists every option). It is
loaded at startup by `app/config.py`. A variable already set in the shell or system
environment wins over the file, so `$env:AI_MODE="replay"` still works for one command.

| Variable | Default | Meaning |
|---|---|---|
| `MISTRAL_API_KEY` | (empty) | Mistral API key (embeddings, and chat when the chat provider is Mistral). Not needed in `replay` mode. |
| `AI_MODE` | `live` | `live`, `record` or `replay` (see below). |
| `AI_CHAT_PROVIDER` | `groq` | `groq` or `mistral`: who answers the chat calls. Embeddings always use Mistral. |
| `GROQ_API_KEY` | (empty) | Groq API key, needed when `AI_CHAT_PROVIDER=groq`. |
| `GROQ_CHAT_MODEL` | `openai/gpt-oss-120b` | Groq chat model (a production model on Groq's model list). |
| `GROQ_REASONING_EFFORT` | `low` | Sent to gpt-oss models only (part of the cache key). |
| `MISTRAL_CHAT_MODEL` | `ministral-14b-2512` | Mistral chat model, used when `AI_CHAT_PROVIDER=mistral`. |
| `MISTRAL_EMBED_MODEL` | `mistral-embed-2312` | Embedding model. |
| `AI_CACHE_DIR` | `ai_module/cache` | Disk cache folder. |
| `CV_MIN_TEXT_LENGTH` | `200` | Below this many extracted characters a PDF is rejected. |
| `MATCH_W_SEM` / `MATCH_W_COMP` | `0.6` / `0.4` | Weights of the match score. |
| `MATCH_SEM_COS_LOW` / `MATCH_SEM_COS_HIGH` | `0.65` / `0.85` | Cosine band rescaled to `s_sem` in [0, 1]. |
| `AI_TEMPERATURE` / `AI_RANDOM_SEED` | `0` / `42` | Determinism of chat calls. |

**Model choice.** The models were checked on 3 Dec 2026 against Mistral's official model
list and the live API (`GET /v1/models`). `mistral-embed` resolves to `mistral-embed-2312`.
The general-purpose chat model the docs point to, `mistral-small-latest` (Mistral Small 4,
`mistral-small-2603`), answered with a rate limit of 0 requests/minute on the project's API
key, and `mistral-large-latest` is not in that key's tier. The default is therefore
`ministral-14b-2512` (Ministral 3 14B, what `ministral-14b-latest` points to), the strongest
chat model the key can call. On a higher tier set `MISTRAL_CHAT_MODEL=mistral-small-latest`
and re-record the cache. Versions are pinned so cache keys do not change silently.

**Groq for chat (default).** Chat calls (skills pass 2, ATS analysis, explanations) go to Groq
with `openai/gpt-oss-120b`, a production model on Groq's model list: it is much faster than
the Mistral key's tier (about 2 requests/minute) and follows the scoring rubric better than
the 14B Ministral model. Groq has no embedding model, so embeddings (and therefore the
matching scores and their calibration) stay on Mistral. To go back to Mistral for chat, set
`AI_CHAT_PROVIDER=mistral` and re-record.

The cache key includes the model (and the reasoning effort), so answers from different
providers live side by side. For a replay demo, keep `AI_CHAT_PROVIDER` set to the provider
the cache was recorded with (Groq for the committed cache).

**Adding another provider.** Implement `chat_json(messages) -> str` and
`embed(texts) -> list[list[float]]` from `providers/base.py` (see `providers/groq.py`, about
50 lines) and select it in `providers/__init__.py:get_provider()`.

## Run the API

```bash
cd ai_module
uvicorn app.main:app --reload --port 8001
# docs: http://localhost:8001/docs
```

| Method | Path | Body | Returns |
|---|---|---|---|
| POST | `/ai/cv/analyse?lang=fr` | multipart `file` (PDF, max 5 MB) | `{text, skills, analysis}`; 422 + reason if the file is unusable |
| POST | `/ai/match` | `{cv_text, cv_skills, offer}` | `MatchResult` |
| POST | `/ai/recommendations` | `{cv_text, cv_skills, offers}` | `MatchResult[]`, best first |
| POST | `/ai/explain` | `{match, cv_text, offer, audience: "company"\|"student", lang}` | `{text}` |
| GET | `/ai/health` | | mode, models, whether a key is set, number of cache entries |

Errors: 422 invalid file or payload, 502 Mistral unavailable or invalid JSON twice,
503 `cache_miss` in replay mode. Every error body has a `detail` message.

Typical flow for the backend: call `/ai/cv/analyse` once when a student uploads a CV and store
`text` and `skills`; then call `/ai/recommendations` (student view) or `/ai/match` (company
view) with the stored values; call `/ai/explain` with the `MatchResult` you got back.

## How it works

- **PDF** (`pdf.py`): PyMuPDF text extraction. Invalid if the file cannot be opened, is
  password-protected, or yields fewer than `CV_MIN_TEXT_LENGTH` characters (scanned image).
- **Skills** (`skills.py`): pass 1 matches every label and alias of `skills.json` with
  word-boundary rules that also block `+ # . -` (so "C" does not match in "Docker", "C++",
  "C#", "Objective-C" or "C'est"); short upper-case acronyms are case-sensitive. Pass 2 is one
  LLM call that only sees the labels pass 1 missed and must quote the CV excerpt that proves
  each skill; a label outside the list, or an excerpt not found in the CV, is rejected.
- **ATS** (`ats.py`, `ats_checks.py`): scored in two layers so it cannot be generous.
  1. Code measures hard facts on the text: email, phone, LinkedIn/GitHub link, which of the 6
     standard sections exist (Profil/Summary, Formation/Education, Expérience/Experience,
     Projets/Projects, Compétences/Skills, Langues/Languages), how many bullets carry a number
     that is not a year, bullets starting with a vague verb ("Participation", "Helped"...),
     filler words ("motivé", "dynamique"...), recognised technical skills and word count. Each
     fact caps one criterion (for example `impact <= 2 + 16 x share of quantified bullets`,
     `completude` loses points for a missing phone, link or a CV under 450 words).
  2. One LLM call scores five criteria from 0 to 20 (`structure`, `clarte`, `mots_cles`,
     `impact`, `completude`) against written bands, with the measured facts in the prompt and
     a strict calibration (typical student CV 35-60, strong 65-75, 80+ exceptional).
  The final criterion is `min(LLM score, cap)`; `score_ats` is their sum, computed by code.
  The report returns `criteres` (the five sub-scores) and `controles` (which caps lowered the
  score and why), plus strengths, missing skills and at most 5 suggestions tied to a section
  of the CV. `date_analyse` is set by code.
- **Matching** (`matching.py`): `score = 100 * (0.6 * s_sem + 0.4 * c_comp)`.
  `c_comp` = share of the offer's required skills present in the CV skills (0 without
  requirements). `s_sem` = cosine between the CV embedding and the offer embedding (title +
  description + required skills), rescaled linearly from [0.65, 0.85] to [0, 1] and clipped.
  Why: mistral-embed cosines between professional texts are squeezed into a narrow high band
  (0.70 to 0.80 on the 24 test pairs), so clipping to [0, 1] would give every pair about 0.75.
  The band is fixed rather than min-max over the current offers, so a score does not change
  when offers are added. `evaluate.py -v` prints the observed range to recalibrate it.
- **Explanations** (`explain.py`): two short JSON calls grounded in the CV text, the offer and
  the `MatchResult` (3 sentences for companies: strengths, gaps, one interview question; 2 to 3
  actions for students). Markdown that the model adds anyway is stripped.
- **Structured output** (`providers/base.py`): JSON mode, temperature 0, fixed seed, Pydantic
  validation; on invalid JSON one retry that shows the model its error, then `LLMOutputError`.

## Cache and the record / replay demo mode

Every chat and embedding call goes through `providers/cache.py`. The key is
`sha256(kind + model + prompt or text)`; each entry is one JSON file in `cache/chat/` or
`cache/embed/`.

| `AI_MODE` | Behaviour |
|---|---|
| `live` (default) | Use the cache when it has the answer, otherwise call Mistral and save the answer. |
| `record` | Always call Mistral and overwrite the cache entry (refresh). |
| `replay` | Cache only. Never touches the network. A miss raises `CacheMissError` (HTTP 503) naming the missing entry. |

The committed `cache/` already holds every call made by the full demo on the test data,
recorded with the default providers (Groq `openai/gpt-oss-120b` for chat, `mistral-embed-2312`): skills and ATS (fr and
en) for the 3 CVs, all 24 CV × offer matches, company and student explanations in French for
all 24 pairs, and in English for each CV's best offer. Replay of all of it was checked with
both API keys unset.

```bash
# Re-record everything (needs GROQ_API_KEY and MISTRAL_API_KEY; a few minutes with Groq)
AI_MODE=record python scripts/demo.py --top 8 --lang fr --quiet
AI_MODE=record python scripts/demo.py --top 1 --lang en --quiet

# Check the demo works fully offline
AI_MODE=replay python scripts/demo.py --top 8 --quiet
AI_MODE=replay uvicorn app.main:app --port 8001
```

**Important for the demo:** replay only answers requests that are byte-identical to the
recorded ones. Use the 3 PDFs in `data/cvs/` and the 8 offers of `data/offers.json` exactly
as they are (same ids, titles, descriptions and skills), pass back the `text` and `skills`
returned by `/ai/cv/analyse` unchanged, and pass the `MatchResult` returned by `/ai/match`
unchanged to `/ai/explain`. Any other input needs `live` mode (and the key) once; in `live`
mode the answer is then cached too.

On PowerShell, set the mode with `$env:AI_MODE="replay"` before the command.

## Evaluation

```bash
python scripts/evaluate.py        # matrix, top 3, PASS/FAIL
python scripts/evaluate.py -v     # + s_sem, c_comp, raw cosine, detected skills
python scripts/evaluate.py --ats  # + ATS score per CV
```

Results with the committed cache: see [Evaluation results](#evaluation-results) below.

## Tests

```bash
python -m pytest -q
```

The suite runs offline: a fake provider replaces Mistral, `MISTRAL_API_KEY` is blanked and the
cache points to a temporary folder. It covers PDF extraction (valid, empty, corrupt), skill
aliases and word boundaries, the LLM skill pass (labels outside the list and unproven
skills rejected), ATS JSON validation (valid, invalid then retry, invalid twice), matching
(`c_comp` with and without requirements, score bounds, weights, sorting), the cache (record
then replay, replay miss, live reuse) and the endpoints.

## Choices made where the brief was open

- `live` also reads the cache (otherwise it would be the same as `record`); `record` forces
  fresh calls.
- `competences_manquantes` in the ATS report means skills expected for the profile the CV
  targets but not evidenced in it (there is no offer at that stage).
- The LLM skill pass must quote evidence from the CV. This is stricter than the brief, but it
  removed real false positives seen during evaluation (for example TensorFlow for a CV that
  only mentions PyTorch).
- Explanations are requested as JSON `{"text": ...}` so they go through the same validation
  and retry path as the other calls.
- Test CVs: Sami Ben Salah (French, strong), Yasmine Trabelsi (Student B, English, correct
  but fewer numbers), Karim Mansour (Student C, French, vague bullets, odd headings, messy
  dates). Offers are written in English, so matching is tested across languages.

## Known limitations

- Small test set (3 CVs, 8 offers): the weights and the cosine band are calibrated on it and
  should be re-checked on real data.
- Groq's JSON mode occasionally rejects a generation (HTTP 400 `json_validate_failed`); the
  provider then asks again without JSON mode and the answer is still validated.
- LLM answers still need a human eye: suggestions sometimes recommend adding skills the CV
  lacks (they are also listed in `competences_manquantes`), or ask for a number the CV does
  not give (for example "specify the frame rate").
- The ATS score depends a little on the output language and the run (the caps are fixed, the
  LLM part is not): within a few points between French and English. Compare scores within one
  language.
- The measured checks are heuristics on extracted text: a heading spelled differently from the
  lists in `ats_checks.py`, or bullets drawn as images, are not recognised.
- Temperature 0 and a fixed seed make answers stable but not guaranteed identical across
  model updates; the cache is what makes the demo reproducible.
- Replay only works for byte-identical inputs (see above).
- Scanned PDFs are rejected rather than OCR'd. Tables and multi-column layouts are extracted
  in PyMuPDF's reading order, which can mix columns.
- Skill matching only knows the 60 skills of `skills.json`; extend the list (with aliases)
  for new domains.
- With `AI_CHAT_PROVIDER=mistral`, the current Mistral key allows about 2 chat requests per
  minute, so an uncached CV analysis can take up to a minute. Both providers wait and retry on
  HTTP 429.

## Evaluation results

Run of 3 Dec 2026 (chat: Groq `openai/gpt-oss-120b`, embeddings: `mistral-embed-2312`,
weights 0.6 / 0.4, cosine band [0.65, 0.85]); reproduced identically in replay mode with both
API keys unset.

| CV \ offer | #1 RAG agent | #2 Fall detection | #3 Data pipeline | #4 Full-stack | #5 Embedded | #6 NLP chatbot | #7 Pred. maintenance | #8 BI analyst |
|---|---|---|---|---|---|---|---|---|
| Sami Ben Salah | **77.6** | 33.6 | 33.2 | 20.4 | 22.3 | 70.2 | 43.6 | 27.8 |
| Student B (Yasmine) | 33.7 | **84.6** | 40.1 | 26.7 | 40.1 | 41.2 | 51.1 | 31.9 |
| Student C (Karim) | 15.6 | 19.1 | **61.6** | 40.7 | 21.1 | 26.2 | 21.9 | 34.8 |

| CV | Top 3 | Expected | ATS (fr) |
|---|---|---|---|
| Sami Ben Salah | #1 (77.6), #6 (70.2), #7 (43.6) | 1, 6, 7: PASS (full order) | 77 (structure 19, clarté 14, mots-clés 18, impact 15, complétude 11) |
| Student B | #2 (84.6), #7 (51.1), #6 (41.2) | 2: PASS | 54 (20, 8, 15, 3, 8) |
| Student C | #3 (61.6), #4 (40.7), #8 (34.8) | 3, 4: PASS (full order) | 20 (0, 3, 11, 0, 6) |

Raw cosines ranged from 0.702 to 0.799 over the 24 pairs.

What was tuned during evaluation (no result is hard-coded):

1. The first run already passed every expectation, but the LLM skill pass had added skills the
   CVs never mention (TensorFlow, Data visualization for Student B; Deep learning for Sami;
   later Microcontrollers for Student B because of a Jetson Nano). The pass now has to quote
   the CV excerpt for each skill, the excerpt is checked against the CV text, and the prompt
   asks it to be conservative. Student B's skills went from 11 to the 8 the CV really shows,
   which also removed a misleading second place for the embedded-systems offer.
2. The cosine band moved from [0.60, 0.85] to [0.65, 0.85] after seeing the observed range
   (0.70 to 0.80): unrelated pairs now get `s_sem` of about 0.25 instead of 0.40, so a CV no
   longer scores about 25/100 on an offer it has nothing to do with only from the semantic part.
3. ATS scoring was too generous. A single 0-100 score gave 85 / 85 / 50; five sub-scores
   against bands gave 81 / 65 / 43, still high for thin student CVs. Adding the code-measured
   caps gives 77 / 54 / 20: Sami's CV (standard sections, 4 of 5 bullets quantified) stays the
   best but loses points for no LinkedIn/GitHub and only 234 words; Student B has no number in
   any bullet and no phone; Karim has no standard heading, vague bullets and filler words.
4. SQL was removed from Sami's generated CV, because it was not in the profile given in the
   brief and it tied offer #3 with offer #7 on skill coverage.
