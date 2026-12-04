/** Build-time settings (Vite env). */
export const API_URL: string = (import.meta.env.VITE_API_URL as string | undefined) || 'http://localhost:8000';
export const QUICK_LOGIN: boolean = ['1', 'true', 'yes'].includes(
  String(import.meta.env.VITE_DEMO_QUICK_LOGIN ?? '').toLowerCase(),
);
