import { AB_TIER } from "@/shared/lib/env";
export const LIMITS = {
MVP: { uploadMaxMB: 10, pdfMaxPages: 300 },
PRO: { uploadMaxMB: 20, pdfMaxPages: 500 },
ENTERPRISE: { uploadMaxMB: 50, pdfMaxPages: 1000 },
}[AB_TIER];