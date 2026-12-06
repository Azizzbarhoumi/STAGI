# The 60-second demo

The golden path of STAGI, played by `frontend/e2e/golden.spec.ts` in French and in English (about 20 s of clicks
each). Said slowly in front of the jury it fits in 60 s. `video/golden_path.webm` is the earlier recording, made
before the interview slots (steps 7 to 10 below) were added.

## Before

```powershell
$env:MISTRAL_API_KEY=''; $env:GROQ_API_KEY=''; docker compose up --build -d
docker compose exec -T backend python -m app.seed --reset
```

Open http://localhost:3000. The AI module runs in replay mode: no key, no network, the same results every time.
Each step signs in from the tab of its role on `/connexion` and clicks the demo account.

## Steps

| # | Who (tab) | Do | What the jury sees | CU |
|---|---|---|---|---|
| 1 | Administrateur | **Vérifier** on the Atlas AI Labs row | The organisme goes to VERIFIE; its représentant is notified | CU29 |
| 2 | Organisme, Leila Haddad | Mes offres, **Publier** on "Commercial AI agent (RAG)" | The draft becomes PUBLIEE; recommendations are computed in the background | CU44, CU34 |
| 3 | Étudiant, Sami Ben Salah | Mes CV, **Importer un nouveau CV**, `ai_module/data/cvs/sami_ben_salah.pdf` | ATS score, what the ATS sees, points lost, improvement plan | CU07 |
| 4 | Sami | Offres recommandées, **Pourquoi ?** on the first card | The offer first at 78 « Très compatible », the skills present, the explanation, the skills to work on | CU11, CU12 (prototype 1) |
| 5 | Sami | **Voir l'offre**, choose the CV, write the letter, **Postuler** | The admissibility checks pass; the application is EN_ATTENTE and the organisme is notified | CU37, CU13, CU33, CU35 (prototype 2) |
| 6 | Leila | Mes offres, the "1 candidature" link | Applications sorted by score, with the filters; **Examiner**, then **Présélectionner** | CU23, CU48, CU49 (prototype 3) |
| 7 | Leila | Two slots, tomorrow 10:00 and the day after 14:00 (Tunis time), a video link, **Planifier un entretien** | The interview is PLANIFIE with 2 slots; Sami is notified. **Accepter** stays disabled and says why | CU24, CU52 |
| 8 | Sami | Notifications, then Entretiens: pick a slot, **Choisir ce créneau** | The interview is CONFIRME at that slot; Leila is notified | CU27, CU39, CU40 |
| 9 | Leila | Entretiens: **Marquer comme terminé** on Karim Mansour's interview (seeded for yesterday) | The interview is TERMINE | CU24 |
| 10 | Leila | Tab **Candidats entretenus**, **Examiner** on Karim, **Accepter** | Karim is ACCEPTEE and notified; the PFE subject can be sent | CU25, CU52 |
| 11 | Administrateur | Indicateurs de suivi | Organismes, offers, applications and interviews counted | CU32 |

The FR | EN switch in the top bar changes every screen at any step.

## If something goes wrong

- **"Analyse IA indisponible"**: the `ai` container is not healthy yet (`docker compose ps`), or a key is set and the
  module left replay mode. The backend keeps working without the AI results.
- **Atlas already verified or the offer already published**: the data was not reset; run the seed reset above.
- **Run it unattended**: `cd frontend; npx playwright test --project=golden` (resets the data, records the video in
  `frontend/test-results/`).
- `python scripts/demo_scenario.py` plays the same path through the HTTP API (needs `pip install httpx`).
