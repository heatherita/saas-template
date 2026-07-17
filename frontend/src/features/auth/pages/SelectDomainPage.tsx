import React, { useEffect, useMemo, useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { AuthShell } from "@/features/auth/components/AuthShell";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { AUTH_STATUS, Domain, useAuth } from "@/app/providers/auth-provider";

export function SelectDomainPage() {
  const { authStatus, user, domain, setActiveDomain } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [selectedId, setSelectedId] = useState<number | null>(domain?.id ?? null);
  const [error, setError] = useState<string | null>(null);

  const availableDomains = useMemo(
    () =>
      (user?.domains ?? [])
        .map((membership) => membership?.domain ?? null)
        .filter((candidate): candidate is NonNullable<Domain> => Boolean(candidate)),
    [user?.domains],
  );

  useEffect(() => {
    if (!selectedId && availableDomains.length > 0) {
      setSelectedId(domain?.id ?? availableDomains[0].id);
    }
  }, [availableDomains, domain?.id, selectedId]);

  const onSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    const selected = availableDomains.find((item) => item.id === selectedId) ?? null;
    if (!selected) {
      setError("Select a domain to continue.");
      return;
    }

    setActiveDomain(selected);

    const search = new URLSearchParams(location.search);
    const next = search.get("next") || "/gallery";
    navigate(next, { replace: true });
  };

  if (authStatus === AUTH_STATUS.LOADING) {
    return (
      <AuthShell title="Select a domain">
        <div className="text-sm text-slate-600">Loading your account…</div>
      </AuthShell>
    );
  }

  if (authStatus !== AUTH_STATUS.AUTHENTICATED) {
    const nextParam = location.pathname ? `?next=${encodeURIComponent(location.pathname)}` : "";
    return <Navigate to={`/signin${nextParam}`} replace />;
  }

  if (availableDomains.length === 0) {
    return (
      <AuthShell title="Select a domain">
        <div className="space-y-3 text-sm text-slate-600">
          <p>Your account does not have any domains assigned yet.</p>
          <Button onClick={() => navigate("/settings", { replace: true })} variant="outline">
            Go to settings
          </Button>
        </div>
      </AuthShell>
    );
  }

  return (
    <AuthShell title="Select a domain">
      <form onSubmit={onSubmit} className="space-y-4">
        <p className="text-sm text-slate-600">
          Choose which domain you want to use for this session.
        </p>
        <div className="space-y-3">
          {availableDomains.map((item) => (
            <label
              key={item.id}
              className={`flex cursor-pointer items-start gap-3 rounded-lg border p-3 text-sm ${
                selectedId === item.id ? "border-emerald-400 bg-emerald-50" : "border-slate-200"
              }`}
            >
              <input
                type="radio"
                name="domain"
                value={item.id}
                checked={selectedId === item.id}
                onChange={() => setSelectedId(item.id)}
                className="mt-1"
              />
              <span>
                <span className="block font-medium text-slate-900">{item.fullname ?? item.name}</span>
                <span className="block text-slate-500">{item.name}</span>
                {item.description && (
                  <span className="mt-1 block text-xs text-slate-500">{item.description}</span>
                )}
              </span>
            </label>
          ))}
        </div>
        {error && <p className="text-sm text-red-600">{error}</p>}
        <Separator />
        <div className="flex items-center justify-end">
          <Button type="submit">Continue</Button>
        </div>
      </form>
    </AuthShell>
  );
}
