# STAGI

STAGI is an internship-matching platform for students, companies and an administrator. This repository
holds the **front end** (React + Astryx, `frontend/`), the **backend API** (FastAPI + PostgreSQL) and
the **AI module** (`ai_module/`, frozen, see [its README](ai_module/README.md)). The backend calls the
AI module over HTTP and never imports its code. Every route is documented below.

```
STAGI/
  docker-compose.yml     db (PostgreSQL 16) + ai (AI module, replay mode) + backend + frontend
  docker/                ai.Dockerfile: image of ai_module built without touching that folder
  backend/
    app/                 FastAPI app: models (11 tables), routers, AI client and AI service
    alembic/             migrations
    tests/               offline pytest suite (SQLite + fake AI module)
  frontend/              React 19 + Vite + Astryx web app (see "Front end" below)
    e2e/demo.spec.ts     Playwright test of the demo golden path
  demo_backup/           screenshots of each golden-path step, taken by that test
  docs/                  UML diagrams, mockups, use_case_coverage.md
  scripts/
    demo_scenario.py     plays the 8 demo steps through the HTTP API
  ai_module/             the AI module (do not modify: the replay cache depends on it)
```

## Start everything (one command)

Docker Desktop must be running.

```bash
docker compose up --build -d
```

At start-up the backend applies the migrations and seeds the demo data. The seed does nothing
if users already exist.

- Web app: http://localhost:3000 (demo accounts one click away on the sign-in page)
- API and Swagger: http://localhost:8000/docs. Click **Authorize** and use a demo account's
  email and password.
- AI module: http://localhost:8001/docs
- PostgreSQL: `localhost:5432`, user `stagi`, password `stagi`, database `stagi`

Reset the demo data before a run, then play the scenario:

```bash
docker compose exec -T backend python -m app.seed --reset
python scripts/demo_scenario.py            # needs: pip install httpx
```

The script prints each step and its checks and ends with `DEMO SCENARIO OK` (exit code 0).
It was run with the AI module in replay mode and both API keys unset. All 8 steps passed, and
every AI result came from the committed cache.

Compose passes `GROQ_API_KEY` and `MISTRAL_API_KEY` from your shell to the AI container. Replay
mode never uses them, but to be sure they are unset (PowerShell):

```powershell
$env:MISTRAL_API_KEY=''; $env:GROQ_API_KEY=''; docker compose up --build -d
```

Stop everything with `docker compose down`. Add `-v` to also delete the database and the
uploaded PDFs.

### Without Docker (development)

```bash
# AI module, replay mode, no key (PowerShell: $env:AI_MODE="replay"; $env:AI_DOTENV="0")
cd ai_module && AI_MODE=replay AI_DOTENV=0 uvicorn app.main:app --port 8001
# backend (needs a PostgreSQL: docker compose up -d db)
cd backend
python -m venv .venv && .venv/Scripts/activate      # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python -m app.seed
uvicorn app.main:app --port 8000
# tests (SQLite and a fake AI module, no network, no PostgreSQL)
pytest
```

## Front end

`frontend/` is a React 19 + TypeScript app built with Vite and the
[Astryx](https://www.npmjs.com/package/@astryxdesign/core) design system (0.7.18, beta): every
component, layout and template comes from Astryx, with icons from Heroicons. There is no Tailwind and
no other component library. The theme `stagi` (`src/themes/stagi/`) is Astryx's neutral theme with
one blue accent, a 16 px base font and 14 px supporting text.

The UI is in English: all strings are in `src/lib/i18n.ts`, and the backend's French status values
are shown as English badges, mapped in `src/lib/status.ts`. AI texts are shown as received. Dates are
in Tunis time (`Dec 10, 2026, 10:00`); interview times are typed in Tunis time and sent with `+01:00`.
The API client is typed from the backend's OpenAPI schema (`openapi-fetch`, types in
`src/api/schema.d.ts`, regenerated with `npm run gen:api` after dumping `frontend/openapi.json`).

Screens, by role (each use case of the diagram and its screen: [docs/use_case_coverage.md](docs/use_case_coverage.md)):

- **Student**: My CV (upload, ATS score, points lost, plan, what the ATS sees), Recommended offers
  (RapportCompatibilite: score breakdown, matched and missing skills, advice; plus skills to work on),
  All offers (search and filters), Offer detail and Apply, My applications (edit message, withdraw,
  confirm or cancel the interview), Notifications, Profile.
- **Company**: My offers (create, edit, publish, close, publish again, delete a draft), Applications
  ranked by match score (search, minimum score, shortlisted only), Candidate (breakdown, why this
  score, CV, Decision: shortlist, accept, refuse; schedule an interview), Interviews (change, cancel,
  mark completed), Company profile.
