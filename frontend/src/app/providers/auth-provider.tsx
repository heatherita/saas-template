import React, { createContext, useContext, useMemo, useEffect, useState } from "react";
import { useNavigate, useLocation } from "react-router-dom";
import { fetchWithAuth } from "@/features/auth/lib/fetchWithAuth";
import { fetchResponseWithAuth } from "@/features/auth/lib/fetchResponseWithAuth";
import { APP_NAMESPACE } from "@/shared/lib/env";

export const AUTH_STATUS = Object.freeze({
    LOADING: "loading",
    AUTHENTICATED: "authenticated",
    UNAUTHENTICATED: "unauthenticated",
} as const);

export type AuthStatus = typeof AUTH_STATUS[keyof typeof AUTH_STATUS];

// shape returned by /auth/me/
export type DomainMembership = {
    domain_id: number;
    role?: string;
    domain?: Domain;
};

export type Domain = {
    id: number;
    name: string;
    fullname?: string;
    description?: string;
    date_created?: string;
} | null;

export type User = {
    id: number;
    username: string;
    fullname?: string;
    email?: string;
    status?: string | null;
    mfa_enabled?: boolean;
    date_created?: string;
    is_platform_admin?: boolean;
    domains?: DomainMembership[];
    activeDomain?: Domain | null;
} | null;

type RegisterUserPayload = {
    email?: string | null;
    password: string;
    confirm?: string;
    username: string;
    fullname?: string | null;
    domain_name: string;
    url?: string | null;
};

type AuthCtx = {
    authStatus: AuthStatus;
    identifier: string | null;
    domain: Domain | null;
    user: User;
    login: (identifier: string, password: string) => Promise<void>;
    registerUser: (data: RegisterUserPayload) => Promise<void>;
    logout: () => void;
    completeLogin: (identifierHint?: string) => Promise<void>;
    setActiveDomain: (domain: Domain) => void;
    authedFetch: ReturnType<typeof fetchWithAuth>;
};

const AuthContext = createContext<AuthCtx | null>(null);

function readSession(env: string) {
    const identifier = sessionStorage.getItem(`${APP_NAMESPACE}:identifier`);
    const domainJson = sessionStorage.getItem(`${APP_NAMESPACE}:domain`);
    const domain = domainJson ? (JSON.parse(domainJson) as Domain) : null;
    const userJson = sessionStorage.getItem(`${APP_NAMESPACE}:user`);
    const user = userJson ? (JSON.parse(userJson) as User) : null;
    if (!identifier) return { identifier: null, domain: null, user: null, access: null, refresh: null };
    return { identifier, domain, user };
}

function writeSession(env: string, identifier: string, user: User, domain: Domain) {
    sessionStorage.setItem(`${APP_NAMESPACE}:identifier`, identifier);
    sessionStorage.setItem(`${APP_NAMESPACE}:domain`, JSON.stringify(domain));
    sessionStorage.setItem(`${APP_NAMESPACE}:user`, JSON.stringify(user));
}

