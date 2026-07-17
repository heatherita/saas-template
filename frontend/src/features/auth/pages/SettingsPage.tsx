import React, { useState } from "react";
import { useLocation } from "react-router-dom";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { MessageSquareText, Upload } from "lucide-react";
import NavItem from "@/shared/ui/NavItem";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Separator } from "@/components/ui/separator";
import { AuthShell } from "@/features/auth/components/AuthShell"
import { useAuth } from "@/app/providers/auth-provider"
import { extractErrorMessage } from "@/lib/utils";


export function SettingsPage() {
  const { user, domain, authedFetch, logout } = useAuth();
  const location = useLocation();
  const showNoDomainNotice = !domain?.name && Boolean(new URLSearchParams(location.search).get("next"));
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);
  const [errReset, setErrReset] = useState<string | null>(null);
  const [errMfaEnable, setErrMfaEnable] = useState<string | null>(null);
  const [errMfaDisable, setErrMfaDisable] = useState<string | null>(null);
  const [mfaEnabledSent, setMfaEnabledSent] = useState(false); // NEW
  const [mfaDisabledSent, setMfaDisabledSent] = useState(false); // NEW


  const enableMfa = async () => {
    setErrMfaEnable(null);
    try {
      const data = await authedFetch("/auth/mfa/enable", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
      });

      setMfaEnabledSent(true)
    } catch (e: any) {
      const msg = extractErrorMessage(e);
      setErrMfaEnable(msg);
    }
  };

  const disableMfa = async () => {
    setErrMfaDisable(null);
    try {
      const data = await authedFetch("/auth/mfa/disable", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
      });

      setMfaDisabledSent(true)
    } catch (e: any) {
      const msg = extractErrorMessage(e);
      setErrMfaDisable(msg);
    }
  };

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrReset(null);
    try {
      // TODO: wire to FastAPI: POST /api/auth/reset/request { email }
      const res = await fetch("/auth/password/reset/request", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ identifier: email }),
      });
      if (!res.ok) {
        const { detail } = await res.json();
        throw new Error(detail || "Could not send reset email");
        // throw new Error("Could not send reset email");
      }
      setSent(true);
    } catch (e: any) {
      const msg = extractErrorMessage(e);
      setErrReset(msg);
    }
  };




  return (
    <AuthShell title="Settings">
      <div className="max-w-3xl p-4">
        <div className="rounded-xl border p-6 shadow-sm bg-white">
          {showNoDomainNotice && (
            <div className="mb-4 rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">
              Your account does not have a domain yet, so those pages are unavailable. Please contact an admin.
            </div>
          )}
          <h3 className="text-sm font-semibold">Account</h3>
          <span className="text-sm text-slate-600 whitespace-nowrap">Signed in as {user?.email || "Unknown user"} from {domain?.name || "Unknown"}</span>
          <Separator />
          <div className="flex items-center justify-between">
            {sent ? (
              <div className="space-y-2 text-sm text-slate-600">
                <p>We’ve sent a password reset link to <strong>{email}</strong> if it exists in our system.</p>
                <NavItem to="/signin" icon={MessageSquareText} label="Return to sign in" />
              </div>
            ) : (
              <form onSubmit={onSubmit} className="space-y-3 mt-3">
                <label htmlFor="resetPw" className="flex items-start gap-2">
                  Reset User Password
                </label>
                <Input id="resetPw" type="email" placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} required />
                {errReset && <p className="text-sm text-red-600">{errReset}</p>}
                <div className="flex items-center justify-between mb-4">
                  <span className="text-xs text-slate-500 mr-4">We’ll email a reset link.</span>
                  <Button type="submit">Send reset link</Button>
                </div>
              </form>
            )}
          </div>

          <Separator />
          {!user?.mfa_enabled &&
            <div className="space-y-2 text-sm text-slate-600">
              <div className="rounded-lg border border-amber-200 bg-amber-50 p-3">
                <label htmlFor="enableMfaCheck" className="flex items-start gap-2">
                  Enable Two-Factor Authentication
                </label>
                <input
                  id="enableMfaCheck"
                  type="checkbox"
                  className="mt-1"
                  onChange={enableMfa}
                  required
                />
              </div>
              {errMfaEnable && <p className="text-sm text-red-600">{errMfaEnable}</p>}
              {mfaEnabledSent &&
                <div className="rounded-lg border border-amber-200 bg-amber-50 p-3">
                  <span className="text-sm text-slate-800">
                    MFA has been enabled. An email code will be sent on next login."
                  </span>
                  <button onClick={logout} className="ml-2 rounded-xl border px-3 py-1.5 text-sm  text-gray-500 hover:text-gray-700">
                    Sign Out
                  </button>
                </div>
              }
            </div>
          }

          <Separator />
          {!!user?.mfa_enabled &&
            <div className="space-y-2 text-sm text-slate-600">
              <div className="rounded-lg border border-amber-200 bg-amber-50 p-3">
                <label htmlFor="disableMfaCheck" className="flex items-start gap-2">
                  Disable Two-Factor Authentication
                </label>
                <input
                  id="disableMfaCheck"
                  type="checkbox"
                  className="mt-1"
                  onChange={disableMfa}
                  required
                />
              </div>
              {errMfaDisable && <p className="text-sm text-red-600">{errMfaDisable}</p>}
              {mfaDisabledSent &&
                <div className="rounded-lg border border-amber-200 bg-amber-50 p-3">
                  <span className="text-sm text-slate-800">
                    MFA has been disabled. No email code will be sent on next login. Please note that you have disabled an important security feature.
                  </span>
                  <button onClick={logout} className="ml-2 rounded-xl border px-3 py-1.5 text-sm  text-gray-500 hover:text-gray-700">
                    Sign Out
                  </button>
                </div>
              }
            </div>
          }

        </div>
      </div>
    </AuthShell>
  );
}
