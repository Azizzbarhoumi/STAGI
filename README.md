# STAGI

STAGI is an internship and PFE (projet de fin d'études) platform for students, organismes (companies,
labs, administrations) and an administrator. It follows the group's UML document
`docs/PFE_Connect_base_de_travail_UML.md` and the final UML diagrams of `docs/diagrams/final/`: the use cases
CU01–CU52 of the final use case diagram (list in `backend/app/cas_utilisation.py`, mapping from the first numbering
in `docs/use_case_renumbering.md`, diagram fixes still needed in `docs/diagram_changes_needed.md`), the class
diagram, the enumerations and the state diagram. The interface is in French by default, with an English switch.

```
STAGI/
  docker-compose.yml   db (PostgreSQL 16) + ai (AI module, replay) + backend + frontend
  docker/              ai.Dockerfile: image of ai_module built without touching that folder
  backend/             FastAPI + SQLAlchemy + Alembic
    app/models.py      the classes of the class diagram (23 tables)
    app/etats.py       the enumerations and every state machine (section 5.3)
    tests/             pytest, offline (SQLite + fake AI module)
  frontend/            React 19 + Vite + Astryx, French and English dictionaries
    e2e/               Playwright: golden path, one smoke test per use case, login, dictionaries
  ai_module/           the AI module (frozen: its replay cache depends on it)
  scripts/             demo_scenario.py (golden path over HTTP), build_deliverables.py
  docs/                the UML document, login_flow.md, mockups
  deliverables/        report, coverage, API, tests, screenshots, video (see deliverables/00_REPORT.html)
```

## Start

Docker Desktop must be running. In PowerShell, with both AI keys unset (replay mode never needs them):

```powershell
$env:MISTRAL_API_KEY=''; $env:GROQ_API_KEY=''; docker compose up --build -d
```

At start-up the backend applies the migrations and seeds the demo data (only if the database is empty).

- Web app: http://localhost:3000. The sign-in page has three tabs (Étudiant, Organisme, Administrateur) and the
  demo accounts of the selected tab one click away.
- API and Swagger: http://localhost:8000/docs (**Authorize** with a demo account). Each route names its use case.
- AI module: http://localhost:8001/docs
- PostgreSQL: `localhost:5432`, user `pfe`, password `pfe`, database `pfe_connect`.

Reset the demo data before a demo:

```powershell
docker compose exec -T backend python -m app.seed --reset
```

Stop with `docker compose down` (`-v` also deletes the database and the uploaded PDFs).

The 60-second demo is described in [deliverables/README_demo.md](deliverables/README_demo.md).

## Demo accounts

Created by the seed. All emails are fictional.

| Role | Email | Password | State |
|---|---|---|---|
| Administrateur | `admin@stagi.example.com` | `Admin123!` | |
| Organisme | `rh@atlas-ai.example.com` | `Organisme123!` | Leila Haddad, Atlas AI Labs, **EN_ATTENTE_VERIFICATION**. Offer #1 is a draft |
| Organisme | `rh@carthage-data.example.com` | `Organisme123!` | Mehdi Gharbi, Carthage Data, VERIFIE |
| Organisme | `rh@medina-tech.example.com` | `Organisme123!` | Amira Ben Ali, Medina Tech, VERIFIE |
| Étudiant | `sami.bensalah@example.com` | `Etudiant123!` | ENSIT; CV `ai_module/data/cvs/sami_ben_salah.pdf` |
| Étudiant | `yasmine.trabelsi@example.com` | `Etudiant123!` | ENIS; CV `ai_module/data/cvs/yasmine_trabelsi.pdf` |
| Étudiant | `karim.mansour@example.com` | `Etudiant123!` | ISET Radès; CV `ai_module/data/cvs/karim_mansour.pdf` |

The 8 offers come from `ai_module/data/offers.json` unchanged (ids, texts, skills in the same order), because
the AI module in replay mode only answers inputs it has recorded.

## What is where

| Need | File |
|---|---|
| Every use case: endpoints, screens, tests, status | [deliverables/use_case_coverage.csv](deliverables/use_case_coverage.csv) |
| Before and after against the UML document | [deliverables/gap_analysis.md](deliverables/gap_analysis.md) |
| Class diagram to tables and methods | [deliverables/class_mapping.md](deliverables/class_mapping.md) |
| Routes by use case | [deliverables/api/endpoints_by_use_case.md](deliverables/api/endpoints_by_use_case.md), [openapi.json](deliverables/api/openapi.json) |
| State machines and their tests | [deliverables/tests/state_transitions.md](deliverables/tests/state_transitions.md) |
| Sign-in flow and languages | [docs/login_flow.md](docs/login_flow.md) |

