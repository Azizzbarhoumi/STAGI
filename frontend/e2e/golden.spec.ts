/**
 * Golden path in the browser (AI module in replay, no keys), in French then in English, each under 60 s:
 * CU29 verify the organisme -> CU44 publish the offer -> CU07 import a CV -> CU11/CU12 recommendations and
 * "Pourquoi ?" -> CU37/CU13/CU33 apply -> CU23 applications sorted by score, CU49 shortlist -> CU24 propose two
 * slots, Accepter stays disabled (CU52 guard) -> CU27/CU39/CU40 the student is notified and chooses a slot ->
 * CU24 the seeded past interview of Karim is marked as finished -> CU25 Candidats entretenus -> CU52 accept ->
 * CU32 indicators. Saves the prototype screenshots (French run) and the docs/mockups screens (both runs).
 */
import fs from 'node:fs';
import path from 'node:path';
import {expect, test} from '@playwright/test';
import {CVS, DICT, LANGS, ROOT, fillSlot, mockup, resetDatabase, shot, shotPhone, signIn, signOut, slotInput} from './helpers';

const OFFER = 'Commercial AI agent (RAG)';
const NOTIFIED = {fr: 'vous propose un entretien', en: 'invites you to an interview'};
const BLOCKED = {fr: /après un entretien terminé/, en: /after a finished interview/};

test.use({video: 'on'});

