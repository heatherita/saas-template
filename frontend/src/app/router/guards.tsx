import React from "react";
import { useAuth, AUTH_STATUS } from "@/app/providers/auth-provider";
import { Navigate, useLocation, NavLink } from "react-router-dom";
import NavItem from "@/shared/ui/NavItem";
import { MessageSquareText, Upload, Mails } from "lucide-react";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";

export function Protected({ children }: { children: React.ReactNode }) {

  const { authStatus } = useAuth();
  const location = useLocation();

  if (authStatus === AUTH_STATUS.LOADING) {
    return <FullScreenSpinner label="Checking your session…" />;
  }
  if (authStatus !== AUTH_STATUS.AUTHENTICATED) {
    // remember where user wanted to go
    // const next = location.pathname + location.search;
    // return <Navigate to={`/signin?next=${encodeURIComponent(next)}`} replace />;
    return <Navigate to="/signin" replace />;
  }
  return <>{children}</>;
}

export function RequireDomain({ children }: { children: React.ReactNode }) {
  const { authStatus, domain, user } = useAuth();
  const location = useLocation();

  if (authStatus === AUTH_STATUS.LOADING) {
    return <FullScreenSpinner label="Checking your session…" />;
  }
  if (authStatus !== AUTH_STATUS.AUTHENTICATED) {
    return <Navigate to="/signin" replace />;
    // return <Navigate to={`/signin?next=${encodeURIComponent(location.pathname)}`} replace />;
  }
  if (!domain?.name) {
    if (user?.is_platform_admin) {
      return <Navigate to="/moderate" replace />;
    }
    return <Navigate to={`/select-domain?next=${encodeURIComponent(location.pathname)}`} replace />;
  }
  return <>{children}</>;
}

export function RequirePlatformAdmin({ children }: { children: React.ReactNode }) {
  const { authStatus, user } = useAuth();

  if (authStatus === AUTH_STATUS.LOADING) {
    return <FullScreenSpinner label="Checking your session…" />;
  }
  if (authStatus !== AUTH_STATUS.AUTHENTICATED) {
    return <Navigate to="/signin" replace />;
  }
  if (!user?.is_platform_admin) {
    return <Navigate to="/gallery" replace />;
  }
  return <>{children}</>;
}


export function AuthGate() {
  return (
    <div className="flex min-h-[60vh] items-center justify-center p-6">
      <Card className="max-w-md">
        <CardHeader>
          <CardTitle className="text-base">Please sign in</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3 text-sm text-slate-600">
          <p>You need to be signed in to access this area.</p>
          <div className="flex gap-2">
            <Button asChild>
              <NavLink to="/signin">Go to Sign In</NavLink>
            </Button>
            <Button asChild variant="outline">
              <NavLink to="/register">Create Account</NavLink>
              <NavItem to="/register" icon={MessageSquareText} label="Create Account" />
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

function FullScreenSpinner({ label = "Loading…" }: { label?: string }) {
  return (
    <div className="grid min-h-[50vh] place-items-center p-6 text-sm text-slate-600">
      <div className="flex items-center gap-2">
        <span className="h-4 w-4 animate-spin rounded-full border-2 border-slate-300 border-t-transparent" />
        <span>{label}</span>
      </div>
    </div>
  );
}
