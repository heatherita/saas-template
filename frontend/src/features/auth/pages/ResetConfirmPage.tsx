import React, { useState } from "react";
import NavItem from "@/shared/ui/NavItem";
import { MessageSquareText, Upload } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { AuthShell } from "@/features/auth/components/AuthShell"

export function ResetConfirmPage() {
  const params = new URLSearchParams(window.location.search);
  const token = params.get("token") || "";
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [done, setDone] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr(null);
    if (password !== confirm) return setErr("Passwords do not match");
    try {
      // TODO: wire to FastAPI: POST /api/auth/reset/confirm { token, password }
      const res = await fetch("/auth/password/reset/confirm", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token: token, new_password: password }),
      });
      if (!res.ok) {
        const { detail } = await res.json();
        throw new Error(detail || "Reset failed");
        // throw new Error("Reset failed");
      }
      setDone(true);
    } catch (e: any) {
      setErr(e.message);
    }
  };

  return (
    <AuthShell title="Choose a new password">
      {done ? (
        <div className="space-y-2 text-sm text-slate-600">
          <p>Your password has been updated.</p>
          <NavItem to="/signin" icon={MessageSquareText} label="Return to sign in" />
        </div>
      ) : (
        <form onSubmit={onSubmit} className="space-y-3">
          <Input type="password" placeholder="New password" value={password} onChange={(e) => setPassword(e.target.value)} required />
          <Input type="password" placeholder="Confirm new password" value={confirm} onChange={(e) => setConfirm(e.target.value)} required />
          {err && <p className="text-sm text-red-600">{err}</p>}
          <div className="flex items-center justify-end">
            <Button type="submit">Update password</Button>
          </div>
        </form>
      )}
    </AuthShell>
  );
}