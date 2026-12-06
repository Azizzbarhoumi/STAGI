/**
 * The use cases added for the final diagrams, in French then in English (AI module in replay, no keys):
 * CU51 Inviter à postuler from the recommended candidates -> CU41 the student sees the invitation, the offer and
 * the score -> CU16 accepts by applying (CU13) -> CU48 the organisme filters the applications (status in the URL,
 * text search, empty state and reset). Saves the docs/mockups screens of each language.
 * Setup through the API: Atlas verified, Sami's CV and his recommendations (CU34).
 */
import fs from 'node:fs';
import path from 'node:path';
import {expect, test, type APIRequestContext} from '@playwright/test';
import {API, CVS, DICT, LANGS, bearer, mockup, resetDatabase, signIn, signOut} from './helpers';

const OFFRE = 6; // NLP chatbot for customer support, Atlas AI Labs, published; Karim applied in the seed
const TITLE = 'NLP chatbot for customer support';

async function setup(request: APIRequestContext) {
  resetDatabase();
  const admin = await bearer(request, 'admin@stagi.example.com', 'Admin123!');
  const orgs = await (await request.get(`${API}/admin/organismes`, {headers: admin})).json();
  const atlas = orgs.find((o: {raison_sociale: string}) => o.raison_sociale === 'Atlas AI Labs');
  expect((await request.post(`${API}/admin/organismes/${atlas.id}/valider`, {headers: admin})).ok()).toBeTruthy();
  const sami = await bearer(request, 'sami.bensalah@example.com', 'Etudiant123!');
  const pdf = 'sami_ben_salah.pdf';
  const up = await request.post(`${API}/etudiant/cvs`, {
    headers: sami,
    multipart: {file: {name: pdf, mimeType: 'application/pdf', buffer: fs.readFileSync(path.join(CVS, pdf))}},
  });
  expect(up.ok(), await up.text()).toBeTruthy();
  expect((await request.get(`${API}/etudiant/recommandations`, {headers: sami})).ok()).toBeTruthy();
}

for (const lang of LANGS) {
  const d = DICT[lang];

  test(`CU51 invite, CU41/CU16 accept by applying, CU48 filters (${lang})`, async ({page, request}) => {
    test.setTimeout(120_000);
    await setup(request);

    // CU51 Leila invites Sami from the recommended candidates of the offer
    await signIn(page, 'representant', 'Leila Haddad', lang);
    await page.goto(`/organisme/offres/${OFFRE}/recommandes`);
    // Sami's card: the innermost block holding both his name and an Invite button
    const card = page
      .locator('div')
      .filter({has: page.getByRole('heading', {name: 'Sami Ben Salah'})})
      .filter({has: page.getByRole('button', {name: d.org.invite})})
      .last();
    await card.getByRole('button', {name: d.org.invite}).click();
    const dialog = page.getByRole('dialog');
    await dialog.getByLabel(d.org.inviteMessage).fill(lang === 'fr' ? 'Votre projet RAG correspond à notre équipe.' : 'Your RAG project fits our team.');
    await mockup(page, `cu51-inviter-${lang}`);
    await dialog.getByRole('button', {name: d.org.invite}).click();
    await expect(page.getByText(d.org.invited).first()).toBeVisible();
    await expect(card.getByRole('button', {name: d.org.invite})).toBeDisabled(); // one active invitation
    await mockup(page, `cu51-invitation-envoyee-${lang}`);
    await signOut(page, lang);

    // CU41 Sami sees the invitation with his score, CU16 accepts it by applying (CU13, CU33)
    await signIn(page, 'etudiant', 'Sami Ben Salah', lang);
    await page.goto('/etudiant/propositions');
    await expect(page.getByRole('heading', {name: TITLE})).toBeVisible();
    await expect(page.getByText(d.invitations.yourMatch).first()).toBeVisible();
    await mockup(page, `cu41-invitation-etudiant-${lang}`);
    await page.getByRole('link', {name: d.invitations.accept}).click();
    await expect(page.getByText(d.invitations.banner('Atlas AI Labs')).first()).toBeVisible();
    await mockup(page, `cu51-offre-invitation-${lang}`);
    await page.getByRole('button', {name: d.apply.submit, exact: true}).click();
    await expect(page.getByText(d.apply.done).first()).toBeVisible();
    await page.goto('/etudiant/propositions');
    await expect(page.getByText(d.status.proposition.ACCEPTEE).first()).toBeVisible();
    await signOut(page, lang);

    // CU48 the filters live in the URL: Karim is shortlisted, Sami is pending
    await signIn(page, 'representant', 'Leila Haddad', lang);
    await page.goto(`/organisme/offres/${OFFRE}/candidatures`);
    await expect(page.getByRole('link', {name: 'Sami Ben Salah'})).toBeVisible();
    await expect(page.getByRole('link', {name: 'Karim Mansour'})).toBeVisible();
    await page.goto(`/organisme/offres/${OFFRE}/candidatures?statut=EN_ATTENTE`);
    await expect(page.getByRole('link', {name: 'Sami Ben Salah'})).toBeVisible();
    await expect(page.getByRole('link', {name: 'Karim Mansour'})).toHaveCount(0);
    await expect(page.getByText(d.org.resultCount(1, 2)).first()).toBeVisible();
    await mockup(page, `cu48-filtre-statut-${lang}`);
    // a text search that matches nothing: the empty state, then reset
    await page.getByLabel(d.org.search).fill('cobol');
    await expect(page.getByText(d.org.noMatchTitle).first()).toBeVisible();
    await expect(page).toHaveURL(/q=cobol/);
    await mockup(page, `cu48-aucun-resultat-${lang}`);
    await page.getByRole('button', {name: d.org.resetFilters}).click();
    await expect(page.getByRole('link', {name: 'Karim Mansour'})).toBeVisible();
    await expect(page).not.toHaveURL(/statut=|q=/);
    // the name or a skill
    await page.getByLabel(d.org.search).fill('karim');
    await expect(page.getByRole('link', {name: 'Sami Ben Salah'})).toHaveCount(0);
    await expect(page.getByRole('link', {name: 'Karim Mansour'})).toBeVisible();
  });
}
