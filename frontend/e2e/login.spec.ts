/**
 * CU02 login with role tabs, and the FR/EN switch. Runs against the Compose stack (docker compose up -d),
 * demo build (NEXT_PUBLIC_DEMO_QUICK_LOGIN=true). Saves the screenshots of docs/mockups/login/.
 */
import {expect, test, type Page} from '@playwright/test';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const API = process.env.E2E_API_URL ?? 'http://localhost:8000';
const SHOTS = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../docs/mockups/login');
const shot = (page: Page, name: string) => page.screenshot({path: path.join(SHOTS, `${name}.png`), fullPage: true});

async function fresh(page: Page, lang: 'fr' | 'en' = 'fr') {
  await page.goto('/connexion');
  await page.evaluate(l => {
    localStorage.clear();
    localStorage.setItem('pfe-connect.lang', l);
  }, lang);
  await page.reload();
}

for (const lang of ['fr', 'en'] as const) {
  test(`role tabs change the title and the demo list (${lang})`, async ({page}) => {
    await fresh(page, lang);
    const L = lang === 'fr'
      ? {student: 'Étudiant', org: 'Organisme', admin: 'Administrateur', tStudent: 'Connexion étudiant', tOrg: 'Connexion organisme', tAdmin: 'Connexion administrateur', signupOrg: 'Créer un compte organisme', signupStudent: 'Créer un compte étudiant'}
      : {student: 'Student', org: 'Organisation', admin: 'Administrator', tStudent: 'Student sign in', tOrg: 'Organisation sign in', tAdmin: 'Administrator sign in', signupOrg: 'Create an organisation account', signupStudent: 'Create a student account'};
    await expect(page.getByRole('tab', {name: L.student})).toHaveAttribute('aria-selected', 'true');
    await expect(page.getByRole('heading', {name: L.tStudent})).toBeVisible();
    await expect(page.getByText('Sami Ben Salah')).toBeVisible();
    await expect(page.getByText('Leila Haddad')).toHaveCount(0);
    await expect(page.getByRole('link', {name: L.signupStudent})).toBeVisible();
    await shot(page, `${lang}-1-etudiant`);

    await page.getByRole('tab', {name: L.org}).click();
    await expect(page.getByRole('heading', {name: L.tOrg})).toBeVisible();
    await expect(page.getByText('Leila Haddad')).toBeVisible();
    await expect(page.getByText('Sami Ben Salah')).toHaveCount(0);
    await expect(page.getByRole('link', {name: L.signupOrg})).toBeVisible();
    await shot(page, `${lang}-2-organisme`);

    await page.getByRole('tab', {name: L.admin}).click();
    await expect(page.getByRole('heading', {name: L.tAdmin})).toBeVisible();
    // no self sign-up for administrators
    await expect(page.getByRole('link', {name: L.signupOrg})).toHaveCount(0);
    await expect(page.getByRole('link', {name: L.signupStudent})).toHaveCount(0);
    await shot(page, `${lang}-3-administrateur`);
  });

  test(`wrong tab shows the mismatch message and does not sign in (${lang})`, async ({page}) => {
    await fresh(page, lang);
    await page.getByLabel(lang === 'fr' ? 'Email' : 'Email', {exact: true}).fill('rh@atlas-ai.example.com');
    await page.getByLabel(lang === 'fr' ? 'Mot de passe' : 'Password', {exact: true}).fill('Organisme123!');
    await page.getByRole('button', {name: lang === 'fr' ? 'Se connecter' : 'Sign in', exact: true}).last().click();
    const alert = page.getByRole('alert').filter({hasText: lang === 'fr' ? 'Ce compte est un compte organisme' : 'This is an organisation account'});
    await expect(alert).toBeVisible();
    await expect(page).toHaveURL(/\/connexion/);
    expect(await page.evaluate(() => localStorage.getItem('pfe-connect.token'))).toBeNull();
    await shot(page, `${lang}-4-mismatch`);
    await alert.getByRole('button', {name: lang === 'fr' ? 'Passer à l’onglet Organisme' : 'Switch to the Organisation tab'}).click();
    await expect(page.getByRole('tab', {name: lang === 'fr' ? 'Organisme' : 'Organisation'})).toHaveAttribute('aria-selected', 'true');
  });

  test(`organisme waiting for verification gets a friendly message (${lang})`, async ({page, request}) => {
    const email = `rh+${lang}${Date.now()}@attente.example.com`;
    const r = await request.post(`${API}/auth/inscription/representant`, {
      data: {email, password: 'Motdepasse1', prenom: 'Nadia', nom: 'Ferchichi', fonction: 'RH', raison_sociale: 'Sfax Robotique', secteur: 'Robotique', consentement: true},
    });
    expect(r.ok()).toBeTruthy();
    const jeton = String((await r.json()).lien_verification).split('jeton=')[1];
    expect((await request.post(`${API}/auth/verifier-email`, {data: {jeton}})).ok()).toBeTruthy();

    await fresh(page, lang);
    await page.getByRole('tab', {name: lang === 'fr' ? 'Organisme' : 'Organisation'}).click();
    await page.getByLabel('Email', {exact: true}).fill(email);
    await page.getByLabel(lang === 'fr' ? 'Mot de passe' : 'Password', {exact: true}).fill('Motdepasse1');
    await page.getByRole('button', {name: lang === 'fr' ? 'Se connecter' : 'Sign in', exact: true}).last().click();
    await expect(page.getByRole('alert').filter({hasText: lang === 'fr' ? 'Organisme en attente de vérification' : 'Organisation waiting for verification'})).toBeVisible();
    await shot(page, `${lang}-5-organisme-en-attente`);
    await page.getByRole('button', {name: lang === 'fr' ? 'Continuer vers mon espace' : 'Continue to my space'}).click();
    await expect(page).toHaveURL(/\/organisme\/offres/);
  });
}

