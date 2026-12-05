/// <reference types="vite/client" />
interface ImportMetaEnv {
  readonly VITE_API_URL?: string;
  readonly NEXT_PUBLIC_DEMO_QUICK_LOGIN?: string;
  readonly FEATURE_AI_EXTRAS?: string;
}
interface ImportMeta {
  readonly env: ImportMetaEnv;
}