for (const lang of LANGS) {
  const d = DICT[lang];
  const isFr = lang === 'fr';

  test(`golden path (${lang}): publish, apply, shortlist, slots, choose, finish, accept`, async ({page}) => {
    test.setTimeout(120_000);
    resetDatabase();
    const started = Date.now();
    const lap = (step: string) => console.log(`${lang} ${((Date.now() - started) / 1000).toFixed(1)} s  ${step}`);

    lap('CU29');
    // CU29 the administrator verifies Atlas AI Labs
    await signIn(page, 'administrateur', 'Administrateur', lang);
    await expect(page.getByRole('heading', {name: d.admin.orgsTitle})).toBeVisible();
    const atlas = page.getByRole('row').filter({hasText: 'Atlas AI Labs'});
    await atlas.getByRole('button', {name: d.admin.verify}).click();
    await expect(page.getByText(d.admin.verified('Atlas AI Labs')).first()).toBeVisible();
    await signOut(page, lang);

    lap('CU44');
    // CU44 Leila publishes the draft offer
    await signIn(page, 'representant', 'Leila Haddad', lang);
    await page.goto('/organisme/offres');
    const draft = page.getByRole('row').filter({hasText: OFFER});
    await draft.getByRole('button', {name: d.org.publish}).click();
    await expect(draft.getByText(d.status.offre.PUBLIEE).first()).toBeVisible();
    await signOut(page, lang);

    lap('CU07');
    // CU07 Sami imports his CV
    await signIn(page, 'etudiant', 'Sami Ben Salah', lang);
    await page.goto('/etudiant/cv');
    await page.getByRole('button', {name: d.cv.import}).first().click();
    await page.locator('input[type=file]').setInputFiles(path.join(CVS, 'sami_ben_salah.pdf'));
    await page.getByRole('dialog').getByRole('button', {name: d.cv.import}).click();
    await expect(page.getByText(d.cv.atsScore).first()).toBeVisible();

    lap('CU11');
    // CU11 + CU12 recommendations: the demo offer first, with its explanation
    await page.goto('/etudiant/recommandations');
    await expect(page.getByRole('heading', {level: 2}).first()).toHaveText(OFFER);
    await expect(page.getByText(d.score.matched).first()).toBeVisible();
    await page.getByRole('button', {name: d.reco.why}).first().click();
    await expect(page.getByRole('button', {name: d.reco.hideWhy}).first()).toBeVisible();
    if (isFr) {
      await shot(page, 'prototype-1-recommandations-1366');
      await shotPhone(page, 'prototype-1-recommandations-390');
    }

    lap('CU13');
    // CU37 the offer, CU13 + CU33 apply with the CV and a cover letter
    await page.getByRole('link', {name: d.offers.view}).first().click();
    await expect(page.getByRole('heading', {name: OFFER})).toBeVisible();
    await page.getByLabel(d.apply.letter).fill(isFr ? 'Votre offre correspond à mon projet de fin d’études.' : 'Your offer matches my final-year project.');
    if (isFr) {
      await shot(page, 'prototype-2-postuler-1366');
      await shotPhone(page, 'prototype-2-postuler-390', page.getByRole('button', {name: d.apply.submit, exact: true}));
    }
    await page.getByRole('button', {name: d.apply.submit, exact: true}).click();
    await expect(page.getByText(d.apply.done).first()).toBeVisible();
    await signOut(page, lang);

    lap('CU23');
    // CU23 Leila sees the applications sorted by score, CU49 shortlists Sami
    await signIn(page, 'representant', 'Leila Haddad', lang);
    await page.goto('/organisme/offres');
    await page.getByRole('row').filter({hasText: OFFER}).locator('a[href$="/candidatures"]').click();
    await expect(page.getByRole('link', {name: 'Sami Ben Salah'})).toBeVisible();
    if (isFr) {
      await shot(page, 'prototype-3-candidatures-recues-1366');
      await shotPhone(page, 'prototype-3-candidatures-recues-390');
    }
    await page.getByRole('row').filter({hasText: 'Sami Ben Salah'}).getByRole('link', {name: d.org.openApplication}).click();
    await page.getByRole('button', {name: d.org.shortlist}).click();
    await expect(page.getByText(d.status.candidature.PRESELECTIONNEE).first()).toBeVisible();

    lap('CU24');
    // CU24 propose two slots, tomorrow and the day after at 10:00
    await fillSlot(page, d.interviews.slot(1), slotInput(1, lang), '10:00', lang);
    await fillSlot(page, d.interviews.slot(2), slotInput(2, lang), '14:00', lang);
    await page.getByLabel(d.interviews.link).fill('https://meet.example.com/stagi-demo');
    await mockup(page, `cu24-creneaux-proposes-${lang}`, page.getByText(d.interviews.slotsHint));
    await page.getByRole('button', {name: d.interviews.plan}).click();
    await expect(page.getByText(d.interviews.planned).first()).toBeVisible();
    // CU52 guard: no finished interview yet, Accepter is disabled and says why
    await expect(page.getByRole('button', {name: d.org.accept, exact: true})).toBeDisabled();
    await expect(page.getByText(BLOCKED[lang]).filter({visible: true}).first()).toBeVisible();
    await mockup(page, `cu52-accepter-desactive-${lang}`, page.getByRole('button', {name: d.org.accept, exact: true}));
    await signOut(page, lang);

    lap('CU40');
    // CU27 + CU39 + CU40 Sami is notified and chooses the first slot
    await signIn(page, 'etudiant', 'Sami Ben Salah', lang);
    await page.goto('/notifications');
    await expect(page.getByText(NOTIFIED[lang]).first()).toBeVisible();
    await page.goto('/etudiant/entretiens');
    const first = page.getByRole('radiogroup', {name: d.interviews.pickSlot}).getByRole('radio').first();
    await first.click();
    await expect(first).toBeChecked();
    await mockup(page, `cu40-choix-creneau-${lang}`);
    await page.getByRole('button', {name: d.interviews.chooseSlot}).click();
    await expect(page.getByText(d.interviews.slotChosen).first()).toBeVisible();
    await expect(page.getByText(d.status.entretien.CONFIRME).first()).toBeVisible();
    await signOut(page, lang);

    lap('CU25');
    // CU24 Karim's interview took place yesterday: Leila marks it as finished, CU25 then CU52 accepts him
    await signIn(page, 'representant', 'Leila Haddad', lang);
    await page.goto('/organisme/entretiens');
    await page.getByRole('button', {name: d.interviews.finish}).click();
    await expect(page.getByText(d.interviews.finished).first()).toBeVisible();
    await page.getByRole('tab', {name: d.interviews.tabInterviewed}).click();
    const karim = page.getByRole('row').filter({hasText: 'Karim Mansour'});
    await expect(karim).toBeVisible();
    await mockup(page, `cu25-candidats-entretenus-${lang}`);
    await karim.getByRole('link', {name: d.org.openApplication}).click();
    const accept = page.getByRole('button', {name: d.org.accept, exact: true});
    await expect(accept).toBeEnabled();
    await mockup(page, `cu52-accepter-active-${lang}`, accept);
    await accept.click();
    await expect(page.getByText(d.org.decided(d.status.candidature.ACCEPTEE)).first()).toBeVisible();
    await signOut(page, lang);

    lap('CU32');
    // CU32 indicators
    await signIn(page, 'administrateur', 'Administrateur', lang);
    await page.goto('/admin/indicateurs');
    await expect(page.getByRole('heading', {name: d.indicators.globalTitle})).toBeVisible();

    const seconds = (Date.now() - started) / 1000;
    console.log(`golden path (${lang}): ${seconds.toFixed(1)} s`);
    fs.writeFileSync(path.join(ROOT, 'deliverables', 'tests', `golden_time${isFr ? '' : '_en'}.txt`), seconds.toFixed(1));
    expect(seconds).toBeLessThan(60);
  });
}