function clearSession(env: string) {
    sessionStorage.removeItem(`${APP_NAMESPACE}:identifier`);
    sessionStorage.removeItem(`${APP_NAMESPACE}:domain`);
    sessionStorage.removeItem(`${APP_NAMESPACE}:user`);
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
    const navigate = useNavigate();
    const location = useLocation();

    const [identifier, setIdentifier] = useState<string | null>(null);
    const [user, setUser] = useState<User>(null);
    const [domain, setDomain] = useState<Domain>(null);
    const [authStatus, setAuthStatus] = useState<AuthStatus>(AUTH_STATUS.LOADING);



    useEffect(() => {
        const publicPrefixes = ["/signin", "/register", "/reset/confirm", "/reset", "/mfa", "/contact", "/b", "/m"];
        const publicExact = ["/"];

        const path = location.pathname;
        const isPublic =
            publicExact.includes(path) ||
            publicPrefixes.some((p) => path === p || path.startsWith(p + "/"));

        const s = readSession("dev");
        setIdentifier(s.identifier);
        setDomain(s.domain);
        setUser(s.user);

        if (isPublic && !s.identifier) {
            setAuthStatus(AUTH_STATUS.UNAUTHENTICATED);
            return;
        }

        fetchUserInfo().catch((err) => {
            console.error("Failed to fetch user info on load:", err);
            clearSession("dev");
            setIdentifier(null);
            setDomain(null);
            setUser(null);
            setAuthStatus(AUTH_STATUS.UNAUTHENTICATED);
            if (!isPublic) {
                navigate("/signin", { replace: true });
            }
        });
    }, [location.pathname]);

    // login uses the api helper
    async function login(identifierIn: string, password: string) {
        const res = await fetch("/auth/login", {
            method: "POST",
            credentials: "include",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ identifier: identifierIn, password }),
        });
        if (!res.ok) throw new Error(await res.text());
        const data = await res.json();

        if (data?.mfa_required) {
            console.log("mfa required: " + data?.mfa_required)
            navigate("/mfa", {
                state: {
                    challengeId: data.challenge_id,
                    maskedEmail: data.masked_email,
                    identifier: identifierIn,
                }
            });
        } else {
            console.log("Login successful:", { data });
            // delegate to shared completion logic
            await completeLogin(identifierIn);
        }
    }

    // common completion logic called after login OR mfa verify when tokens are present
    async function completeLogin(identifierHint?: string) {
        try {
            await fetchUserInfo();
        } catch (err) {
            console.error("Failed to fetch user info after login:", err);
            // fallback: if we have an identifier hint, write partial session so refresh flows could still work
            if (identifierHint) writeSession("dev", identifierHint, null, null);
            logout();
            throw err;
        }
    }

    async function fetchUserInfo() {
        const resp = await authedFetchResponse("/auth/me", {
            method: "GET",
            headers: { Accept: "application/json" },
        });

        if (!resp.ok) {
            throw new Error(`Unable to fetch user info: ${resp.status}`);
        }

        // const mappedUser = resp;
        const mappedUser: User = await resp.json();

        const tmpDomains = Array.isArray(mappedUser.domains) ? mappedUser.domains : [];
        const availableDomains = tmpDomains
            .map((membership) => membership?.domain ?? null)
            .filter((candidate): candidate is NonNullable<Domain> => Boolean(candidate));

        const storedDomain = readSession("dev").domain;
        const storedMatch = storedDomain
            ? availableDomains.find((candidate) => candidate?.id === storedDomain?.id) ?? null
            : null;

        const tmpActiveDomain =
            storedMatch ?? (availableDomains.length === 1 ? availableDomains[0] : null);

        setUser({
            ...mappedUser,
            activeDomain: tmpActiveDomain,
        });
        setDomain(tmpActiveDomain);
        setIdentifier(mappedUser?.username ?? null);

        const usedIdentifier = mappedUser?.username ?? mappedUser?.email ?? "";
        if (usedIdentifier) {
            writeSession("dev", usedIdentifier, mappedUser, tmpActiveDomain);
        }

        setAuthStatus(AUTH_STATUS.AUTHENTICATED);
    }

    async function registerUser(data: RegisterUserPayload) {
        const res = await fetch("/auth/register", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            credentials: "include",
            body: JSON.stringify(data),
        });
        if (!res.ok) {
            const bodyText = await res.text();
            const err = new Error(`Registration failed: ${bodyText}`);
            (err as any).status = res.status;
            (err as any).body = bodyText;
            throw err;
        }
        await completeLogin(data.username ?? data.email);
    }

    async function logout() {

        const res = await fetch("/auth/logout", {
            method: "POST",
            credentials: "include",
        });

        clearSession("dev");
        setIdentifier(null);
        setDomain(null);
        setUser(null);
        setAuthStatus(AUTH_STATUS.UNAUTHENTICATED);
        navigate("/signin", { replace: true });
    }

    function setActiveDomain(nextDomain: Domain) {
        setDomain(nextDomain);
        setUser((prev) => (prev ? { ...prev, activeDomain: nextDomain } : prev));
        const usedIdentifier = identifier ?? user?.username ?? user?.email ?? "";
        const updatedUser = user ? { ...user, activeDomain: nextDomain } : user;
        if (usedIdentifier) {
            writeSession("dev", usedIdentifier, updatedUser, nextDomain);
        }
    }

    // this calls doFetch internally, which will trigger a refresh if needed, and handle 401s by redirecting to login
    const authedFetch = useMemo(() => {
        return fetchWithAuth({
            onUnauthorized: () => {
                navigate("/signin?next=" + encodeURIComponent(location.pathname));
            },
        });
    }, [navigate, location.pathname]);

    const authedFetchResponse = useMemo(() => {
        return fetchResponseWithAuth({
            onUnauthorized: () => {
                navigate("/signin?next=" + encodeURIComponent(location.pathname));
            },
        });
    }, [navigate, location.pathname]);

    const value: AuthCtx = {
        authStatus,
        identifier,
        domain,
        user,
        login,
        registerUser,
        logout,
        completeLogin,
        setActiveDomain,
        authedFetch,
    };

    return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
    const ctx = useContext(AuthContext);
    if (!ctx) throw new Error("useAuth must be used within <AuthProvider>");
    return ctx;
}
