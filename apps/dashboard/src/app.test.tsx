// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { App } from "./main";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});
function renderApp(path = "/") {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[path]}>
        <App />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}
describe("session and permission boundaries", () => {
  it("offers IdP login for an anonymous user", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(new Response("{}", { status: 401 })),
    );
    renderApp();
    const login = await screen.findByRole("link", { name: /Iniciar sesión/ });
    expect(login.getAttribute("href")).toBe("/api/v1/auth/login");
  });
  it("does not display unauthorized navigation and denies its direct route", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            identity_id: "user",
            identity_type: "human",
            organization_id: "org",
            state: "active",
            role: "Auditor",
            permissions: ["audit:read"],
            expires_at: "2030-01-01T00:00:00Z",
          }),
          { status: 200 },
        ),
      ),
    );
    renderApp("/cases");
    await waitFor(() =>
      expect(screen.getByRole("alert").textContent).toContain(
        "Acceso denegado",
      ),
    );
    expect(screen.queryByRole("link", { name: "Casos" })).toBeNull();
    expect(screen.getByRole("link", { name: "Auditoría" })).toBeTruthy();
  });
});

describe("operational views", () => {
  const session = {
    identity_id: "user",
    identity_type: "human",
    organization_id: "org",
    state: "active",
    role: "SOC Analyst",
    permissions: ["alerts:read", "cases:read"],
    expires_at: "2030-01-01T00:00:00Z",
  };
  it("filters alerts on the server and renders event text as text", async () => {
    const fetchMock = vi.fn(async (url: string) => {
      if (url.endsWith("/auth/session")) return Response.json(session);
      return Response.json({
        items: [
          {
            id: "alert-1",
            title: "<img src=x onerror=alert(1)>",
            effective_severity: "CRITICAL",
          },
        ],
        total: 1,
        next_cursor: null,
      });
    });
    vi.stubGlobal("fetch", fetchMock);
    const view = renderApp("/alerts");
    expect(
      await screen.findByText("<img src=x onerror=alert(1)>"),
    ).toBeTruthy();
    expect(view.container.querySelector("img")).toBeNull();
    fireEvent.change(screen.getByRole("combobox", { name: /Severity/ }), {
      target: { value: "CRITICAL" },
    });
    await waitFor(() =>
      expect(
        fetchMock.mock.calls.some(([url]) => url.includes("severity=CRITICAL")),
      ).toBe(true),
    );
  });
  it("shows a permission error for a forbidden case response", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) =>
        url.endsWith("/auth/session")
          ? Response.json(session)
          : new Response("{}", {
              status: 403,
              headers: { "X-Request-ID": "trace-1" },
            }),
      ),
    );
    renderApp("/cases");
    expect((await screen.findByRole("alert")).textContent).toContain(
      "Acceso denegado",
    );
    expect(screen.getByText("Request ID: trace-1")).toBeTruthy();
  });
});
