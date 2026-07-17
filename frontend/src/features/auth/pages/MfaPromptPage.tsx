import React, { useEffect, useState, useRef } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { AuthShell } from "@/features/auth/components/AuthShell"
import { useAuth } from "@/app/providers/auth-provider"
import { useLocation, useNavigate } from "react-router-dom";

export function MfaPromptPage() {
  const { logout, completeLogin } = useAuth();
  const [code, setCode] = useState("");
  const [status, setStatus] = useState<string | null>(null);
  const [cooldown, setCooldown] = useState(0);
  const timerRef = useRef<number | null>(null);
  const location = useLocation();
  const navigate = useNavigate();

  // read params passed via navigate("/mfa", { state: { challengeId, maskedEmail, identifier } })
  const state = (location.state || {}) as { challengeId?: string; maskedEmail?: string; identifier?: string };
  const challengeId = state.challengeId ?? "";
  const maskedEmail = state.maskedEmail ?? "";
  const identifier = state.identifier ?? "";

  if (!challengeId || !identifier) {
    setTimeout(() => navigate("/signin"), 10);
  }

  const canResend = cooldown === 0;

  const verify = async () => {
    try {
      setStatus(null);
      const res = await fetch("/auth/mfa/verify", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ challenge_id: challengeId, code, identifier }),
      });
      if (!res.ok) {
        const { detail } = await res.json();
        throw new Error(detail || "Login failed");
      }

      await completeLogin(identifier);
      setStatus("Success — signed in with MFA");
      navigate("/gallery");
      return;
    }
    catch (err: any) {
      setStatus(err.message || "MFA verification failed");
    }
  };


  async function handleResend() {
    if (!canResend) return;
    const res = await fetch("/auth/mfa/resend", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ challenge_id: challengeId }),
    });
    if (res.ok) {
      const data = await res.json();


      setCooldown(45);

      if (timerRef.current) clearInterval(timerRef.current);
      if (cooldown > 0) {
        timerRef.current = window.setInterval(() => {
          setCooldown(s => {
            if (s <= 1) { if (timerRef.current) clearInterval(timerRef.current); timerRef.current = null; return 0; }
            return s - 1;
          });
        }, 1000);
      }
      setStatus("A new code has been sent");
    }
  }

  function toMs(t: string | number) {
    const n = Number(t);
    if (!Number.isNaN(n)) return n < 1e12 ? n * 1000 : n; // secs → ms
    return new Date(t as string).getTime();               // ISO
  }

  async function fetchCooldown() {
    // const r = await fetch("/mfa/status", { cache: "no-store" });
    const res = await fetch("/auth/mfa/status", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ challenge_id: challengeId }),
    });
    if (res.ok) {
      const data = await res.json();


      const nextMs = toMs(data.resend_available_at);
      const sec = Math.max(0, Math.ceil((nextMs - Date.now()) / 1000));
      console.log("fetchCooldown Cooldown:", sec);
      setCooldown(sec);

      if (timerRef.current) clearInterval(timerRef.current);
      if (sec > 0) {
        timerRef.current = window.setInterval(() => {
          setCooldown(s => {
            if (s <= 1) { if (timerRef.current) clearInterval(timerRef.current); timerRef.current = null; return 0; }
            return s - 1;
          });
        }, 1000);
      }
    }
  }

  useEffect(() => {
    fetchCooldown();            // <-- no .then(setCooldown)
    return () => { if (timerRef.current) clearInterval(timerRef.current); };
  }, []);

  return (
    <AuthShell title="Enter MFA code">
      <div className="space-y-3">
        {maskedEmail && <p className="text-sm text-slate-500">Enter the code that was sent to: {maskedEmail}</p>}
        <Input value={code} onChange={(e) => setCode(e.target.value)} placeholder="123456" className="max-w-[160px]" />
        {status && <p className="text-sm text-slate-600">{status}</p>}
        <div className="flex gap-2">
          <Button onClick={verify}>Verify</Button>
          <Button onClick={handleResend}
            disabled={!canResend}
          >
            {!canResend ? `Resend in ${cooldown}s` : "Resend code"}
          </Button>
          <Button variant="outline" onClick={logout}>Cancel</Button>
        </div>
      </div>
    </AuthShell>
  );
}
