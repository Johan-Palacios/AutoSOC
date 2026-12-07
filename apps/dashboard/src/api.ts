import type { components } from "./openapi.generated";

export type Session = components["schemas"]["SessionResponse"];
export type OverviewResponse = components["schemas"]["OverviewResponse"];
export type Row = Record<string, unknown> & { id: string };
export type Page = { items: Row[]; total: number; next_cursor: string | null };
export class ApiError extends Error {
  constructor(
    public status: number,
    public requestId: string | null,
  ) {
    super(`HTTP ${status}`);
  }
}
export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers);
  if (init?.method && !["GET", "HEAD"].includes(init.method)) {
    const csrf = document.cookie
      .split("; ")
      .find((part) => part.startsWith("__Host-autosoc_csrf="))
      ?.split("=")
      .slice(1)
      .join("=");
    if (csrf) headers.set("X-CSRF-Token", decodeURIComponent(csrf));
  }
  const response = await fetch(`/api/v1${path}`, {
    ...init,
    headers,
    credentials: "same-origin",
    cache: "no-store",
  });
  if (response.status === 401 && path !== "/auth/session")
    window.dispatchEvent(new Event("autosoc:session-expired"));
  if (response.status === 403 && path !== "/auth/session")
    window.dispatchEvent(new Event("autosoc:permissions-changed"));
  if (!response.ok)
    throw new ApiError(response.status, response.headers.get("X-Request-ID"));
  return response.json() as Promise<T>;
}
