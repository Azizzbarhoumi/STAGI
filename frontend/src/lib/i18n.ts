/**
 * The i18n layer: one dictionary per language (i18n/fr.ts, i18n/en.ts, same keys), French by default.
 * `t` always reads the active dictionary; changing the language re-renders the app (LanguageProvider).
 * The choice is kept in localStorage and set on <html lang>.
 */
import {fr, type Dict} from './i18n/fr';
import {en} from './i18n/en';

export type Lang = 'fr' | 'en';
export const LANGS: Lang[] = ['fr', 'en'];
export const DICTIONARIES: Record<Lang, Dict> = {fr, en};
const STORAGE_KEY = 'pfe-connect.lang';

function initialLang(): Lang {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved === 'fr' || saved === 'en') return saved;
  } catch {
    /* storage blocked: French */
  }
  return 'fr';
}

let current: Lang = initialLang();
if (typeof document !== 'undefined') document.documentElement.lang = current;
const listeners = new Set<(lang: Lang) => void>();

export function getLang(): Lang {
  return current;
}

export function setLang(lang: Lang): void {
  if (lang === current) return;
  current = lang;
  try {
    localStorage.setItem(STORAGE_KEY, lang);
  } catch {
    /* the choice lasts until reload */
  }
  document.documentElement.lang = lang;
  listeners.forEach(l => l(lang));
}

export function subscribeLang(listener: (lang: Lang) => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

/** The active dictionary: `t.section.key`. */
export const t: Dict = new Proxy({} as Dict, {
  get: (_target, key) => DICTIONARIES[current][key as keyof Dict],
});
