/**
 * Golden path of the demo, on the demo-v1 seed, with the AI module in replay and no AI keys.
 * Run from frontend/ against the running stack:  npm run e2e
 * Screenshots go to ../demo_backup/ (one per step), as a backup if the live demo fails.
 */
import {execSync} from 'node:child_process';
import path from 'node:path';
import {expect, test, type Page} from '@playwright/test';

const ROOT = path.resolve(process.cwd(), '..');
const CVS = path.join(ROOT, 'ai_module', 'data', 'cvs');
const SHOTS = path.join(ROOT, 'demo_backup');

const OFFER = 'Commercial AI agent (RAG)';
const OFFER_ID = 1;
const ADMIN = 'Administrator';
const ATLAS = 'Atlas AI Labs · Company';
const SAMI = 'Sami Ben Salah · Student';
const YASMINE = 'Yasmine Trabelsi · Student';
const KARIM = 'Karim Mansour · Student';

async function shot(page: Page, name: string) {
  await page.waitForLoadState('networkidle');
  await page.screenshot({path: path.join(SHOTS, `${name}.png`), fullPage: true});
}

/** Quick login (demo build): sign out, then one click on the demo account. */
async function signIn(page: Page, account: string) {
  await page.goto('/login');
  await page.evaluate(() => localStorage.removeItem('stagi.token'));
  await page.goto('/login');
  await page.getByRole('button', {name: account, exact: true}).click();
  await expect(page).not.toHaveURL(/\/login/);
}

async function toast(page: Page, text: string | RegExp) {
  await expect(page.getByText(text).first()).toBeVisible();
}

async function uploadCv(page: Page, file: string) {
  await page.goto('/student/cv');
  await page.getByRole('button', {name: /^Upload (a|your) CV$/}).first().click();
  const dialog = page.getByRole('dialog');
  await dialog.locator('input[type=file]').setInputFiles(path.join(CVS, file));
  await dialog.getByRole('button', {name: 'Upload a CV'}).click();
  await expect(dialog).toBeHidden({timeout: 120_000});
  await expect(page.getByText('ATS score').first()).toBeVisible();
  await noAiFailure(page);
}

/** Every AI result must be there: the "AI analysis unavailable" banner fails the run. */
async function noAiFailure(page: Page) {
  await page.waitForLoadState('networkidle');
  await expect(page.getByText('AI analysis unavailable')).toHaveCount(0);
}

async function apply(page: Page, message: string) {
  await page.goto(`/student/offers/${OFFER_ID}`);
  await page.getByLabel('Message to the company').fill(message);
  await page.getByRole('button', {name: 'Apply', exact: true}).click();
  await toast(page, 'Application sent');
}

/** Index of each text in the page, in order; fails if one is missing. */
async function order(page: Page, texts: string[]) {
  const body = await page.locator('body').innerText();
  const at = texts.map(x => body.indexOf(x));
  expect(at.every(i => i >= 0), `all of ${texts.join(', ')} on the page`).toBe(true);
  return at;
}

test.beforeAll(() => {
  if (process.env.E2E_SKIP_RESET) return;
  execSync('docker compose exec -T backend python -m app.seed --reset', {cwd: ROOT, stdio: 'inherit'});
});

