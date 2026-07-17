/// <reference types="vite/client" />
interface ImportMetaEnv {
  readonly VITE_AB_TIER?: "MVP" | "PRO" | "ENTERPRISE";
  readonly VITE_BRAND_NAME?: string;
  readonly VITE_APP_NAMESPACE?: string;
}
interface ImportMeta {
  readonly env: ImportMetaEnv;
}
