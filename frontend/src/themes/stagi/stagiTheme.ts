/**
 * STAGI theme: Astryx neutral with the mockups' look (docs/mockups/).
 * - one accent color (indigo #4338CA): primary buttons, active menu item, bars;
 * - green, amber and red only for meaning, always next to a text label;
 * - white cards with a thin border, 16 px corners and 24 px padding on the light gray page;
 * - pill badges, thin rounded bars, large score numbers;
 * - 16 px base font, 14 px supporting text.
 * Build after every edit: npx astryx theme build src/themes/stagi/stagiTheme.ts
 */
import {defineTheme} from '@astryxdesign/core/theme';
import {neutralTheme} from '@astryxdesign/theme-neutral';

export const stagiTheme = defineTheme({
  name: 'stagi',
  extends: neutralTheme,
  tokens: {
    '--color-accent': ['#4338CA', '#818CF8'],
    '--color-accent-muted': ['#EEF2FF', '#272A4F'],
    '--color-text-accent': ['#3730A3', '#C7D2FE'],
    '--color-icon-accent': ['#4338CA', '#A5B4FC'],
    '--color-on-accent': ['#FFFFFF', '#11132B'],
    // meaning colors of the mockups: good, medium, critical
    '--color-text-success': ['#15803D', '#4ADE80'],
    '--color-text-warning': ['#92400E', '#FBBF24'],
    '--color-text-error': ['#B91C1C', '#F87171'],
    '--color-background-body': ['#F7F8FA', '#111112'],
    '--radius-container': '16px',
    // score numbers (the app uses the display types only for them):
    // display-1 = ATS score on My CV, display-2 = match score on cards, display-3 = candidate detail
    '--text-display-1-size': '96px',
    '--text-display-2-size': '56px',
    '--text-display-3-size': '48px',
    '--text-display-1-weight': '700',
    '--text-display-2-weight': '700',
    '--text-display-3-weight': '700',
    '--text-display-1-leading': '1',
    '--text-display-2-leading': '1',
    '--text-display-3-leading': '1',
    '--font-size-base': '1rem',
    // supporting text (evidence, dates) at 14px instead of 12px: readable on a projector
    '--font-size-sm': '0.875rem',
    // card and panel titles (skill names, section titles) at 18px
    '--font-size-lg': '1.125rem',
  },
  components: {
    card: {
      base: {padding: '24px', borderWidth: '1px', borderStyle: 'solid', borderColor: 'var(--color-border)'},
      // the light gray box of the AI texts (advice, explanations)
      'variant:muted': {borderWidth: '0px', padding: '12px 16px', borderRadius: '10px'},
      // an accent note (the CV potential)
      'variant:accent': {
        borderWidth: '0px',
        padding: '14px 16px',
        borderRadius: '10px',
        backgroundColor: 'var(--color-accent-muted)',
      },
    },
    // pills that never shrink (a squeezed badge would hide its number)
    badge: {base: {borderRadius: '9999px', flexShrink: '0'}},
    'progress-bar-track': {base: {height: '8px', borderRadius: '9999px'}},
    'progress-bar-fill': {base: {borderRadius: '9999px'}},
    token: {
      base: {borderRadius: '9999px', fontWeight: '600'},
      // a matched skill: green filled pill
      'color:matched': {
        backgroundColor: 'light-dark(#DCFCE7, #14532D)',
        color: 'var(--color-text-success)',
        borderWidth: '1px',
        borderStyle: 'solid',
        borderColor: 'transparent',
      },
      // a missing skill: red outline pill on the card's background
      'color:missing': {
        backgroundColor: 'var(--color-background-card)',
        color: 'var(--color-text-error)',
        borderWidth: '1px',
        borderStyle: 'solid',
        borderColor: 'var(--color-text-error)',
      },
    },
    text: {
      // meaning colors, always used with a text label
      'color:success': {color: 'var(--color-text-success)'},
      'color:warning': {color: 'var(--color-text-warning)'},
      'color:error': {color: 'var(--color-text-error)'},
    },
    'table-header-cell': {base: {fontSize: 'var(--font-size-sm)', fontWeight: '600', color: 'var(--color-text-secondary)'}},
    'table-cell': {base: {paddingTop: '16px', paddingBottom: '16px'}},
    'table-row': {selected: {backgroundColor: 'var(--color-accent-muted)'}},
  },
});
