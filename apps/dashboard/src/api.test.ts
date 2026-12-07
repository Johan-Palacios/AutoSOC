// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from "vitest";
import { api, ApiError } from "./api";

afterEach(() => {
  vi.unstubAllGlobals();
  document.cookie = "__Host-autosoc_csrf=; max-age=0; path=/";
});
describe("same-origin API client", () => {
  it("sends session credentials without storing tokens", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(
        new Response(JSON.stringify({ items: [] }), { status: 200 }),
      );
    vi.stubGlobal("fetch", fetchMock);
    await expect(api("/organizations")).resolves.toEqual({ items: [] });
    expect(fetchMock.mock.calls[0][0]).toBe("/api/v1/organizations");
    expect(fetchMock.mock.calls[0][1]).toMatchObject({
      credentials: "same-origin",
      cache: "no-store",
    });
  });
  it("sends CSRF on state changes", async () => {
    const cookie = vi
      .spyOn(document, "cookie", "get")
      .mockReturnValue("__Host-autosoc_csrf=sample");
    const fetchMock = vi
      .fn()
      .mockResolvedValue(new Response("{}", { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    await api("/auth/logout", { method: "POST" });
    expect(
      (fetchMock.mock.calls[0][1].headers as Headers).get("X-CSRF-Token"),
    ).toBe("sample");
    cookie.mockRestore();
  });
  it("preserves status and request identifier without returning error payload", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response('{"detail":"private"}', {
          status: 403,
          headers: { "X-Request-ID": "abc" },
        }),
      ),
    );
    await expect(api("/secret")).rejects.toEqual(new ApiError(403, "abc"));
  });
  it("signals expired sessions without repeatedly signaling the session probe", async () => {
    const listener = vi.fn();
    window.addEventListener("autosoc:session-expired", listener);
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(new Response("{}", { status: 401 })),
    );
    await expect(api("/organizations")).rejects.toBeInstanceOf(ApiError);
    await expect(api("/auth/session")).rejects.toBeInstanceOf(ApiError);
    expect(listener).toHaveBeenCalledTimes(1);
    window.removeEventListener("autosoc:session-expired", listener);
  });
  it("signals permission changes on forbidden requests", async () => {
    const listener = vi.fn();
    window.addEventListener("autosoc:permissions-changed", listener);
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(new Response("{}", { status: 403 })),
    );
    await expect(api("/organizations")).rejects.toBeInstanceOf(ApiError);
    expect(listener).toHaveBeenCalledTimes(1);
    window.removeEventListener("autosoc:permissions-changed", listener);
  });
});
