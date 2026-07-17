import React, { useState } from "react";
import NavItem from "@/shared/ui/NavItem";
import { MessageSquareText, Upload } from "lucide-react";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Separator } from "@/components/ui/separator";
import { AuthShell } from "@/features/auth/components/AuthShell"
import { useAuth } from "@/app/providers/auth-provider"
import { extractErrorMessage } from "@/lib/utils";
import { BRAND_NAME } from "@/shared/lib/env";


export function SignInPage() {
  const { login } = useAuth();
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);


  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await login(identifier, password);
    } catch (err: any) {
      const msg = extractErrorMessage(err.message)
      setError(msg || "Login failed");
    }
  };

  return (
    <AuthShell title={`Sign in to ${BRAND_NAME}`}>
      <form onSubmit={onSubmit} className="space-y-3">
        <Input type="identifier" placeholder="Identifier" value={identifier} onChange={(e) => setIdentifier(e.target.value)} required />
        <Input type="password" placeholder="Password" value={password} onChange={(e) => setPassword(e.target.value)} required />
        {error && <p className="text-sm text-red-600">{error}</p>}
        <div className="flex items-center justify-between">
          <NavItem to="/reset" icon={MessageSquareText} label="Forgot password?" />
          <Button type="submit">{"Sign In"}</Button>
        </div>
      </form>
      <Separator className="my-4" />
      <p className="text-sm text-slate-600">No account?
        <NavItem to="/register" icon={MessageSquareText} label="Create one" />
      </p>
    </AuthShell>
  );
}