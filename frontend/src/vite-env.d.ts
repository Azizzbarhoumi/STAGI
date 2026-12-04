/// <reference types="vite/client" />
interface ImportMetaEnv {
  readonly VITE_API_URL?: string;
  readonly VITE_DEMO_QUICK_LOGIN?: string;
}
interface ImportMeta {
  readonly env: ImportMetaEnv;
}
declare module '*.md?raw' {
  const content: string;
  export default content;
}
