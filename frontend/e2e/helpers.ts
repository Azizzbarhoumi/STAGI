/** Shared steps of the e2e tests: reset, sign in with a demo account of a role, screenshots. */
import {execSync} from 'node:child_process';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {expect, type Locator, type Page} from '@playwright/test';

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
export const SHOTS = path.join(ROOT, 'deliverables', 'screenshots');
export const CVS = path.join(ROOT, 'ai_module', 'data', 'cvs');

/** Fresh demo data (docker compose exec backend python -m app.seed --reset), unless E2E_SKIP_RESET=1. */
export function resetDatabase() {
  if (process.env.E2E_SKIP_RESET === '1') return;
  execSync('docker compose exec -T backend python -m app.seed --reset', {cwd: ROOT, stdio: 'ignore'});
}

const TAB = {etudiant: 'Étudiant', representant: 'Organisme', administrateur: 'Administrateur'} as const;

/** Sign in with the demo account `name` from the tab of its role (French UI). */
export async function signIn(page: Page, role: keyof typeof TAB, name: string) {
  await page.goto('/connexion');
  await page.evaluate(() => {
    localStorage.removeItem('stagi.token');
    localStorage.setItem('stagi.lang', 'fr');
  });
  await page.reload();
  await page.getByRole('tab', {name: TAB[role]}).click();
  await page.getByRole('listitem').filter({hasText: name}).first().click();
  await expect(page).not.toHaveURL(/\/connexion/);
}

export async function signOut(page: Page) {
  await page.getByRole('button', {name: 'Se déconnecter'}).click();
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
