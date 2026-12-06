# Login flow and languages

How a visitor signs in to STAGI (CU02 S'authentifier), and how the FR/EN switch works.

## The flow

1. The visitor opens `/connexion`. Three tabs sit at the top of the card. **Étudiant** is selected by default; the other two are **Organisme** and **Administrateur**. The tabs use the ARIA tabs pattern (`role="tablist"`, `aria-selected`), work with the keyboard and show a visible focus ring.
2. The selected tab sets:
   - the title ("Connexion étudiant", "Connexion organisme", "Connexion administrateur");
   - the helper line;
   - the icon;
   - the links under the form.

   | Tab | Link under the form |
   |---|---|
   | Étudiant | "Créer un compte étudiant", which opens `/inscription?type=etudiant` |
   | Organisme | "Créer un compte organisme", which opens `/inscription?type=representant`, with one line saying an administrator verifies the organisme before it can publish |
   | Administrateur | none: administrator accounts are not self-registered |

   "Mot de passe oublié ?" is always there.
3. The form has an email field and a password field with a show/hide button, then "Se connecter" with its loading state. Errors appear in an area with `role="alert"`.
4. The backend checks the email and the password (`POST /auth/login`).
   - **Refused.** The front end shows its own translated message for the error code (see below), never the backend text.
   - **Accepted, but the account's role is not the selected tab.** The front end does not sign in. It revokes the token (`POST /auth/deconnexion`) and removes it locally. Then it shows "Ce compte est un compte organisme. Utilisez l'onglet Organisme.", with a button that switches to that tab.
   - **Accepted, role matches.**
     - For a représentant whose organisme is `EN_ATTENTE_VERIFICATION` or `REFUSE`, the card shows a notice and a "Continuer vers mon espace" button. The représentant can still draft offers, as the document allows.
     - Otherwise the visitor goes to the role's home:

   | Role | Home |
   |---|---|
   | Étudiant | `/etudiant/recommandations` (CU11) |
   | Représentant d'organisme | `/organisme/offres`: offers and the applications received per offer (CU42, CU44, CU47, CU23) |
   | Administrateur | `/admin/organismes`: verification queue (CU29) |

5. **Demo builds only** (`NEXT_PUBLIC_DEMO_QUICK_LOGIN=true`): under the form, the demo accounts of the selected role appear. Each shows the name, the school or the organisme, and a role badge, and one click signs in. No password is shown. In other builds the panel is not rendered.

## Roles and statuses (from the class diagram)

| Role (`role` in the API) | Tab FR / EN |
|---|---|
| `etudiant` | Étudiant / Student |
| `representant` | Organisme / Organisation |
| `administrateur` | Administrateur / Administrator |

These statuses are used. The values stay UPPERCASE without accents in the data; only their labels are translated.

| Enumeration | Values |
|---|---|
| `StatutCompte` | `EN_ATTENTE`, `ACTIF`, `SUSPENDU` |
| `StatutOrganisme` | `EN_ATTENTE_VERIFICATION`, `VERIFIE`, `REFUSE` |

## Error codes of `POST /auth/login`

The `detail` of a refusal is `{"code": ..., "message": ...}`. The front end maps `code` to `t.login.errors[code]`.

| HTTP | `code` | When | FR message |
|---|---|---|---|
| 401 | `IDENTIFIANTS_INVALIDES` | unknown email or wrong password | Email ou mot de passe incorrect. |
| 403 | `COMPTE_EN_ATTENTE` | `StatutCompte.EN_ATTENTE`: email not verified yet | Votre compte n'est pas encore activé… |
| 403 | `COMPTE_SUSPENDU` | `StatutCompte.SUSPENDU` | Votre compte est suspendu par l'administrateur… |

The organisme status is not a refusal, because the représentant may sign in. The front end reads it from `GET /auth/me` (`organisme.statut`, `organisme.motif_refus`) and shows the notice of step 4.

## Languages

- The dictionaries are `frontend/src/lib/i18n/fr.ts` (the reference, and the default language) and `frontend/src/lib/i18n/en.ts`. They have the same keys. `en.ts` is typed `Dict = typeof fr`, so the compiler rejects a missing key, and `frontend/e2e/i18n-keys.spec.ts` checks parity at run time.
- `frontend/src/lib/i18n.ts` holds the active language:
  - `t` always reads the active dictionary.
  - `setLang` saves the choice in `localStorage` (`stagi.lang`) and sets `<html lang>`.
  - `LanguageProvider` re-renders the screens and gives the Astryx components the same locale.

  No cookie is needed: the app is a Vite single-page app with no server rendering.
- The "FR | EN" switch (`LanguageSwitch`) is in the top bar of every page, signed in or not.
- **Not translated:** offer titles and descriptions, CV text, organisme names, and the texts written by the AI module.
- **Formatted for the active language:**
  - dates, always in Tunis time;
  - numbers;
  - status labels.

### Adding a string

1. Add the key to `fr.ts` in the right section, for example `login.myKey: 'Mon texte'`, or a function for values that change.
2. Add the same key to `en.ts`. `npx tsc -b` fails until you do.
3. Use it as `t.login.myKey` in the component. Never write user-visible text directly in a component.
4. Run `npx playwright test e2e/i18n-keys.spec.ts`.

A list computed from `t` must be built when the screen renders, inside a component or a function such as `NAV()` in `AppLayout.tsx`. A constant at module level would keep the language the app started in.

## Tests

- Backend: `backend/tests/test_login_codes.py` covers the three codes, and the role and organisme status the front end reads.
- Front end: `frontend/e2e/login.spec.ts` runs against the Compose stack. It covers, in FR and EN:
  - the tabs change the title and the demo list;
  - the admin tab has no sign-up link;
  - the wrong tab shows the mismatch message and does not sign in;
  - the pending organisme notice;
  - the translated error messages;
  - the switch persists after a reload and sets `<html lang>`;
  - the tabs stay on one row at 360 px.

  It also saves the screenshots in `docs/mockups/login/`.
