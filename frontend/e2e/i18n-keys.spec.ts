/** Key parity: fr.ts and en.ts must have exactly the same keys (and the same kind of value) at every level. */
import {expect, test} from '@playwright/test';
import {fr} from '../src/lib/i18n/fr';
import {en} from '../src/lib/i18n/en';

function keys(obj: unknown, prefix = ''): string[] {
  if (obj === null || typeof obj !== 'object') return [`${prefix}:${typeof obj}`];
  return Object.entries(obj as Record<string, unknown>).flatMap(([k, v]) => keys(v, prefix ? `${prefix}.${k}` : k));
}

test('fr and en have the same translation keys', () => {
  const a = keys(fr).sort();
  const b = keys(en).sort();
  expect(a.filter(k => !b.includes(k)), 'keys only in fr.ts').toEqual([]);
  expect(b.filter(k => !a.includes(k)), 'keys only in en.ts').toEqual([]);
});

test('no English text says Company', () => {
  expect(JSON.stringify(en, (_k, v) => (typeof v === 'function' ? String(v) : v))).not.toMatch(/compan/i);
  expect(JSON.stringify(fr, (_k, v) => (typeof v === 'function' ? String(v) : v))).not.toMatch(/entreprise/i);
});