test('bad password and pending account show translated messages', async ({page, request}) => {
  await fresh(page, 'fr');
  await page.getByLabel('Email', {exact: true}).fill('sami.bensalah@example.com');
  await page.getByLabel('Mot de passe', {exact: true}).fill('faux');
  await page.getByRole('button', {name: 'Se connecter', exact: true}).last().click();
  await expect(page.getByRole('alert').filter({hasText: 'Email ou mot de passe incorrect.'})).toBeVisible();

  const email = `attente${Date.now()}@example.com`;
  await request.post(`${API}/auth/inscription/etudiant`, {data: {email, password: 'Motdepasse1', prenom: 'A', nom: 'B', consentement: true}});
  await page.getByLabel('Email', {exact: true}).fill(email);
  await page.getByLabel('Mot de passe', {exact: true}).fill('Motdepasse1');
  await page.getByRole('button', {name: 'Se connecter', exact: true}).last().click();
  await expect(page.getByRole('alert').filter({hasText: 'pas encore activé'})).toBeVisible();
});

test('demo account of the right tab signs in and lands on the role home', async ({page}) => {
  await fresh(page, 'fr');
  await page.getByText('Sami Ben Salah').click();
  await expect(page).toHaveURL(/\/etudiant\/recommandations/);
});

test('language switch changes the text, sets html lang and persists after reload', async ({page}) => {
  await fresh(page, 'fr');
  await expect(page.locator('html')).toHaveAttribute('lang', 'fr');
  await expect(page.getByRole('heading', {name: 'Connexion étudiant'})).toBeVisible();
  await page.getByRole('radio', {name: 'EN'}).first().click();
  await expect(page.getByRole('heading', {name: 'Student sign in'})).toBeVisible();
  await expect(page.locator('html')).toHaveAttribute('lang', 'en');
  await page.reload();
  await expect(page.getByRole('heading', {name: 'Student sign in'})).toBeVisible();
  await expect(page.getByRole('radio', {name: 'EN'}).first()).toBeChecked();
  await page.getByRole('radio', {name: 'FR'}).first().click();
  await expect(page.getByRole('heading', {name: 'Connexion étudiant'})).toBeVisible();
});

test.describe('phone width', () => {
  test.use({viewport: {width: 360, height: 780}});
  test('the role tabs stay on one row at 360 px', async ({page}) => {
    await fresh(page, 'fr');
    const tabs = page.getByRole('tab');
    await expect(tabs).toHaveCount(3);
    const ys = await Promise.all([0, 1, 2].map(async i => (await tabs.nth(i).boundingBox())!.y));
    expect(Math.max(...ys) - Math.min(...ys)).toBeLessThan(4);
    for (const i of [0, 1, 2]) await expect(tabs.nth(i)).toBeInViewport({ratio: 1}); // no scrolling strip
    await shot(page, 'fr-6-mobile-360');
  });
});
