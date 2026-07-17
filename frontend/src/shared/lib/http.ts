export async function api<T>(url: string, options: RequestInit = {}): Promise<T> {
  const token = localStorage.getItem("ab_token");
  const res = await fetch(url, {
    ...options,
    credentials: "include",
    headers: { "Content-Type": "application/json" },
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json() as Promise<T>;
}