- **Administrator**: Pending companies (validate, reject), Users (suspend, reactivate), Offer
  moderation (flag, restore), Statistics (StatistiquesGlobales).

The header has a bell with the unread count and, in demo builds, an account switcher.

### Run it

With Compose it is the `frontend` service on http://localhost:3000 (a production build served by
`vite preview`). For development, with the backend on port 8000:

```powershell
cd frontend
npm ci
$env:VITE_DEMO_QUICK_LOGIN='true'; npm run dev      # http://localhost:5173
```

| Variable (build time) | Default | Meaning |
|---|---|---|
| `VITE_API_URL` | `http://localhost:8000` | backend URL, as the browser sees it |
| `VITE_DEMO_QUICK_LOGIN` | `true` in Compose, unset in `npm run dev` | shows the demo accounts on the sign-in page and the account switcher in the header |

Quick login reads the "Demo accounts" table of this README at build time, so the credentials are
written in one place only. Turn it off for anything but a demo. The backend accepts browser calls
from the origins in `CORS_ORIGINS` (default: ports 3000 and 5173 of localhost).

### Demo test

`frontend/e2e/demo.spec.ts` plays the golden path in the browser on the demo-v1 seed:

1. The administrator validates Atlas AI Labs.
2. Atlas publishes "Commercial AI agent (RAG)".
3. Sami uploads his CV (ATS 80).
4. His recommendations show that offer first (78).
5. Sami, Yasmine and Karim apply.
6. Atlas sees them ranked (Sami 78, Yasmine 34, Karim 16), shortlists Sami and schedules an interview
   on Dec 10, 2026, 10:00.
7. Sami confirms the interview.
8. The administrator opens the statistics.

It resets the database first and saves one screenshot per step in `demo_backup/`. Run it against the
running stack:

```powershell
cd frontend
npm run e2e
```

