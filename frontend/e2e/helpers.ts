/** Shared steps of the e2e tests: reset, sign in with a demo account of a role (French or English UI), screenshots. */
import {execSync} from 'node:child_process';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {expect, type APIRequestContext, type Locator, type Page} from '@playwright/test';
import {fr} from '../src/lib/i18n/fr';
import {en} from '../src/lib/i18n/en';

export type Lang = 'fr' | 'en';
/** The interface texts of a language: the tests find the screens by the words the user reads. */
export const DICT = {fr, en: en as typeof fr};
export const LANGS: Lang[] = ['fr', 'en'];

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
export const SHOTS = path.join(ROOT, 'deliverables', 'screenshots');
export const CVS = path.join(ROOT, 'ai_module', 'data', 'cvs');
export const MOCKUPS = path.join(ROOT, 'docs', 'mockups');
export const API = process.env.E2E_API_URL ?? 'http://localhost:8000';

/** Fresh demo data (docker compose exec backend python -m app.seed --reset), unless E2E_SKIP_RESET=1. */
export function resetDatabase() {
  if (process.env.E2E_SKIP_RESET === '1') return;
  execSync('docker compose exec -T backend python -m app.seed --reset', {cwd: ROOT, stdio: 'ignore'});
}

type Role = 'etudiant' | 'representant' | 'administrateur';

/** Sign in with the demo account `name` from the tab of its role, the interface in `lang` (French by default). */
export async function signIn(page: Page, role: Role, name: string, lang: Lang = 'fr') {
  await page.goto('/connexion');
  await page.evaluate(l => {
    localStorage.removeItem('stagi.token');
    localStorage.setItem('stagi.lang', l);
  }, lang);
  await page.reload();
  await page.getByRole('tab', {name: DICT[lang].login.tabs[role]}).click();
  // the administrator's demo account is named by its role, in the interface language
  const label = role === 'administrateur' ? DICT[lang].status.roles.administrateur : name;
  await page.getByRole('listitem').filter({hasText: label}).first().click();
  await expect(page).not.toHaveURL(/\/connexion/);
}

export async function signOut(page: Page, lang: Lang = 'fr') {
  await page.getByRole('button', {name: DICT[lang].nav.signOut}).click();
  await expect(page).toHaveURL(/\/connexion/);
}

export async function shot(page: Page, name: string) {
  await page.screenshot({path: path.join(SHOTS, `${name}.png`), fullPage: true});
}

/** The same page at 390 px wide (phone), scrolled to `focus` if given, then back to 1366 px. */
export async function shotPhone(page: Page, name: string, focus?: Locator) {
  const size = page.viewportSize()!;
  await page.setViewportSize({width: 390, height: 844});
  await page.waitForTimeout(300);
  if (focus) {
    await focus.scrollIntoViewIfNeeded();
    await page.waitForTimeout(200);
  }
  await page.screenshot({path: path.join(SHOTS, `${name}.png`), fullPage: true});
  await page.setViewportSize(size);
}

/** A screenshot of the documentation (docs/mockups), at 1366 px, scrolled to `focus` if given. */
export async function mockup(page: Page, name: string, focus?: Locator) {
  if (focus) await focus.evaluate(el => el.scrollIntoView({block: 'center'}));
  await page.waitForTimeout(250);
  await page.screenshot({path: path.join(MOCKUPS, `${name}.png`), fullPage: true});
}

/** The Authorization header of a demo account, through the API (setup steps that are not the subject of a test). */
export async function bearer(request: APIRequestContext, email: string, password: string) {
  const r = await request.post(`${API}/auth/login`, {data: {email, password}});
  expect(r.ok(), await r.text()).toBeTruthy();
  return {Authorization: `Bearer ${(await r.json()).access_token}`};
}

/** A slot `days` from now at `hour`:00 Tunis time, as typed in the date and time fields of `lang`. */
export function slotInput(days: number, lang: Lang) {
  const d = new Date(Date.now() + days * 86_400_000 + 3_600_000); // Tunis is UTC+1
  const dd = String(d.getUTCDate()).padStart(2, '0');
  const mm = String(d.getUTCMonth() + 1).padStart(2, '0');
  return lang === 'fr' ? `${dd}/${mm}/${d.getUTCFullYear()}` : `${mm}/${dd}/${d.getUTCFullYear()}`;
}

/** Fill the date and the time of the slot field `label` (Astryx DateTimeInput: two comboboxes). */
export async function fillSlot(page: Page, label: string, date: string, time: string, lang: Lang) {
  const esc = label.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const day = page.getByRole('combobox', {name: lang === 'fr' ? new RegExp(`^${esc}`) : new RegExp(`^${esc}(?! time)`)});
  await day.fill(date);
  await day.press('Tab');
  const hour = page.getByRole('combobox', {name: lang === 'fr' ? new RegExp(`^Heure de ${esc}`) : new RegExp(`^${esc} time`)});
  await hour.fill(time);
  await hour.press('Enter');
}
