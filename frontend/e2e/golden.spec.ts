/**
 * Golden path in the browser (AI module in replay, no keys), in under 60 s:
 * CU29 verify the organisme -> CU20 publish the offer -> CU07 import a CV -> CU11/CU12 recommendations and
 * "Pourquoi ?" -> CU13/CU33 apply -> CU23 applications sorted by score, shortlist -> CU24 plan an interview ->
 * CU27/CU24 the student is notified and confirms -> CU32 indicators. Saves the prototype screenshots.
 */
import fs from 'node:fs';
import path from 'node:path';
import {expect, test} from '@playwright/test';
import {CVS, ROOT, resetDatabase, shot, shotPhone, signIn, signOut} from './helpers';

const OFFER = 'Commercial AI agent (RAG)';

test.use({video: 'on'});

test('golden path: verify, publish, upload CV, recommendations, apply, decide, interview', async ({page}) => {
  test.setTimeout(120_000);
  resetDatabase();
  const started = Date.now();
  const lap = (step: string) => console.log(`${((Date.now() - started) / 1000).toFixed(1)} s  ${step}`);

  lap('CU29');
  // CU29 the administrator verifies Atlas AI Labs
  await signIn(page, 'administrateur', 'Administrateur');
  await expect(page.getByRole('heading', {name: 'Vérifier les organismes'})).toBeVisible();
  const atlas = page.getByRole('row').filter({hasText: 'Atlas AI Labs'});
  await atlas.getByRole('button', {name: 'Vérifier'}).click();
  await expect(page.getByText('Atlas AI Labs est vérifié').first()).toBeVisible();
  await signOut(page);

  lap('CU20');
  // CU20 Leila publishes the draft offer
  await signIn(page, 'representant', 'Leila Haddad');
  await page.goto('/organisme/offres');
  const draft = page.getByRole('row').filter({hasText: OFFER});
  await draft.getByRole('button', {name: 'Publier'}).click();
  await expect(draft.getByText('Publiée').first()).toBeVisible();
  await signOut(page);

  lap('CU07');
  // CU07 Sami imports his CV
  await signIn(page, 'etudiant', 'Sami Ben Salah');
  await page.goto('/etudiant/cv');
  await page.getByRole('button', {name: 'Importer un nouveau CV'}).first().click();
  await page.locator('input[type=file]').setInputFiles(path.join(CVS, 'sami_ben_salah.pdf'));
  await page.getByRole('dialog').getByRole('button', {name: 'Importer un nouveau CV'}).click();
  await expect(page.getByText('Score ATS').first()).toBeVisible();

  lap('CU11');
  // CU11 + CU12 recommendations: the demo offer first, with its explanation
  await page.goto('/etudiant/recommandations');
  const first = page.getByRole('heading', {level: 2}).first();
  await expect(first).toHaveText(OFFER);
  await expect(page.getByText('Présentes').first()).toBeVisible();
  await page.getByRole('button', {name: 'Pourquoi ?'}).first().click();
  await expect(page.getByRole('button', {name: 'Masquer'}).first()).toBeVisible();
  await shot(page, 'prototype-1-recommandations-1366');
  await shotPhone(page, 'prototype-1-recommandations-390');

  lap('CU13');
  // CU13 + CU33 apply with the CV and a cover letter
  await page.getByRole('link', {name: 'Voir l’offre'}).first().click();
  await expect(page.getByRole('heading', {name: OFFER})).toBeVisible();
  await page.getByLabel('Lettre de motivation').fill('Votre offre correspond à mon projet de fin d’études.');
  await shot(page, 'prototype-2-postuler-1366');
  await shotPhone(page, 'prototype-2-postuler-390', page.getByRole('button', {name: 'Postuler', exact: true}));
  await page.getByRole('button', {name: 'Postuler', exact: true}).click();
  await expect(page.getByText('Candidature déposée').first()).toBeVisible();
  await signOut(page);

  lap('CU23');
  // CU23 Leila sees the applications sorted by score and shortlists Sami
  await signIn(page, 'representant', 'Leila Haddad');
  await page.goto('/organisme/offres');
  await page.getByRole('row').filter({hasText: OFFER}).getByRole('link', {name: /candidature/}).click();
  await expect(page.getByRole('link', {name: 'Sami Ben Salah'})).toBeVisible();
  await shot(page, 'prototype-3-candidatures-recues-1366');
  await shotPhone(page, 'prototype-3-candidatures-recues-390');
  await page.getByRole('row').filter({hasText: 'Sami Ben Salah'}).getByRole('link', {name: 'Examiner'}).click();
  await page.getByRole('button', {name: 'Présélectionner'}).click();
  await expect(page.getByText('Présélectionnée').first()).toBeVisible();

  lap('CU24');
  // CU24 plan an interview
  const day = page.getByRole('combobox', {name: /^Date et heure/});
  await day.fill('10/12/2026');
  await day.press('Tab');
  const hour = page.getByRole('combobox', {name: /^Heure de Date et heure/});
  await hour.fill('10:00');
  await hour.press('Enter');
  await page.getByLabel('Lien de visioconférence').fill('https://meet.example.com/stagi-demo');
  await page.getByRole('button', {name: 'Planifier un entretien'}).click();
  await expect(page.getByText('Entretien planifié').first()).toBeVisible();
  await signOut(page);

  lap('CU27');
  // CU27 + CU24 Sami is notified and confirms
  await signIn(page, 'etudiant', 'Sami Ben Salah');
  await page.goto('/notifications');
  await expect(page.getByText('vous propose un entretien').first()).toBeVisible();
  await page.goto('/etudiant/entretiens');
  await page.getByRole('button', {name: 'Confirmer'}).first().click();
  await expect(page.getByText('Confirmé').first()).toBeVisible();
  await signOut(page);

  lap('CU32');
  // CU32 indicators
  await signIn(page, 'administrateur', 'Administrateur');
  await page.goto('/admin/indicateurs');
  await expect(page.getByRole('heading', {name: 'Indicateurs de suivi'})).toBeVisible();

  const seconds = (Date.now() - started) / 1000;
  console.log(`golden path: ${seconds.toFixed(1)} s`);
  fs.writeFileSync(path.join(ROOT, 'deliverables', 'tests', 'golden_time.txt'), seconds.toFixed(1));
  expect(seconds).toBeLessThan(60);
});