It uses Microsoft Edge (`E2E_CHANNEL`, default `msedge`), so no browser download is needed.
`E2E_BASE_URL` changes the target (default http://localhost:3000) and `E2E_SKIP_RESET=1` keeps the
data. The test fails if any screen shows "AI analysis unavailable" and checks the real scores (ATS 80,
match 78), so start it once the `ai` service is healthy (`docker compose ps`). Last run: passed in 23 s
against Compose, AI module in replay mode with both keys empty, every AI call answered 200.

### Astryx notes (beta)

No Astryx component had to be replaced. Workarounds used:

- An icon-only `Button` does not show a badge, so the unread count in the header is a separate
  `Badge` next to the bell.
- `Button icon` needs an `<Icon />` element; a string is rendered as text.
- `DateInput` and `DateTimeInput` use branded string types for their value: the app casts its ISO
  strings to the prop type (`src/components/InterviewForm.tsx`).
- The neutral theme's supporting text is 12 px; the `stagi` theme sets `--font-size-sm` to 14 px.
- Table columns take no numeric `width`.

### Backend changes made for the front end

All covered by `backend/tests/test_frontend_routes.py` (8 tests; the full suite passes, 38 tests).

| Change | Why |
|---|---|
| CORS middleware, origins in `CORS_ORIGINS` | the browser app runs on another port than the API |
| `GET /offres/competences` | skill picker of the offer form (the AI's skill catalogue) |
| `PATCH /entreprise/profil` | use case "Gérer son profil" for companies |
| `DELETE /entreprise/offres/{id}` (409 once it has applications) | use case "supprimer une offre" |
| `PATCH /entreprise/entretiens/{id}` (back to Planned) | change an interview's time or place |
| `PATCH /etudiant/candidatures/{id}` (while Pending) | use case "modifier sa candidature" (the message) |
| `GET /admin/utilisateurs`, `POST .../suspendre`, `.../reactiver` | use case "Gérer les utilisateurs" |
| `GET /admin/offres`, `POST .../signaler`, `.../retablir`; migration `b7c1d2e3f4a5` adds the offer status `signalee` and `motif_signalement` | use case "Modérer les offres" |
| Interviews carry the offer title, student name and company name; student applications carry their message | the interview lists and the edit-message dialog need them without extra calls |
| `opentelemetry-api<1.46` in `requirements.txt` | 1.46 breaks the telemetry hook of FastAPI 0.165 (`get_logger` signature): every request in the Docker image returned 500 |

## Environment variables

Backend settings are read from the environment, or from `backend/.env`.

| Variable | Default | Meaning |
|---|---|---|
| `DATABASE_URL` | `postgresql+psycopg://stagi:stagi@localhost:5432/stagi` | SQLAlchemy URL |
| `JWT_SECRET` | `change-me-in-production-use-32-bytes-or-more` | signing key of the access tokens (set a real one outside the demo) |
| `JWT_EXPIRE_MINUTES` | `720` | token lifetime |
| `BCRYPT_ROUNDS` | `12` | password hashing cost |
| `AI_BASE_URL` | `http://localhost:8001` | AI module (`http://ai:8001` in Compose) |
| `AI_TIMEOUT_S` | `60` | timeout of every AI call; past it the result is "AI analysis unavailable" |
| `AI_LANG` | `en` | language of the AI texts. The replay cache is complete in English only (French has no plan wording and no learning tips) |
| `AI_ADVICE_TOP_N` | `5` | student advice computed with the recommendations for the N best offers (the others on demand) |
| `AI_SKILL_GAPS_TOP_N` | `5` | offers considered by the skill gaps |
| `UPLOAD_DIR` | `backend/uploads` | where uploaded PDFs are stored (`/uploads` volume in Compose) |
| `MAX_UPLOAD_MB` | `5` | maximum PDF size |
| `SEED_DATA_DIR` | `ai_module/data` | `offers.json`, `skills.json` and the demo CVs (mounted read-only in Compose) |
| `CORS_ORIGINS` | `["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:5173"]` | origins allowed to call the API from a browser (JSON list) |

Compose also reads these from your shell or a root `.env` file:

- `AI_MODE`: `replay` by default (cache only, no network, no key).
- `GROQ_API_KEY` and `MISTRAL_API_KEY`: only needed for `live` mode.
- `AI_LANG` and `JWT_SECRET`.

The AI container never reads `ai_module/.env`.

## Demo accounts

These are created by the seed. All emails are fictional.

| Role | Email | Password | State |
|---|---|---|---|
| Administrator | `admin@stagi.example.com` | `Admin123!` | |
| Company | `rh@atlas-ai.example.com` | `Entreprise123!` | Atlas AI Labs, **pending**. Offers #1 (draft) and #6 (published, hidden until the company is validated) |
| Company | `rh@carthage-data.example.com` | `Entreprise123!` | Carthage Data, validated. Offers #3, #7, #8 |
| Company | `rh@medina-tech.example.com` | `Entreprise123!` | Medina Tech, validated. Offers #2, #4, #5 |
| Student | `sami.bensalah@example.com` | `Etudiant123!` | CV `ai_module/data/cvs/sami_ben_salah.pdf` |
| Student | `yasmine.trabelsi@example.com` | `Etudiant123!` | CV `ai_module/data/cvs/yasmine_trabelsi.pdf` |
| Student | `karim.mansour@example.com` | `Etudiant123!` | CV `ai_module/data/cvs/karim_mansour.pdf` |

The 8 offers are seeded from `ai_module/data/offers.json` and match it exactly: the same ids, titles,
descriptions, durations, cities and required skills, in the same order. A test checks this. The
skills catalogue (`competence`) also holds the AI module's 60 skills.

## Demo path

These are the steps `scripts/demo_scenario.py` plays. You can also follow them by hand in Swagger.

| # | Who | Calls | What you see (replay values) |
|---|---|---|---|
| 1 | Administrator | `GET /admin/entreprises?statut=en_attente`, `POST /admin/entreprises/1/valider` | Atlas AI Labs becomes validated and gets the notification "Your company Atlas AI Labs has been validated" |
| 2 | Atlas AI Labs | `POST /entreprise/offres/1/publier` | "Commercial AI agent (RAG)" is published, so students now see all 8 offers |
| 3 | Sami | `POST /etudiant/cv` (the PDF), then `GET /etudiant/cv` | ATS score 80/100 "strong" (parsing 20.5/25, content 27/35, skills 32.27/40), the items that lost points with their fix, a plan "up to 90" with 6 steps and one rewritten bullet, and what the ATS sees |
| 4 | Sami | `GET /etudiant/recommandations`, `GET /etudiant/competences-a-travailler` | Offer #1 is first at 77.6 (all 5 required skills), then #6 at 70.2 (missing NLP), each with advice. Skills to learn: NLP, Pandas, Scikit-learn... (+8 match points each, with a tip) |
| 5 | Sami (Yasmine and Karim too) | `POST /etudiant/candidatures {"offre_id": 1}` | The match and the company-facing explanation are stored in the application |
| 6 | Atlas AI Labs | `GET /entreprise/offres/1/candidatures`, `GET /entreprise/candidatures/{id}`, `GET .../cv`, `POST .../statut {"statut":"preselectionnee"}`, `POST .../entretiens` | Ranking: Sami 77.6, Yasmine 33.7, Karim 15.6, each with the breakdown and "why this score". The company shortlists Sami and invites him to an interview |
| 7 | Sami | `GET /notifications?non_lues=true`, `POST /etudiant/entretiens/{id}/confirmer` | The shortlist and interview notifications. He confirms, and the company is notified |
| 8 | Administrator | `GET /admin/statistiques` | 3 companies validated, 8 offers published, 3 applications, 1 confirmed interview, average ATS 56.0 |

### The extended dataset (extended-v1)

The AI module has a second dataset (see "Datasets" in `ai_module/README.md`): 12 offers (ids
101-112) and 10 fictional candidates. To run the demo on it:

```bash
docker compose exec -T backend python -m app.seed --reset --dataset extended-v1
python scripts/demo_scenario.py --dataset extended-v1
```

The seed then creates six fictional companies owning the 12 offers (Lexia Legal AI is pending and
owns offer 101 as a draft), one student account per candidate (`firstname.lastname@example.com`,
password `Etudiant123!`), and the same admin account. The scenario plays the same 8 steps with
Lina Haddad as the main student, offer 101 "Assistant juridique génératif (RAG)", and Nour Hammami
and Hedi Saidi as the other applicants. Without `--dataset` both commands use `demo-v1`, as before.

## Data model

There are 11 tables, with French identifiers. AI results are stored in JSONB columns.

| Table | Key columns |
|---|---|
| `utilisateur` | `email` (unique), `mot_de_passe_hash` (bcrypt), `role` (`etudiant`/`entreprise`/`admin`), `statut` (`actif`/`suspendu`) |
| `etudiant` | `utilisateur_id`, `prenom`, `nom`, `telephone`, `universite`, `niveau_etude`, `ville` |
| `entreprise` | `utilisateur_id`, `nom`, `secteur`, `ville`, `description`, `site_web`, `statut` (`en_attente`/`validee`/`rejetee`), `date_validation` |
| `offre_stage` | `entreprise_id`, `titre`, `description`, `duree` (months), `ville`, `statut` (`brouillon`/`publiee`/`fermee`), `date_limite`, `date_publication` |
| `competence` | `libelle` (unique) |
| `offre_competence` | `offre_id`, `competence_id`, `ordre` (the AI module embeds the skills in order) |
| `cv` | `etudiant_id`, `fichier_pdf` (path under `UPLOAD_DIR`), `nom_fichier`, `texte_extrait` and `competences` (JSONB), stored exactly as the AI module returned them, `date_import` |
| `analyse_cv` | `cv_id`, `statut_ia` (`ok`/`indisponible`), `erreur_ia`, `score_ats`, `label`, **`rapport`** (full ATS report), **`plan`**, **`recommandations`** + `recommandations_cle`, **`lacunes`** + `lacunes_cle`, `date_analyse` |
| `candidature` | `etudiant_id`, `offre_id` (unique pair), `cv_id`, `statut` (`soumise`/`preselectionnee`/`entretien`/`acceptee`/`refusee`/`retiree`), `score_matching`, **`detail_matching`**, `message`, `date_depot`, `date_maj` |
| `entretien` | `candidature_id`, `date_heure`, `mode` (`presentiel`/`visio`/`telephone`), `lieu`, `statut` (`propose`/`confirme`/`annule`/`termine`), `commentaire` |
| `notification` | `utilisateur_id`, `type`, `message`, `lien` (API path of the object), `lue`, `date_creation` |

Every status change writes a notification:

- A company is validated or rejected: the company is notified.
- An offer is published or closed: the company is notified.
- A new application arrives, or a student withdraws one: the company is notified.
- An application is shortlisted, accepted or rejected: the student is notified.
- An interview is proposed or cancelled by the company: the student is notified.
- An interview is confirmed or cancelled by the student: the company is notified.
- A new company registers: the administrators are notified.

## AI integration

`backend/app/ai_client.py` makes the HTTP calls and `backend/app/ai_service.py` stores the results.

| When | AI call | Stored in | Recomputed when |
|---|---|---|---|
| CV upload (`POST /etudiant/cv`) | `POST /ai/cv/analyse?with_plan=true&lang=en` | `cv.texte_extrait`, `cv.competences`, `analyse_cv.rapport`, `plan`, `score_ats`, `label` | the student uploads a new CV, or calls `POST /etudiant/cv/{id}/analyser` after a failure |
| Recommendations | `POST /ai/recommendations` (published offers), then `POST /ai/explain audience=student` for the top `AI_ADVICE_TOP_N` | `analyse_cv.recommandations`, keyed by a hash of the offer set (content included) | the published offers change, or there is a new CV |
| Offer detail | `POST /ai/explain audience=student` if that offer has no advice yet | added to `analyse_cv.recommandations` | never |
| Skills to work on | `POST /ai/skill-gaps` (published offers, `top_n=5`) | `analyse_cv.lacunes`, keyed by the offer set | the published offers change, or there is a new CV |
| Apply | `POST /ai/match`, then `POST /ai/explain audience=company` | `candidature.score_matching`, `candidature.detail_matching` = `{disponible, match, explication, lang, date_calcul}` | the company calls `POST /entreprise/candidatures/{id}/recalculer` after a failure |

Pages read the stored results and never call the AI module again on a page load.

**Failures.** Every call has a timeout (`AI_TIMEOUT_S`). When the AI module is down, too slow,
misses its replay cache (503) or its provider fails (502), the backend keeps working:

- The upload is stored with `statut_ia = indisponible`.
- The application is created with `score_matching = null`, and ranked last.
- Recommendations still list the offers, without scores.
- Each of these responses carries `"ia": {"disponible": false, "message": "AI analysis unavailable: <reason>"}`.

A PDF that the AI module cannot read (not a PDF, empty, encrypted) is rejected with **422** and
is not stored. A scanned PDF is not an error: it gets a low-score report.

**Replay cache.** The AI module in replay mode only answers inputs it has recorded. The backend
therefore keeps the inputs unchanged:

- It sends the offers with the exact keys and values of `offers.json` (`app/ai_payload.py`).
- It sends back `text` and `skills` exactly as `/ai/cv/analyse` returned them.
- It passes the `MatchResult` unchanged to `/ai/explain`.
- It sends the offers sorted by id and uses `lang=en`.

The skill-gap learning tips were recorded with all 8 offers published. With a different set of
offers, the gaps and numbers stay correct but the tips come back as a note. Any new CV, offer or
edit needs `AI_MODE=live` and the keys once.

## API

All routes take and return JSON unless noted. Authenticate with
`Authorization: Bearer <access_token>` from `/auth/login`. The role guard returns 401 without a
valid token and 403 when the role is wrong. The full schemas are in Swagger
(http://localhost:8000/docs). The examples below are real responses from the demo, trimmed
(`...`).

### Auth (`/auth`)

| Method | Path | Who | Body | Returns |
|---|---|---|---|---|
| POST | `/auth/login` | anyone | `{email, password}` | `{access_token, token_type, role, utilisateur_id}` |
| POST | `/auth/token` | anyone | form `username`, `password` (Swagger Authorize) | same |
| POST | `/auth/register/etudiant` | anyone | `{email, password (8+), prenom, nom, telephone?, universite?, niveau_etude?, ville?}` | token (201) |
| POST | `/auth/register/entreprise` | anyone | `{email, password, nom, secteur?, ville?, description?, site_web?}` | token (201). The company is `en_attente` and the admins are notified |
| GET | `/auth/me` | logged in | | `{id, email, role, statut, etudiant?, entreprise?}` |

```http
POST /auth/login
{"email": "sami.bensalah@example.com", "password": "Etudiant123!"}
```
```json
{"access_token": "eyJhbGciOiJIUzI1NiIs...", "token_type": "bearer", "role": "etudiant", "utilisateur_id": 5}
```

### Offers, public (`/offres`)

| Method | Path | Query | Returns |
|---|---|---|---|
| GET | `/offres` | `q` (title or description), `ville`, `competence` | published offers of validated companies, as `OffreOut[]` |
| GET | `/offres/{id}` | | `OffreOut` (404 if not published) |

```http
GET /offres?competence=SQL
```
```json
[{"id": 3, "titre": "Data pipeline engineer", "description": "Our data team ingests sales and logistics data...",
  "duree": 4, "ville": "Tunis", "statut": "publiee", "date_limite": "2027-03-31",
  "date_publication": "2026-12-04T10:39:28Z", "competences": ["Python", "SQL", "Airflow", "Docker", "PostgreSQL"],
  "entreprise": {"id": 2, "nom": "Carthage Data", "ville": "Tunis"}, "nb_candidatures": null}, "..."]
```

### Student (`/etudiant`, role `etudiant`)

| Method | Path | Body | Returns |
|---|---|---|---|
| GET / PATCH | `/etudiant/profil` | `EtudiantUpdate` | profile |
| POST | `/etudiant/cv` | multipart `file` (PDF, 5 MB max) | `CVOut` (201). 422 if unreadable |
| GET | `/etudiant/cv` | | latest `CVOut` (404 if none) |
| GET | `/etudiant/cvs` | | every `CVOut`, newest first |
| GET | `/etudiant/cv/{id}/pdf` | | the PDF |
| POST | `/etudiant/cv/{id}/analyser` | | `CVOut`, retrying the AI analysis if it failed |
| GET | `/etudiant/recommandations` | | `{cv_id, ia, recommandations[]}` sorted by match score |
| GET | `/etudiant/offres/{id}` | | offer detail with my match, advice, `deja_postule`, `candidature_id` (for the Apply button) |
| GET | `/etudiant/competences-a-travailler` | | `{cv_id, ia, lacunes}` (SkillGapReport) |
| POST | `/etudiant/candidatures` | `{offre_id, message?}` | `CandidatureEtudiantOut` (201). 409 if there is no CV or the student already applied |
| GET | `/etudiant/candidatures` | | my applications with status, score and interviews |
| POST | `/etudiant/candidatures/{id}/retirer` | | withdraw (the company is notified) |
| GET | `/etudiant/entretiens` | | my interviews |
| POST | `/etudiant/entretiens/{id}/confirmer`, `/annuler` | | `EntretienOut` (the company is notified) |

`CVOut` is what the CV page needs:

- the ATS score and label;
- `blocs`, the three block totals;
- `points_perdus`, the items that lost points with their fix, biggest loss first;
- `plan`, the steps with `points_gain` and `effort`, and `potential_label` ("up to N") with its `disclaimer`;
- `rapport.ats_view`, what the ATS sees;
- the full `rapport`.

```http
POST /etudiant/cv        (multipart: file=@sami_ben_salah.pdf)
```
```json
{
 "id": 1, "nom_fichier": "sami_ben_salah.pdf", "date_import": "2026-12-04T10:39:31Z", "pdf_url": "/etudiant/cv/1/pdf",
 "competences": ["Python", "Machine learning", "LLM", "RAG", "..."],
 "texte_extrait": "Sami Ben Salah\nÉlève ingénieur en mathématiques appliquées (3e année) · Tunis · ...",
 "ia": {"disponible": true, "message": null},
 "analyse": {
  "score_ats": 80, "label": "strong",
  "blocs": {"parsing": {"earned": 20.5, "max": 25.0}, "content": {"earned": 27.0, "max": 35.0}, "skills": {"earned": 32.27, "max": 40.0}},
  "points_perdus": [
   {"block": "content", "id": "project_completeness", "label": "Complete projects (goal, technologies, result or role)",
    "earned": 0.0, "max": 5.0, "evidence": "1/2 projects state goal, technologies and result/role; ...",
    "fix": "For each project, state the goal, the technologies and the result or your role. ..."}, "..."],
  "rapport": {"score_ats": 80, "label": "strong", "mode": "generic", "items": ["..."], "issues": ["..."],
              "ats_view": {"name": "Sami Ben Salah", "email": "sami.bensalah@example.com", "phone": "+216 20 000 000",
                           "sections_found": ["profile", "education", "experience", "projects", "skills", "languages"],
                           "experience_count": 1, "project_count": 2, "columns": 1, "pages": 1, "...": "..."}, "...": "..."},
  "plan": {"score_ats": 80, "potential_gain": 20.23, "potential_score": 90, "potential_label": "up to 90",
           "disclaimer": "Potential score if every step is done: an order of magnitude, not a prediction.",
           "steps": [{"item_id": "project_completeness", "block": "content", "label": "...", "action": "For each project, mention its goal...",
                      "points_gain": 5.0, "effort": "medium", "example": null}, "..."], "notes": []},
  "date_analyse": "2026-12-04T10:39:32Z"
 }
}
```

When the AI module is down, `"ia": {"disponible": false, "message": "AI analysis unavailable: the AI module is not reachable"}`
and `"analyse": null`. The PDF is still stored.

```http
GET /etudiant/recommandations
```
```json
{"cv_id": 1, "ia": {"disponible": true, "message": null},
 "recommandations": [
  {"offre": {"id": 1, "titre": "Commercial AI agent (RAG)", "...": "..."}, "score": 77.6, "s_sem": 0.6268, "c_comp": 1.0,
   "competences_communes": ["Python", "RAG", "LLM", "FastAPI", "Vector databases"], "competences_manquantes": [],
   "conseil": "Add a bullet under your RAG project noting that you used FAISS as the vector database...", "deja_postule": false},
  {"offre": {"id": 6, "titre": "NLP chatbot for customer support", "...": "..."}, "score": 70.2, "s_sem": 0.6373, "c_comp": 0.8,
   "competences_communes": ["Python", "LLM", "LangChain", "FastAPI"], "competences_manquantes": ["NLP"],
   "conseil": "Learn core NLP techniques (tokenization, stop-word removal, intent classification)...", "deja_postule": false},
  "..."]}
```

```http
GET /etudiant/competences-a-travailler
```
```json
{"cv_id": 1, "ia": {"disponible": true, "message": null},
 "lacunes": {"offers_considered": [1, 6, 7, 2, 3], "notes": [],
  "gaps": [{"skill": "NLP", "priority": 1, "offers_affected": 1, "offer_ids": [6], "score_gain": 8.0,
            "how_to_learn": "Study tokenization, embeddings, sequence models, and common NLP pipelines..."}, "..."]}}
```

```http
POST /etudiant/candidatures
{"offre_id": 1, "message": "Very interested in RAG agents."}
```
```json
{"id": 1, "statut": "soumise", "date_depot": "2026-12-04T10:39:33Z", "date_maj": "2026-12-04T10:39:33Z",
 "offre": {"id": 1, "titre": "Commercial AI agent (RAG)", "...": "..."}, "score_matching": 77.6, "entretiens": []}
```

```http
POST /etudiant/entretiens/1/confirmer
```
```json
{"id": 1, "candidature_id": 1, "date_heure": "2026-12-10T09:00:00Z", "mode": "visio",
 "lieu": "https://meet.example.com/stagi-demo", "statut": "confirme", "commentaire": "30 minutes with the AI team lead"}
```

### Company (`/entreprise`, role `entreprise`)

Publishing and handling applications require a company validated by the administrator (403 otherwise).

| Method | Path | Body | Returns |
|---|---|---|---|
| GET | `/entreprise/profil` | | company |
| GET | `/entreprise/offres` | | my offers, every status, with `nb_candidatures` |
| POST | `/entreprise/offres` | `{titre, description, duree, ville, date_limite?, competences: [..]}` | `OffreOut`, a draft (201) |
| GET / PATCH | `/entreprise/offres/{id}` | `OffreUpdate` (any field, `competences` replaces the list) | `OffreOut` |
| POST | `/entreprise/offres/{id}/publier`, `/fermer` | | `OffreOut` (the company is notified) |
| GET | `/entreprise/offres/{id}/candidatures` | | applications ranked by match score (`rang`), with breakdown, explanation and ATS score |
| GET | `/entreprise/candidatures/{id}` | | the same, plus `texte_cv` |
| GET | `/entreprise/candidatures/{id}/cv` | | the candidate's PDF |
| POST | `/entreprise/candidatures/{id}/statut` | `{statut: preselectionnee\|acceptee\|refusee, commentaire?}` | the student is notified |
| POST | `/entreprise/candidatures/{id}/recalculer` | | recompute the match or explanation if the AI was unavailable |
| POST | `/entreprise/candidatures/{id}/entretiens` | `{date_heure, mode, lieu?, commentaire?}` | `EntretienOut` (201). The application moves to `entretien` and the student is notified |
| GET | `/entreprise/entretiens` | | interviews of my offers |
| POST | `/entreprise/entretiens/{id}/annuler`, `/terminer` | | `EntretienOut` (the student is notified) |

```http
GET /entreprise/offres/1/candidatures
```
```json
[{"id": 1, "rang": 1, "statut": "soumise", "date_depot": "2026-12-04T10:39:33Z", "message": null,
  "etudiant": {"id": 1, "prenom": "Sami", "nom": "Ben Salah", "email": "sami.bensalah@example.com", "universite": "ENSIT", "niveau_etude": "bac+5"},
  "cv_id": 1, "cv_pdf_url": "/entreprise/candidatures/1/cv", "score_matching": 77.6, "score_ats": 80,
  "detail_matching": {"disponible": true, "lang": "en", "date_calcul": "2026-12-04T10:39:33+00:00",
   "match": {"offer_id": 1, "score": 77.6, "s_sem": 0.6268, "c_comp": 1.0,
             "matching_skills": ["Python", "RAG", "LLM", "FastAPI", "Vector databases"], "missing_skills": []},
   "explication": "The candidate has strong Python experience, built a full RAG pipeline with LangChain, stored embeddings in FAISS, and deployed a FastAPI service... Can you describe how you would integrate a stock-checking tool call into your FastAPI RAG service while ensuring answer grounding?"},
  "ia": {"disponible": true, "message": null}, "entretiens": [], "texte_cv": null},
 {"id": 2, "rang": 2, "etudiant": {"prenom": "Yasmine", "...": "..."}, "score_matching": 33.7, "score_ats": 54, "...": "..."},
 {"id": 3, "rang": 3, "etudiant": {"prenom": "Karim", "...": "..."}, "score_matching": 15.6, "score_ats": 34, "...": "..."}]
```

```http
POST /entreprise/candidatures/1/entretiens
{"date_heure": "2026-12-10T10:00:00+01:00", "mode": "visio", "lieu": "https://meet.example.com/stagi-demo"}
```
```json
{"id": 1, "candidature_id": 1, "date_heure": "2026-12-10T09:00:00Z", "mode": "visio",
 "lieu": "https://meet.example.com/stagi-demo", "statut": "propose", "commentaire": null}
```

### Notifications (`/notifications`, any role)

| Method | Path | Returns |
|---|---|---|
| GET | `/notifications?non_lues=true` | newest first |
| POST | `/notifications/{id}/lue` | the notification |
| POST | `/notifications/tout-lu` | `{marquees: n}` |

```json
[{"id": 9, "type": "entretien_propose", "message": "Atlas AI Labs invites you to an interview for 'Commercial AI agent (RAG)' on 2026-12-10 10:00 (visio, https://meet.example.com/stagi-demo). Please confirm or cancel.",
  "lien": "/etudiant/entretiens", "lue": false, "date_creation": "2026-12-04T10:39:33Z"},
 {"id": 8, "type": "candidature_preselectionnee", "message": "Your application for 'Commercial AI agent (RAG)' at Atlas AI Labs was shortlisted",
  "lien": "/etudiant/candidatures/1", "lue": false, "date_creation": "2026-12-04T10:39:33Z"}]
```

### Administrator (`/admin`, role `admin`)

| Method | Path | Body | Returns |
|---|---|---|---|
| GET | `/admin/entreprises?statut=en_attente` | | companies |
| POST | `/admin/entreprises/{id}/valider` | | company (it is notified) |
| POST | `/admin/entreprises/{id}/rejeter` | `{motif?}` | company (it is notified, with the reason) |
| GET | `/admin/statistiques` | | global statistics |

```json
{"utilisateurs": {"admin": 1, "entreprise": 3, "etudiant": 3}, "entreprises": {"validee": 3}, "offres": {"publiee": 8},
 "candidatures": {"entretien": 1, "soumise": 2}, "entretiens": {"confirme": 1}, "cvs_analyses": 3,
 "score_ats_moyen": 56.0, "score_matching_moyen": 42.3,
 "top_competences_demandees": [{"competence": "Python", "offres": 5}, {"competence": "FastAPI", "offres": 2}, "..."],
 "offres_les_plus_demandees": [{"offre_id": 1, "titre": "Commercial AI agent (RAG)", "candidatures": 3}]}
```

### Health

`GET /health` returns `{"status": "ok", "ia": {"disponible": true, "mode": "replay", "chat_model": "openai/gpt-oss-120b", "cache_entries": 148}}`.
When the AI module is down, `ia` becomes `{"disponible": false, "message": "AI analysis unavailable: ..."}`.

## Tests

`cd backend && pytest` runs 28 offline tests (SQLite and a fake AI module). They cover:

- the seed matches `offers.json` exactly;
- authentication and the role guard;
- the offer lifecycle, the visibility rules and search;
- applying, and the company ranking;
- the AI results being stored and not recomputed;
- every failure path (AI down, cache miss, unreadable PDF) and the recompute routes;
- interviews, notifications and statistics.

`scripts/demo_scenario.py` is the end-to-end check against the real AI module.

## Choices made where the brief was open

- **Seeded offer statuses.** Atlas AI Labs (pending) owns offer #1 as a draft and offer #6 as
  published. Students see neither until the administrator validates Atlas and it publishes #1.
  At that point all 8 offers are visible, which is the offer set the replay cache was recorded
  with (skill-gap tips included).
- **Demo applicants.** Yasmine and Karim also apply in the demo script, so the company ranking
  has three candidates. Their match and explanation are in the cache too.
- **Recommendations** live in `analyse_cv` rather than in a 12th table: one row per CV, keyed by
  a hash of the published offers.
- **Language.** The AI language is English, because the French replay cache has no plan wording
  and no learning tips. API identifiers and statuses are in French. User-facing messages and
  notifications are in English.
- **Times.** Times are stored in UTC. Notification texts show the time as the company entered it.
