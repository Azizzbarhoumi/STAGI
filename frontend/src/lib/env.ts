/** Build-time settings (Vite env, see vite.config.ts envPrefix). */
const flag = (v: string | undefined) => ['1', 'true', 'yes'].includes(String(v ?? '').toLowerCase());

export const API_URL: string = import.meta.env.VITE_API_URL || 'http://localhost:8000';
/** Demo accounts on the sign-in page and the role switcher in the header. Off outside demos. */
export const QUICK_LOGIN: boolean = flag(import.meta.env.NEXT_PUBLIC_DEMO_QUICK_LOGIN);
/** AI extras outside the use cases (ATS checklist, skill gaps, improvement plan, "what the ATS sees"). Off by default. */
export const AI_EXTRAS: boolean = flag(import.meta.env.FEATURE_AI_EXTRAS);
