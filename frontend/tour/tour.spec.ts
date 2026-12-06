/**
 * Guided tour of the whole platform, filmed at a reading pace: visitor, student, organisme, administrator, then the
 * student again for the answers. A caption at the bottom names each step; a dot shows the mouse.
 * Each step is "soft": if one fails, it is logged and the tour goes on, so one changed label never ruins the video.
 */
import fs from 'node:fs';
import path from 'node:path';
import {execSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {expect, test, type Locator, type Page} from '@playwright/test';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const CV = process.env.TOUR_CV ?? path.join(ROOT, 'ai_module', 'data', 'cvs', 'sami_ben_salah.pdf');
const STUDENT = {
  prenom: process.env.TOUR_FIRST ?? 'Ahmed Aziz',
  nom: process.env.TOUR_LAST ?? 'Barhoumi',
  email: process.env.TOUR_EMAIL ?? 'aziz.barhoumi@example.com',
  password: 'Etudiant123!',
};
const ORG_ACCOUNT: Record<string, string> = {'Carthage Data': 'Mehdi Gharbi', 'Medina Tech': 'Amira Ben Ali', 'Atlas AI Labs': 'Leila Haddad'};
const failures: string[] = [];

const pause = (page: Page, ms = 1400) => page.waitForTimeout(ms);

async function caption(page: Page, title: string, detail = '') {
  await page.evaluate(
    ([t, d]) => {
      let el = document.getElementById('tour-caption');
      if (!el) {
        el = document.createElement('div');
        el.id = 'tour-caption';
        el.setAttribute('style',
          'position:fixed;left:24px;bottom:24px;z-index:2147483647;max-width:640px;padding:12px 18px;border-radius:12px;' +
          'background:rgba(17,24,39,.92);color:#fff;font:15px/1.4 system-ui,sans-serif;box-shadow:0 8px 24px rgba(0,0,0,.25);pointer-events:none');
        document.body.appendChild(el);
      }
      el.innerHTML = `<div style="font-weight:600;font-size:16px">${t}</div>` + (d ? `<div style="opacity:.85;margin-top:2px">${d}</div>` : '');
    },
    [title, detail],
  );
  await pause(page, 1800);
}

/** A soft step: logged and skipped on failure. */
async function step(page: Page, name: string, fn: () => Promise<void>) {
  try {
    await fn();
  } catch (e) {
    failures.push(`${name}: ${(e as Error).message.split('\n')[0]}`);
    console.log(`STEP FAILED ${name}: ${(e as Error).message.split('\n')[0]}`);
    await page.keyboard.press('Escape').catch(() => {});
  }
}

/** Scroll the page down slowly to show it, then back up. */
async function browse(page: Page, ticks = 6) {
  await page.mouse.move(820, 520);
  for (let i = 0; i < ticks; i++) {
    await page.mouse.wheel(0, 260);
    await page.waitForTimeout(450);
  }
  await pause(page, 900);
  for (let i = 0; i < ticks; i++) await page.mouse.wheel(0, -400);
  await pause(page, 600);
}

async function type(locator: Locator, text: string) {
  await locator.click();
  await locator.fill('');
  await locator.pressSequentially(text, {delay: 35});
}

async function go(page: Page, url: string) {
  await page.goto(url);
  await page.waitForLoadState('networkidle').catch(() => {});
  await pause(page, 900);
}

async function nav(page: Page, label: string) {
  await page.getByRole('navigation').getByRole('link', {name: label, exact: true}).first().click();
  await page.waitForLoadState('networkidle').catch(() => {});
  await pause(page, 1000);
}

async function signInDemo(page: Page, tab: string, name: string) {
  await go(page, '/connexion');
  await page.getByRole('tab', {name: tab}).click();
  await pause(page, 900);
  await page.getByRole('listitem').filter({hasText: name}).first().click();
  await expect(page).not.toHaveURL(/\/connexion/);
  await pause(page, 1200);
}

async function signInForm(page: Page) {
  await go(page, '/connexion');
  await page.getByRole('tab', {name: 'Étudiant'}).click();
  await type(page.getByLabel('Email'), STUDENT.email);
  await type(page.getByLabel(/^Mot de passe/).first(), STUDENT.password);
  await pause(page, 600);
  await page.getByRole('button', {name: 'Se connecter', exact: true}).click();
  await expect(page).not.toHaveURL(/\/connexion/);
  await pause(page, 1200);
}

async function signOut(page: Page) {
  await page.getByRole('button', {name: 'Se déconnecter'}).click();
  await expect(page).toHaveURL(/\/connexion/);
  await pause(page, 900);
}

test('guided tour of STAGI', async ({page}) => {
  test.setTimeout(20 * 60_000);
  if (process.env.E2E_SKIP_RESET !== '1') execSync('docker compose exec -T backend python -m app.seed --reset', {cwd: ROOT, stdio: 'ignore'});

  // a dot that follows the mouse, with a ring on each click (the video has no cursor otherwise)
  await page.addInitScript(() => {
    window.addEventListener('DOMContentLoaded', () => {
      const dot = document.createElement('div');
      dot.setAttribute('style', 'position:fixed;z-index:2147483647;width:18px;height:18px;margin:-9px 0 0 -9px;border-radius:50%;' +
        'background:rgba(239,68,68,.75);border:2px solid #fff;box-shadow:0 0 0 1px rgba(0,0,0,.3);pointer-events:none;transition:transform .12s;left:-40px;top:-40px');
      document.body.appendChild(dot);
      document.addEventListener('mousemove', e => { dot.style.left = `${e.clientX}px`; dot.style.top = `${e.clientY}px`; }, true);
      document.addEventListener('mousedown', () => { dot.style.transform = 'scale(1.8)'; }, true);
      document.addEventListener('mouseup', () => { dot.style.transform = 'scale(1)'; }, true);
    });
  });
  await page.evaluate(() => localStorage.setItem('stagi.lang', 'fr')).catch(() => {});

  // ---------------------------------------------------------------- visitor
  await go(page, '/offres');
  await page.evaluate(() => { localStorage.setItem('stagi.lang', 'fr'); localStorage.removeItem('stagi.token'); });
  await go(page, '/offres');
  await caption(page, 'STAGI : stages et PFE', 'Espace visiteur : les offres publiées par les organismes vérifiés (CU05)');
  await step(page, 'visitor offers', async () => {
    await browse(page, 4);
    await page.locator('a[href^="/offres/"]').first().click();
    await pause(page, 1500);
    await caption(page, 'Détail public d’une offre', 'Il faut un compte étudiant pour postuler');
    await browse(page, 3);
    await go(page, '/organismes');
    await caption(page, 'Organismes vérifiés', 'Chaque organisme et ses offres publiées');
    await page.locator('a[href^="/organismes/"]').first().click();
    await pause(page, 2000);
  });

  // ---------------------------------------------------------------- student: sign up
  await go(page, '/connexion');
  await caption(page, 'Connexion par rôle', 'Trois onglets : Étudiant, Organisme, Administrateur (CU02)');
  await step(page, 'login tabs', async () => {
    for (const tab of ['Organisme', 'Administrateur', 'Étudiant']) {
      await page.getByRole('tab', {name: tab}).click();
      await pause(page, 1300);
    }
  });
  await caption(page, '1. Parcours étudiant', `${STUDENT.prenom} ${STUDENT.nom} crée son compte (CU01)`);
  await step(page, 'signup', async () => {
    await page.getByText('Créer un compte étudiant').click();
    await pause(page, 1000);
    await type(page.getByLabel('Prénom'), STUDENT.prenom);
    await type(page.getByLabel(/^Nom( ∙|$)/), STUDENT.nom);
    await type(page.getByLabel('Email'), STUDENT.email);
    await type(page.getByLabel('Mot de passe'), STUDENT.password);
    await type(page.getByLabel('Établissement'), 'ENSIT');
    await type(page.getByLabel('Filière'), 'Génie informatique');
    await type(page.getByLabel('Niveau'), 'Bac+5');
    await type(page.getByLabel('Ville'), 'Tunis');
    await page.getByText(/J’accepte que mes données/).click();
    await pause(page, 900);
    await page.getByRole('button', {name: 'Créer mon compte'}).click();
    await expect(page.getByText('Compte créé').first()).toBeVisible();
    await caption(page, 'Vérification de l’email', 'En démonstration, le lien envoyé par email est aussi affiché');
    await page.getByText('Ouvrir le lien').click();
    await expect(page.getByText('Votre email est vérifié').first()).toBeVisible();
    await pause(page, 1800);
    await page.getByText('Aller à la connexion').click();
  });
  await caption(page, 'Connexion étudiant', 'Email et mot de passe du compte créé');
  await signInForm(page);

  // ---------------------------------------------------------------- student: CV
  await step(page, 'cv import', async () => {
    await nav(page, 'Mes CV');
    await caption(page, 'Mes CV (CU07)', 'Import du CV en PDF : il devient la version active');
    await page.getByRole('button', {name: 'Importer un nouveau CV'}).first().click();
    await pause(page, 900);
    await page.locator('input[type=file]').setInputFiles(CV);
    await pause(page, 900);
    await page.getByRole('dialog').getByRole('button', {name: 'Importer un nouveau CV'}).click();
    await caption(page, 'Analyse du CV par le module IA', 'Lecture du PDF, compétences détectées, score ATS');
    await expect(page.getByText('Score ATS').first()).toBeVisible({timeout: 180_000});
    await pause(page, 2500);
  });
  await step(page, 'cv report', async () => {
    await caption(page, 'Score ATS et ce que voit l’ATS', 'Le score, les points perdus et la lecture simulée du PDF');
    await browse(page, 5);
    const all = page.getByRole('button', {name: /Afficher les \d+ critères/}).first();
    if (await all.isVisible().catch(() => false)) {
      await all.click();
      await caption(page, 'Points perdus', 'Chaque critère : points obtenus, preuve trouvée et correction');
    }
    await browse(page, 10);
    await caption(page, 'Plan d’amélioration', 'Les étapes rapides d’abord, avec un exemple réécrit');
    await browse(page, 14);
  });

  // ---------------------------------------------------------------- student: profile and search
  await step(page, 'profile', async () => {
    await nav(page, 'Mon profil');
    await caption(page, 'Mon profil (CU06)', 'Les informations visibles par les organismes vérifiés');
    await browse(page, 3);
  });
  await step(page, 'search prefs', async () => {
    await nav(page, 'Ma recherche');
    await caption(page, 'Ma recherche et mes disponibilités (CU08)', 'Mode de stage, durée, dates, domaine et ville');
    await browse(page, 3);
  });

  // ---------------------------------------------------------------- student: recommendations
  let applied = {titre: '', organisme: ''};
  await step(page, 'recommendations', async () => {
    await nav(page, 'Offres recommandées');
    await caption(page, 'Offres recommandées (CU11)', 'Classées par compatibilité avec le CV : sens du CV et compétences présentes');
    for (let i = 0; i < 24 && !(await page.getByRole('button', {name: 'Pourquoi ?'}).count()); i++) {
      await pause(page, 5000);
      await page.reload();
      await page.waitForLoadState('networkidle').catch(() => {});
    }
    await pause(page, 2000);
    await page.getByRole('button', {name: 'Pourquoi ?'}).first().click();
    await caption(page, '« Pourquoi ? » (CU12)', 'L’explication du score et un conseil personnalisé');
    await pause(page, 2500);
    await caption(page, 'Compétences à travailler', 'Les compétences qui ouvriraient le plus d’offres');
    await browse(page, 8);
  });

  // ---------------------------------------------------------------- student: search, favorite, report
  await step(page, 'search offers', async () => {
    await nav(page, 'Rechercher des offres');
    await caption(page, 'Rechercher et filtrer les offres (CU38)', 'Mot-clé, ville, domaine, compétence, durée');
    await type(page.getByLabel('Mot-clé'), 'data');
    await pause(page, 2200);
    await page.getByRole('button', {name: 'Effacer les filtres'}).click().catch(() => {});
    await pause(page, 1500);
    await browse(page, 3);
  });
  await step(page, 'favorite and report', async () => {
    await page.locator('a[href^="/etudiant/offres/"]').last().click();
    await pause(page, 1500);
    await caption(page, 'Ajouter aux favoris (CU10)');
    await page.getByRole('button', {name: 'Ajouter aux favoris'}).click();
    await pause(page, 1600);
    await caption(page, 'Signaler une offre (CU28)', 'Le signalement part chez l’administrateur');
    await page.getByRole('button', {name: 'Signaler'}).first().click();
    const dialog = page.getByRole('dialog');
    await type(dialog.getByRole('textbox').first(), 'La rémunération indiquée semble différente de celle annoncée sur le site de l’organisme.');
    await pause(page, 800);
    await dialog.getByRole('button', {name: /Envoyer|Signaler/}).last().click();
    await pause(page, 1800);
    await nav(page, 'Favoris');
    await caption(page, 'Offres favorites (CU10)');
    await pause(page, 1800);
  });

  // ---------------------------------------------------------------- student: apply
  await step(page, 'apply', async () => {
    await nav(page, 'Offres recommandées');
    const card = page.getByRole('heading', {level: 2}).first();
    applied.titre = (await card.textContent()) ?? '';
    await page.getByRole('link', {name: 'Voir l’offre'}).first().click();
    await pause(page, 1500);
    const orgLink = page.locator('a[href^="/organismes/"]').first();
    applied.organisme = ((await orgLink.textContent()) ?? '').trim();
    await caption(page, 'Consulter une offre et postuler (CU37, CU13)', `${applied.titre} · ${applied.organisme}`);
    await browse(page, 4);
    await caption(page, 'Contrôle de recevabilité (CU33)', 'Choix du CV, lettre de motivation, puis Postuler');
    await page.getByRole('button', {name: 'Postuler', exact: true}).scrollIntoViewIfNeeded();
    await type(page.getByLabel('Lettre de motivation'),
      'Votre sujet correspond à mon projet de fin d’études : j’ai déjà construit des pipelines de données et des services FastAPI, et je souhaite les mettre au service de votre équipe.');
    await pause(page, 1000);
    await page.getByRole('button', {name: 'Postuler', exact: true}).click();
    await expect(page.getByText('Candidature déposée').first()).toBeVisible({timeout: 120_000});
    await caption(page, 'Candidature déposée', 'L’organisme est notifié (CU35) ; le score de compatibilité est enregistré');
  });

  // ---------------------------------------------------------------- student: follow-up
  await step(page, 'applications', async () => {
    await nav(page, 'Mes candidatures');
    await caption(page, 'Mes candidatures (CU14)', 'Statut, score et date de dépôt');
    await page.locator('a[href^="/etudiant/candidatures/"]').first().click();
    await pause(page, 1500);
    await caption(page, 'Historique de la candidature', 'Chaque changement de statut, avec son auteur et sa date');
    await browse(page, 4);
    await caption(page, 'Messages (CU26)', 'Un échange avec l’organisme sur cette candidature');
    await type(page.getByLabel('Votre message'), 'Bonjour, je reste disponible pour un entretien à partir du 10 décembre.');
    await page.getByRole('button', {name: 'Envoyer', exact: true}).click();
    await pause(page, 1800);
    await caption(page, 'Retirer une candidature (CU15)', 'Possible tant qu’elle est en attente ou présélectionnée');
    await page.getByRole('button', {name: 'Retirer ma candidature'}).scrollIntoViewIfNeeded();
    await pause(page, 1800);
  });
  await step(page, 'other student pages', async () => {
    await nav(page, 'Entretiens');
    await caption(page, 'Entretiens (CU39, CU40)', 'Les créneaux proposés par les organismes : l’étudiant en choisit un');
    await nav(page, 'Propositions de PFE');
    await caption(page, 'Propositions (CU41, CU16)', 'Les invitations à postuler et les sujets de PFE proposés');
    await nav(page, 'Notifications');
    await caption(page, 'Notifications (CU27)');
    await nav(page, 'Mes signalements');
    await caption(page, 'Mes signalements (CU28)', 'Le suivi et la décision de l’administrateur');
    await nav(page, 'Compte et confidentialité');
    await caption(page, 'Compte et confidentialité (CU04)', 'Consentement, préférences email, export des données, suppression du compte');
    await browse(page, 4);
  });
  await step(page, 'language', async () => {
    await caption(page, 'Interface en français et en anglais', 'Le sélecteur FR | EN change toute l’interface');
    await page.getByRole('radio', {name: 'EN'}).first().click();
    await pause(page, 1500);
    await nav(page, 'Recommended offers').catch(() => {});
    await pause(page, 2500);
    await page.getByRole('radio', {name: 'FR'}).first().click();
    await pause(page, 1500);
  });
  await signOut(page);

  // ---------------------------------------------------------------- organisme
  const rep = ORG_ACCOUNT[applied.organisme] ?? 'Mehdi Gharbi';
  await caption(page, '2. Parcours organisme', `${rep}, représentant de ${applied.organisme || 'l’organisme'}`);
  await signInDemo(page, 'Organisme', rep);
  await step(page, 'org offers', async () => {
    await caption(page, 'Mes offres (CU42, CU44, CU47)', 'Publier, suspendre ou clôturer ; le nombre de candidatures par offre');
    await browse(page, 3);
    await page.getByRole('button', {name: 'Rédiger une offre'}).click();
    const d = page.getByRole('dialog');
    await caption(page, 'Ajouter une offre (CU43)', 'Elle reste en brouillon jusqu’à sa publication');
    await type(d.getByLabel('Titre'), 'Assistant de veille technologique (LLM)');
    await type(d.getByLabel('Description'), 'Concevoir un assistant qui résume la veille technologique de l’équipe à partir de flux RSS et de rapports PDF.');
    await type(d.getByLabel('Durée (mois)'), '6');
    await type(d.getByLabel('Rémunération mensuelle (DT)'), '800');
    const deadline = d.getByRole('combobox', {name: /Date limite/});
    await deadline.fill('31/03/2027');
    await deadline.press('Tab');
    await pause(page, 1200);
    await d.getByRole('button', {name: 'Enregistrer'}).click();
    await pause(page, 2000);
  });
  await step(page, 'org applications', async () => {
    const row = page.getByRole('row').filter({hasText: applied.titre});
    await row.getByRole('link', {name: /candidature/}).click();
    await caption(page, 'Candidatures reçues (CU23, CU48)', 'Triées par score, filtrables par nom, compétence, statut et score');
    await pause(page, 2000);
    await page.getByRole('link', {name: 'Examiner'}).first().click();
    await caption(page, 'Examiner une candidature', 'Profil, CV, lettre, score et « Pourquoi ce score ? »');
    await browse(page, 6);
    await page.getByRole('button', {name: 'Présélectionner'}).click();
    await caption(page, 'Présélectionner (CU49)', 'L’étudiant est notifié ; les transitions suivent la machine à états');
  });
  await step(page, 'org interview', async () => {
    await caption(page, 'Demander un entretien (CU24)', 'Deux à cinq créneaux à l’heure de Tunis, lieu ou lien de visioconférence');
    for (const [n, when] of [[1, '15/12/2026'], [2, '16/12/2026']] as const) {
      const day = page.getByRole('combobox', {name: new RegExp(`^Créneau ${n}`)});
      await day.scrollIntoViewIfNeeded();
      await day.fill(when);
      await day.press('Tab');
      const hour = page.getByRole('combobox', {name: new RegExp(`^Heure de Créneau ${n}`)});
      await hour.fill('10:00');
      await hour.press('Enter');
    }
    await type(page.getByLabel('Lien de visioconférence'), 'https://meet.example.com/stagi-entretien');
    await pause(page, 800);
    await page.getByRole('button', {name: 'Planifier un entretien'}).click();
    await pause(page, 2200);
  });
  await step(page, 'org message', async () => {
    await caption(page, 'Répondre par message (CU26)');
    await type(page.getByLabel('Votre message'), 'Merci : choisissez le créneau qui vous convient, le 15 ou le 16 décembre à 10 h.');
    await page.getByRole('button', {name: 'Envoyer', exact: true}).first().click();
    await pause(page, 1800);
  });
  await step(page, 'org accept and propose', async () => {
    // CU52 only after a finished interview: the seed's interview of yesterday (Karim) is marked as finished
    await nav(page, 'Entretiens');
    await page.getByRole('button', {name: 'Marquer comme terminé'}).first().click();
    await caption(page, 'Entretien terminé (CU24)', 'Après la date choisie, l’organisme le marque comme terminé');
    await pause(page, 1500);
    await page.getByRole('tab', {name: 'Candidats entretenus'}).click();
    await caption(page, 'Candidats entretenus (CU25)', 'Les candidats dont l’entretien est terminé');
    await pause(page, 1800);
    await page.getByRole('link', {name: 'Examiner'}).first().click();
    await page.getByRole('button', {name: 'Accepter', exact: true}).first().scrollIntoViewIfNeeded();
    await page.getByRole('button', {name: 'Accepter', exact: true}).first().click();
    await caption(page, 'Accepter le candidat (CU52)', 'L’étudiant est notifié de la décision');
    await pause(page, 1500);
    const subject = page.getByLabel('Sujet proposé');
    await subject.scrollIntoViewIfNeeded();
    await caption(page, 'Envoyer une proposition de PFE (CU52)', 'L’étudiant a 7 jours pour répondre');
    await type(subject, 'Assistant RAG pour le support client : ingestion des documents, recherche hybride et évaluation des réponses.');
    const card = page.locator('div').filter({has: subject}).filter({has: page.getByRole('button', {name: 'Envoyer', exact: true})}).last();
    await card.getByRole('button', {name: 'Envoyer', exact: true}).click();
    await pause(page, 2000);
  });
  await step(page, 'org other pages', async () => {
    await nav(page, 'Mes offres');
    const reco = page.locator('a[href$="/recommandes"]').first();
    await reco.click();
    await caption(page, 'Candidats recommandés (CU22)', 'Les étudiants au profil visible les plus compatibles');
    await page.getByRole('button', {name: 'Pourquoi ?'}).first().click().catch(() => {});
    await caption(page, '« Pourquoi ? » côté organisme (CU36)');
    await pause(page, 1500);
    await nav(page, 'Profils étudiants');
    await caption(page, 'Rechercher des profils (CU21)', 'Les étudiants qui ont rendu leur profil visible');
    await nav(page, 'Entretiens');
    await caption(page, 'Entretiens de l’organisme (CU24, CU25)', 'Annuler, marquer comme terminé, candidats entretenus');
    await nav(page, 'Mon organisme');
    await caption(page, 'Mon organisme (CU17)');
    await browse(page, 3);
    await nav(page, 'Membres');
    await caption(page, 'Membres de l’organisme (CU17)', 'Ajouter un représentant : il reçoit un lien d’activation');
    await nav(page, 'Indicateurs');
    await caption(page, 'Indicateurs de l’organisme (CU32)');
    await browse(page, 4);
  });
  await signOut(page);

  // ---------------------------------------------------------------- administrator
  await caption(page, '3. Parcours administrateur');
  await signInDemo(page, 'Administrateur', 'Administrateur');
  await step(page, 'admin verify', async () => {
    await caption(page, 'Vérifier les organismes (CU29)', 'Le justificatif est contrôlé avant la vérification');
    await pause(page, 1200);
    await page.getByRole('row').filter({hasText: 'Atlas AI Labs'}).getByRole('button', {name: 'Vérifier'}).click();
    await caption(page, 'Atlas AI Labs est vérifié', 'Son représentant est notifié et peut publier');
  });
  await step(page, 'admin reports', async () => {
    await nav(page, 'Signalements');
    await caption(page, 'Modérer les signalements (CU30)', 'Le signalement de l’étudiant est examiné');
    await page.getByRole('button', {name: 'Traiter'}).first().click();
    const d = page.getByRole('dialog');
    await type(d.getByRole('textbox').first(), 'Vérifié avec l’organisme : la rémunération affichée est correcte.');
    await pause(page, 900);
    await d.getByRole('button').filter({hasNotText: /Annuler|Fermer/}).last().click();
    await pause(page, 1800);
  });
  await step(page, 'admin users', async () => {
    await nav(page, 'Comptes');
    await caption(page, 'Modérer les comptes (CU30)', 'Suspendre un compte le déconnecte aussitôt');
    await browse(page, 3);
  });
  await step(page, 'admin refs', async () => {
    await nav(page, 'Référentiels');
    await caption(page, 'Gérer les référentiels (CU31)', 'Compétences, domaines et villes');
    await type(page.getByLabel('Nouvelle entrée').first(), 'Terraform');
    await page.getByRole('button', {name: 'Ajouter'}).first().click();
    await pause(page, 1500);
    await browse(page, 3);
  });
  await step(page, 'admin policy', async () => {
    await nav(page, 'Politique de matching');
    await caption(page, 'Politique de matching (CU31)', 'Les poids du sens et des compétences, sans toucher au code');
    await browse(page, 3);
  });
  await step(page, 'admin indicators', async () => {
    await nav(page, 'Indicateurs de suivi');
    await caption(page, 'Indicateurs de suivi (CU32)', 'Comptes, organismes, offres, candidatures, entretiens');
    await browse(page, 6);
  });
  await signOut(page);

  // ---------------------------------------------------------------- student again: answers
  await caption(page, 'Retour à l’étudiant', 'Il choisit un créneau d’entretien');
  await signInForm(page);
  await step(page, 'student notifications', async () => {
    await page.getByRole('navigation').getByRole('link', {name: /^Notifications/}).first().click(); await pause(page, 1200);
    await caption(page, 'Notifications (CU27)', 'Présélection, créneaux d’entretien, messages');
    await browse(page, 3);
  });
  await step(page, 'student choose a slot', async () => {
    await nav(page, 'Entretiens');
    await page.getByRole('radiogroup', {name: 'Choisissez un créneau'}).getByRole('radio').first().click();
    await caption(page, 'Choisir un créneau (CU40)', 'Ou « Aucun créneau ne me convient » : l’organisme est notifié');
    await page.getByRole('button', {name: 'Choisir ce créneau'}).click();
    await pause(page, 1500);
  });
  await step(page, 'student proposals', async () => {
    await nav(page, 'Propositions');
    await caption(page, 'Propositions (CU41, CU16)', 'Invitations à postuler et sujets de PFE, acceptés ou déclinés');
    await page.getByRole('tab', {name: 'Propositions de PFE'}).click();
    await pause(page, 1500);
  });
  await step(page, 'student history', async () => {
    await nav(page, 'Mes candidatures');
    await page.locator('a[href^="/etudiant/candidatures/"]').first().click();
    await caption(page, 'Historique complet', 'En attente, présélectionnée ; créneau choisi et messages');
    await browse(page, 6);
  });
  await caption(page, 'STAGI', 'Merci !');
  await pause(page, 2500);

  fs.writeFileSync(path.join(ROOT, 'demo_video', 'tour_steps_failed.txt'), failures.join('\n'));
  console.log(`FAILED STEPS: ${failures.length}\n${failures.join('\n')}`);
});
