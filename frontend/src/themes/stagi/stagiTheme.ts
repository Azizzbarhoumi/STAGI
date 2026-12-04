/**
 * STAGI theme: Astryx neutral with one accent color (a calm blue), a 16px base font and 14px supporting text.
 * Build after every edit: npx astryx theme build src/themes/stagi/stagiTheme.ts
 */
import {defineTheme} from '@astryxdesign/core/theme';
import {neutralTheme} from '@astryxdesign/theme-neutral';

export const stagiTheme = defineTheme({
  name: 'stagi',
  extends: neutralTheme,
  tokens: {
    '--color-accent': ['#1f5fbf', '#7fb0ff'],
    '--color-accent-muted': ['#dbe6f7', '#22324d'],
    '--color-text-accent': ['#1a4f9e', '#9cc2ff'],
    '--color-icon-accent': ['#1f5fbf', '#7fb0ff'],
    '--color-on-accent': ['#ffffff', '#0d1a2e'],
    '--font-size-base': '1rem',
    // supporting text (evidence, dates) at 14px instead of 12px: readable on a projector
    '--font-size-sm': '0.875rem',
  },
});