test('golden path on demo-v1 (AI in replay, no keys)', async ({page}) => {
  await test.step('1. Administrator validates Atlas AI Labs', async () => {
    await signIn(page, ADMIN);
    await page.goto('/admin/companies');
    const row = page.getByRole('row', {name: /Atlas AI Labs/});
    await row.getByRole('button', {name: 'Validate'}).click();
    await toast(page, 'Atlas AI Labs validated');
    await shot(page, '01_admin_validates_atlas');
  });

  await test.step(`2. Atlas publishes "${OFFER}"`, async () => {
    await signIn(page, ATLAS);
    await page.goto('/company/offers');
    const row = page.getByRole('row', {name: new RegExp(OFFER.replace(/[()]/g, '\\$&'))});
    await row.getByRole('button', {name: 'Publish', exact: true}).click();
    await toast(page, 'Offer published');
    await shot(page, '02_atlas_publishes_offer');
  });

  await test.step('3. Sami uploads his CV', async () => {
    await signIn(page, SAMI);
    await uploadCv(page, 'sami_ben_salah.pdf');
    await expect(page.getByLabel(/ATS score: 80 \/ 100/)).toBeVisible();
    await shot(page, '03_sami_cv_analysis');
  });

  await test.step('4. His recommendations show that offer first', async () => {
    await page.goto('/student/recommendations');
    await expect(page.getByText('#1', {exact: true})).toBeVisible();
    await noAiFailure(page);
    await expect(page.getByLabel(/Match score: 78 \/ 100/).first()).toBeVisible();
    const [first, title, second] = await order(page, ['#1', OFFER, '#2']);
    expect(first).toBeLessThan(title);
    expect(title).toBeLessThan(second);
    await shot(page, '04_sami_recommendations');
  });

  await test.step('5. Sami, Yasmine and Karim apply', async () => {
    await page.getByText('View offer').first().click();
    await expect(page).toHaveURL(new RegExp(`/student/offers/${OFFER_ID}$`));
    await shot(page, '05a_offer_detail');
    await apply(page, 'I built a RAG assistant during my studies and would like to take it to production.');
    await signIn(page, YASMINE);
    await uploadCv(page, 'yasmine_trabelsi.pdf');
    await apply(page, 'Interested in applied AI.');
    await signIn(page, KARIM);
    await uploadCv(page, 'karim_mansour.pdf');
    await apply(page, 'Motivated to learn.');
    await shot(page, '05b_karim_applied');
  });

  await test.step('6. Atlas ranks the applicants, shortlists Sami and schedules an interview', async () => {
    await signIn(page, ATLAS);
    await page.goto(`/company/offers/${OFFER_ID}/applications`);
    await expect(page.getByRole('link', {name: 'Sami Ben Salah'})).toBeVisible();
    await noAiFailure(page);
    const [sami, yasmine, karim] = await order(page, ['Sami Ben Salah', 'Yasmine Trabelsi', 'Karim Mansour']);
    expect(sami).toBeLessThan(yasmine);
    expect(yasmine).toBeLessThan(karim);
    await shot(page, '06a_ranked_applications');

    await page.getByRole('link', {name: 'Sami Ben Salah'}).click();
    await expect(page.getByLabel(/Match score: 78 \/ 100/).first()).toBeVisible();
    await noAiFailure(page);
    await page.getByRole('button', {name: 'Shortlist'}).click();
    await toast(page, /Application marked Shortlisted/);

    const date = page.getByRole('combobox', {name: 'Date and time (Tunis) Required', exact: true});
    await date.click({clickCount: 3});
    await date.pressSequentially('December 10, 2026');
    await date.press('Escape');
    const time = page.getByRole('combobox', {name: 'Date and time (Tunis) time'});
    await time.click({clickCount: 3});
    await time.pressSequentially('10:00');
    await time.press('Enter');
    await page.getByLabel('Place or link').fill('https://meet.example.com/atlas-sami');
    await page.getByRole('button', {name: 'Schedule', exact: true}).click();
    await toast(page, /Interview scheduled/);
    await expect(page.getByText('Dec 10, 2026, 10:00').first()).toBeVisible();
    await shot(page, '06b_candidate_shortlisted_interview');
  });

  await test.step('7. Sami confirms the interview', async () => {
    await signIn(page, SAMI);
    await page.goto('/student/applications');
    await expect(page.getByText('Dec 10, 2026, 10:00').first()).toBeVisible();
    await page.getByRole('button', {name: 'Confirm', exact: true}).click();
    await toast(page, 'Interview confirmed');
    await expect(page.getByText('Confirmed', {exact: true}).first()).toBeVisible();
    await shot(page, '07_sami_confirms_interview');
  });

  await test.step('8. Administrator opens the statistics', async () => {
    await signIn(page, ADMIN);
    await page.goto('/admin/statistics');
    await expect(page.getByText('CVs analysed')).toBeVisible();
    await expect(page.getByText(OFFER).first()).toBeVisible();
    await shot(page, '08_admin_statistics');
  });
});
