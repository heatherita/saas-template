import { joinUrl } from "@/lib/utils";

type FetchWithAuthOpts = {
  baseUrl?: string;
  refreshPath?: string; // default: /auth/refresh
  onUnauthorized?: () => void;
};

let refreshPromise: Promise<boolean> | null = null;

export function fetchWithAuth(opts: FetchWithAuthOpts = {}) {
  const {
    baseUrl = "",
    refreshPath = "/auth/refresh",
    onUnauthorized,
  } = opts;

  async function refreshAuth(): Promise<boolean> {
    if (refreshPromise) return refreshPromise;

    refreshPromise = (async () => {
      const res = await fetch(joinUrl(baseUrl, refreshPath), {
        method: "POST",
        credentials: "include",
        headers: { Accept: "application/json" },
      });
      return res.ok;
    })().finally(() => {
      refreshPromise = null;
    });

    return refreshPromise;
  }

  //this is the function that will be returned and used for making authenticated fetch calls
  return async function doFetch<T>(
    input: RequestInfo | URL,
    init: RequestInit = {}
  ): Promise<T> {
    const isFormData =
      typeof FormData !== "undefined" && init.body instanceof FormData;

    const callerHeaders =
      init.headers instanceof Headers
        ? Object.fromEntries(init.headers.entries())
        : Array.isArray(init.headers)
          ? Object.fromEntries(init.headers)
          : (init.headers as Record<string, string> | undefined) ?? {};

    const headers: Record<string, string> = {
      ...callerHeaders,
    };

    // Let browser manage multipart boundaries
    if (isFormData) {
      for (const k of Object.keys(headers)) {
        if (k.toLowerCase() === "content-type") delete headers[k];
      }
    }

    const url =
      typeof input === "string" || input instanceof URL
        ? joinUrl(baseUrl, String(input))
        : input;

    let res = await fetch(url, {
      ...init,
      headers,
      credentials: "include", // <-- cookie auth
    });

    const urlStr = typeof url === "string" ? url : url.toString();
    const isRefreshCall = urlStr.includes(refreshPath);

    if (res.status === 401 && !isRefreshCall) {
      const refreshed = await refreshAuth();
      if (!refreshed) {
        onUnauthorized?.();
        throw new Error("Unauthorized");
      }

      // retry once
      res = await fetch(url, {
        ...init,
        headers,
        credentials: "include",
      });

      if (res.status === 401) {
        onUnauthorized?.();
        throw new Error("Unauthorized");
      }
    }

    if (!res.ok) {
      const bodyText = await res.text();
      const err = new Error(
        `HTTP ${res.status} ${res.statusText} @ ${urlStr}\n${bodyText}`
      );
      (err as any).status = res.status;
      (err as any).body = bodyText;
      throw err;
    }

    const ct = res.headers.get("content-type") || "";
    return (ct.includes("application/json") ? res.json() : res.text()) as T;
  };
}


