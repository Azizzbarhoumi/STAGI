# Login redesign and FR/EN switch: report

Branch `feat/pfe-connect`: backend codes, i18n layer, login page, tests and screenshots, docs, then the STAGI brand.

## What changed

- **Brand:** "STAGI" in the UI, page title, emails, API title and demo admin account (`admin@stagi.example.com`). The brief asked for "PFE Connect", but Aziz confirmed afterwards that the product name is STAGI. The vocabulary of the doc is kept (Organisme / Organisation, never Entreprise / Company).
- **Login page (`/connexion`):**
  - three role tabs with icons: Étudiant (the default), Organisme, Administrateur;
  - the title, helper line, icon and sign-up link change with the tab, and the Administrateur tab has no sign-up link;
  - a password show/hide button and a loading state;
  - errors in a `role="alert"` area;
  - a role mismatch message with a button that switches to the right tab;
  - a notice for an organisme waiting for verification or refused;
  - redirection by role.

  On phones the tabs use short labels ("Admin") and stay on one row at 360 px.
- **Demo accounts:** only the accounts of the selected tab are listed, as rows with the name, school or organisme and a role badge. One click signs in, no password is shown, and the panel is still behind `NEXT_PUBLIC_DEMO_QUICK_LOGIN`.
- **Sign-up:** `/inscription?type=representant` opens on the organisme form. The tabs link there.
- **i18n:**
  - `src/lib/i18n/fr.ts` and `src/lib/i18n/en.ts` have the same keys. Parity is checked by the type and by `e2e/i18n-keys.spec.ts`.
  - The "FR | EN" switch is in both top bars. The choice is saved in localStorage and sets `<html lang>`.
  - The Astryx component strings follow the language too.
  - Status labels, roles, internship modes, notification types, match levels, dates (Tunis time) and numbers follow the active language. The stored enum values do not change.
  - Every screen is translated, not only the four in scope: the whole interface was already going through one dictionary.

## Backend change

- `POST /auth/login` refusals now carry `detail = {"code", "message"}` instead of a plain string. The HTTP statuses are the same as before.

  | Code | HTTP |
  |---|---|
  | `IDENTIFIANTS_INVALIDES` | 401 |
  | `COMPTE_EN_ATTENTE` | 403 |
  | `COMPTE_SUSPENDU` | 403 |

- Tests are in `backend/tests/test_login_codes.py` (4 new tests).
- No other route changed. The role comes from the existing `TokenOut.role`, and the organisme status from the existing `GET /auth/me`.

## Test results

| Suite | Result |
|---|---|
| Backend `pytest` (in the backend container) | **163 passed** (159 before + 4) |
| Front end type check and build (`npm run build`) | passes |
| `e2e/i18n-keys.spec.ts` + `e2e/login.spec.ts` (Playwright, against the Compose stack) | **12 passed** |
| `npx astryx doctor` | 0 failures; 3 warnings about this computer's setup (another `astryx` on the PATH, no update check), not about the code |

`npx astryx build "login page with role tabs"` points to the `login-card` template: a centred card with the form, a divider and links under it. That is the frame this page already used, so the page was kept and changed in place. The new code has no raw `div`, hex colour or pixel value.

## Screenshots (`docs/mockups/login/`)

| File | Content |
|---|---|
| `fr-1-etudiant.png`, `en-1-etudiant.png` | Étudiant / Student tab |
| `fr-2-organisme.png`, `en-2-organisme.png` | Organisme / Organisation tab |
| `fr-3-administrateur.png`, `en-3-administrateur.png` | Administrateur / Administrator tab |
| `fr-4-mismatch.png`, `en-4-mismatch.png` | Organisme account entered in the Étudiant tab |
| `fr-5-organisme-en-attente.png`, `en-5-organisme-en-attente.png` | Organisme waiting for verification |
| `fr-6-mobile-360.png` | Étudiant tab at 360 px wide |

The test run saves these screenshots again each time.

## Left out, and limits

- **Other backend messages:** they are still shown as the backend sends them, in French, for example the CU33 admissibility checks and conflicts. Only the login errors are mapped to codes. Mapping every route is a larger backend change.
- **AI module texts:** these include the ATS evidence lines and the advice. They are shown in the language the AI module produced them in, as the brief says (`ai_module` is frozen).
- **Dark theme:** not added. The app only had a light theme ("if the app already supports them").
- **Cookie for the language:** not added. Vite renders in the browser only, so localStorage is enough.
- **Role mismatch:** the token is revoked with `POST /auth/deconnexion`. That route invalidates every token of the account (`version_jeton`), so a mismatch also signs that account out on another device. It is the only revocation the backend offers. A narrower route would be a backend change.
- **Old e2e test:** `e2e/demo.spec.ts` predates the PFE Connect screens and is outdated. It will be replaced by the golden-path test of step E of the conformance work.

## Differences from the brief

- **Demo flag:** the brief names `NEXT_PUBLIC_DEMO_MODE`. The existing flag `NEXT_PUBLIC_DEMO_QUICK_LOGIN` was kept, to avoid renaming it in compose, the Dockerfile and the README.
- **Organisme waiting for verification or refused:** this does not block sign in. The document lets the représentant draft offers before verification, and only publication needs `VERIFIE`. So the page shows a notice and lets them continue, instead of refusing the login.
- **Brand:** the brief and the group document say "PFE Connect"; the product name used is **STAGI**, at Aziz's request after the brief. The Docker Compose project and the database keep their internal `pfe-connect` / `pfe_connect` names (not visible in the app).
- Nothing in the brief conflicts with `AGENTS.md`. No screen, role or status was added: the tabs, sign-up links and notices are parts of CU01 and CU02, and the language switch is a UI setting.
