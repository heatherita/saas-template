import { joinUrl } from "@/lib/utils";

type FetchWithAuthOpts = {
  baseUrl?: string;
  refreshPath?: string;
  onUnauthorized?: () => void;
};

let refreshPromise: Promise<boolean> | null = null;

export function fetchResponseWithAuth(opts: FetchWithAuthOpts = {}) {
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

  return async function doFetchResponse(
    input: RequestInfo | URL,
    init: RequestInit = {}
  ): Promise<Response> {
    const callerHeaders =
      init.headers instanceof Headers
        ? Object.fromEntries(init.headers.entries())
        : Array.isArray(init.headers)
          ? Object.fromEntries(init.headers)
          : (init.headers as Record<string, string> | undefined) ?? {};

    const url =
      typeof input === "string" || input instanceof URL
        ? joinUrl(baseUrl, String(input))
        : input;

    let res = await fetch(url, {
      ...init,
      headers: callerHeaders,
      credentials: "include",
    });

    const urlStr = typeof url === "string" ? url : url.toString();
    const isRefreshCall = urlStr.includes(refreshPath);

    if (res.status === 401 && !isRefreshCall) {
      const refreshed = await refreshAuth();
      if (!refreshed) {
        onUnauthorized?.();
        return res;
      }

      res = await fetch(url, {
        ...init,
        headers: callerHeaders,
        credentials: "include",
      });

      if (res.status === 401) {
        onUnauthorized?.();
      }
    }

    return res;
  };
}