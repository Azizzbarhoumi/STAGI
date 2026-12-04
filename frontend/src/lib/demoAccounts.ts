/**
 * Demo accounts for the quick login panel and the role switcher, read from the "Demo accounts"
 * table of the root README at build time: the credentials live only there.
 */
import readme from '../../../README.md?raw';

export interface DemoAccount {
  role: 'admin' | 'entreprise' | 'etudiant';
  name: string;
  email: string;
  password: string;
}

const ROLES: Record<string, DemoAccount['role']> = {Administrator: 'admin', Company: 'entreprise', Student: 'etudiant'};

function titleCase(s: string): string {
  return s.replace(/\b\w/g, c => c.toUpperCase());
}

export function parseDemoAccounts(markdown: string): DemoAccount[] {
  const section = markdown.split(/^## Demo accounts\s*$/m)[1]?.split(/^## /m)[0] ?? '';
  const accounts: DemoAccount[] = [];
  for (const line of section.split(/\r?\n/)) {
    const m = line.match(/^\|\s*(Administrator|Company|Student)\s*\|\s*`([^`]+)`\s*\|\s*`([^`]+)`\s*\|\s*(.*?)\s*\|\s*$/);
    if (!m) continue;
    const [, roleLabel, email, password, state] = m;
    let name = 'Administrator';
    if (roleLabel === 'Company') name = state.split(',')[0].trim();
    if (roleLabel === 'Student') {
      const cv = state.match(/cvs\/([a-z_]+)\.pdf/);
      name = cv ? titleCase(cv[1].replace(/_/g, ' ')) : email.split('@')[0];
    }
    accounts.push({role: ROLES[roleLabel], name, email, password});
  }
  return accounts;
}

export const DEMO_ACCOUNTS: DemoAccount[] = parseDemoAccounts(readme);