## Front end

`frontend/` is React 19 + TypeScript with Vite and the [Astryx](https://www.npmjs.com/package/@astryxdesign/core)
design system (0.7.18), icons from Heroicons, and no other component library.

- **Languages.** Every string is in `src/lib/i18n/fr.ts` (reference) and `src/lib/i18n/en.ts`, with the same keys
  (checked by the compiler and by `e2e/i18n-keys.spec.ts`). The FR | EN switch is in the top bar. Status values
  stay UPPERCASE in the data; only their labels are translated. The vocabulary is Organisme / Organisation, never
  Entreprise / Company.
- **Dates** are shown and typed in Tunis time (`Africa/Tunis`) and stored in UTC.
- **Responsive.** Checked at 390 px and 1366 px (screenshots in `deliverables/screenshots/`).
- **Spaces.** Visiteur (public offers and organismes, sign-up, sign-in, password reset), Étudiant, Représentant
  d'organisme, Administrateur. The three prototype screens of the document are `/etudiant/recommandations`
  (CU11, CU12), `/etudiant/offres/:id` (CU37, CU13) and `/organisme/offres/:id/candidatures` (CU23, CU48).

Development server, with the backend on port 8000:

```powershell
cd frontend
npm ci
$env:NEXT_PUBLIC_DEMO_QUICK_LOGIN='true'; npm run dev      # http://localhost:5173
```

## Tests

Backend, inside the container (163 tests: state machines, access rules, every use case, AI module down):

```powershell
docker compose exec -T backend python -m pytest -q
```

Browser tests against the running stack (Microsoft Edge by default, `E2E_CHANNEL=chromium` otherwise):

```powershell
cd frontend
npx playwright test
```

- `golden`: the golden path on fresh data, with a video, in under 60 s.
- `smoke`: one test per use case, after the golden path, on the data it leaves.
- `ui`: the sign-in page and the dictionaries.

The run writes `deliverables/tests/junit.xml` and the HTML report `deliverables/tests/playwright-report/`, and resets
the demo data first (`E2E_SKIP_RESET=1` keeps it). Then `python scripts/build_deliverables.py` regenerates the
coverage CSV, the endpoint list and the state transition table from the results.

## Environment variables

Backend settings come from the environment or `backend/.env`.

| Variable | Default | Meaning |
|---|---|---|
| `DATABASE_URL` | Compose: `postgresql+psycopg://pfe:pfe@db:5432/pfe_connect` | SQLAlchemy URL |
| `JWT_SECRET` | `change-me-in-production-use-32-bytes-or-more` | token signing key (set a real one outside the demo) |
| `AI_BASE_URL` | `http://localhost:8001` (`http://ai:8001` in Compose) | AI module |
| `AI_LANG` | `fr` | language of the AI texts |
| `APP_URL` | `http://localhost:3000` | links in the emails |
| `DEMO_LIENS_EMAIL` | `true` in Compose | demo only: the API returns the email verification and reset links, since emails go to the console |
| `UPLOAD_DIR`, `SEED_DATA_DIR` | `/uploads`, `/seed` in Compose | PDFs, and the AI module's data for the seed |

Compose also reads `AI_MODE` (`replay` by default: cache only, no network, no key), `GROQ_API_KEY` and
`MISTRAL_API_KEY` (only for `live`), `NEXT_PUBLIC_DEMO_QUICK_LOGIN` (demo accounts on the sign-in page; turn it off
outside demos) and `FEATURE_AI_EXTRAS` (ATS checklist, skills to work on, improvement plan). The AI container never
reads `ai_module/.env`.

## AI module

The backend calls the AI module over HTTP (`app/ai_client.py`) and stores every result (`app/ai_service.py`), so
pages never call it again on a page load. If it is down, too slow or misses its replay cache, the backend keeps
working: the CV is stored without analysis, the application without a score, and the screens say the analysis
is unavailable. The matching policy of the administrator (CU31) is applied by the backend to the two components the
AI module returns, without a new AI call. See [ai_module/README.md](ai_module/README.md).
