import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import AppShell from "@/app/layout/AppShell";
import { AuthProvider } from "@/app/providers/auth-provider";
import { Protected, RequireDomain, RequirePlatformAdmin } from "@/app/router/guards";

// pages
import { SignInPage } from "@/features/auth/pages/SignInPage";
import { RegisterPage } from "@/features/auth/pages/RegisterPage";
import { ResetConfirmPage } from "@/features/auth/pages/ResetConfirmPage";
import { MfaPromptPage } from "@/features/auth/pages/MfaPromptPage";
import { SettingsPage } from "@/features/auth/pages/SettingsPage";
import { SelectDomainPage } from "@/features/auth/pages/SelectDomainPage";

import ContactPage from "@/features/contact/pages/ContactPage";
import LandingPage from "@/features/home/pages/LandingPage";
import MediaPage from "@/features/media/pages/MediaPage";
import PublicMediaPage from "@/features/media/pages/PublicMediaPage";
import PlatformAdminMediaPage from "@/features/media/pages/PlatformAdminMediaPage";


export default function AppRouter() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppShell>
          <Routes>
            <Route path="/signin" element={<SignInPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/reset" element={<SettingsPage />} />
            <Route path="/reset/confirm" element={<ResetConfirmPage />} />
            <Route path="/mfa" element={<MfaPromptPage />} />
            <Route path="/select-domain" element={<SelectDomainPage />} />

            <Route path="/settings" element={<Protected><SettingsPage /></Protected>} />
            <Route path="/media" element={<Navigate to="/gallery" replace />} />
            <Route path="/media-library" element={<Navigate to="/gallery" replace />} />
            <Route path="/gallery" element={<RequireDomain><MediaPage /></RequireDomain>} />
            <Route path="/admin/media" element={<Navigate to="/moderate" replace />} />
            <Route path="/moderate" element={<RequirePlatformAdmin><PlatformAdminMediaPage /></RequirePlatformAdmin>} />
            <Route path="/contact" element={<ContactPage />} />
            <Route path="/m" element={<PublicMediaPage />} />
            <Route path="/m/:domainName" element={<PublicMediaPage />} />

            <Route path="/" element={<LandingPage />} />

            <Route path="*" element={<Navigate to="/gallery" replace />} />
          </Routes>
        </AppShell>
      </AuthProvider>
    </BrowserRouter>
  );
}
