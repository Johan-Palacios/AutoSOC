import React, { useEffect, useState } from "react";
import { Link, NavLink, Route, Routes, useParams } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import "./i18n";
import "./style.css";
import {
  api,
  ApiError,
  type OverviewResponse,
  type Page,
  type Row,
  type Session,
} from "./api";

const menus = [
  ["overview", "status:read"],
  ["alerts", "alerts:read"],
  ["cases", "cases:read"],
  ["processing", "cases:read"],
  ["users", "users:read"],
  ["services", "services:read"],
  ["roles", "roles:read"],
  ["audit", "audit:read"],
  ["settings", "settings:read"],
  ["health", "status:read"],
] as const;
const root = (org: string) => `/organizations/${encodeURIComponent(org)}`;
function display(value: unknown): string {
  if (value === null || value === undefined || value === "") return "—";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}
function Failure({ error, retry }: { error: unknown; retry: () => void }) {
  const { t } = useTranslation();
  const e = error as ApiError;
  return (
    <div role="alert" className="message error">
      <strong>
        {e?.status === 403
          ? t("denied")
          : e?.status === 401
            ? t("expired")
            : e?.status === 503
              ? t("unavailable")
              : t("error")}
      </strong>
      {e?.requestId && <p>Request ID: {e.requestId}</p>}
      <button onClick={retry}>{t("retry")}</button>
    </div>
  );
}
function SignIn() {
  const { t } = useTranslation();
  return (
    <main className="login">
      <div className="login-card">
        <div className="brand">
          <span className="mark">A</span>
          <strong>AutoSOC</strong>
        </div>
        <span className="tag">{t("laboratory")}</span>
        <h1>{t("subtitle")}</h1>
        <p>AutoSOC Core</p>
        <a className="primary" href="/api/v1/auth/login">
          {t("login")} →
        </a>
      </div>
    </main>
  );
}
function State({
  query,
  children,
}: {
  query: { isPending: boolean; error: unknown; refetch: () => unknown };
  children: React.ReactNode;
}) {
  const { t } = useTranslation();
  if (query.isPending)
    return (
      <div role="status" className="message">
        {t("loading")}
      </div>
    );
  if (query.error)
    return <Failure error={query.error} retry={() => void query.refetch()} />;
  return <>{children}</>;
}
function Value({ value }: { value: unknown }) {
  if (Array.isArray(value))
    return (
      <>
        {value.length
          ? value.map((v, i) => (
              <span className="chip" key={i}>
                {display(v)}
              </span>
            ))
          : "—"}
      </>
    );
  if (value && typeof value === "object")
    return (
      <dl className="subdata">
        {Object.entries(value).map(([k, v]) => (
          <React.Fragment key={k}>
            <dt>{k}</dt>
            <dd>{display(v)}</dd>
          </React.Fragment>
        ))}
      </dl>
    );
  return <>{display(value)}</>;
}
function Detail({ session, kind }: { session: Session; kind: string }) {
  const { id } = useParams();
  const { t } = useTranslation();
  const q = useQuery({
    queryKey: [session.identity_id, session.organization_id, kind, id],
    queryFn: () =>
      api<Row>(
        `${root(session.organization_id)}/${kind}/${encodeURIComponent(id || "")}`,
      ),
    enabled: !!id,
  });
  return (
    <>
      <Link className="back" to={`/${kind}`}>
        ← {t("back")}
      </Link>
      <h1>{t("details")}</h1>
      <State query={q}>
        {q.data && (
          <div className="panel">
            <dl className="detail">
              {Object.entries(q.data).map(([k, v]) => (
                <React.Fragment key={k}>
                  <dt>{k.replaceAll("_", " ")}</dt>
                  <dd>
                    <Value value={v} />
                  </dd>
                </React.Fragment>
              ))}
            </dl>
          </div>
        )}
      </State>
    </>
  );
}
function Collection({ session, kind }: { session: Session; kind: string }) {
  const { t } = useTranslation();
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("");
  const [classification, setClassification] = useState("");
  const [cursor, setCursor] = useState<string | null>(null);
  const [history, setHistory] = useState<(string | null)[]>([]);
  const params = new URLSearchParams({ limit: "25" });
  if (cursor) params.set("cursor", cursor);
  if (filter && kind !== "processing") params.set("q", filter);
  if (classification && kind === "alerts")
    params.set("severity", classification);
  if (classification && kind === "cases") params.set("status", classification);
  const q = useQuery({
    queryKey: [
      session.identity_id,
      session.organization_id,
      kind,
      cursor,
      filter,
      classification,
    ],
    queryFn: () =>
      api<Page>(`${root(session.organization_id)}/${kind}?${params}`),
  });
  return (
    <>
      <div className="pagehead">
        <div>
          <p className="eyebrow">
            {t("operations")} / {t(kind)}
          </p>
          <h1>{t(kind)}</h1>
        </div>
        <button onClick={() => void q.refetch()}>{t("refresh")}</button>
      </div>
      {kind !== "processing" && (
        <form
          className="filters"
          onSubmit={(e) => {
            e.preventDefault();
            setFilter(search);
            setCursor(null);
            setHistory([]);
          }}
        >
          <label htmlFor="search">{t("search")}</label>
          <input
            id="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          {(kind === "alerts" || kind === "cases") && (
            <label>
              {kind === "alerts" ? "Severity / Severidad" : "Status / Estado"}
              <select
                value={classification}
                onChange={(e) => {
                  setClassification(e.target.value);
                  setCursor(null);
                  setHistory([]);
                }}
              >
                <option value="">{t("select")}</option>
                {(kind === "alerts"
                  ? ["INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL"]
                  : ["open", "closed"]
                ).map((value) => (
                  <option key={value} value={value}>
                    {value}
                  </option>
                ))}
              </select>
            </label>
          )}
          <button>{t("filter")}</button>
        </form>
      )}
      <State query={q}>
        {q.data &&
          (q.data.items.length === 0 ? (
            <div className="panel message">{t("empty")}</div>
          ) : (
            <div
              className="panel table-wrap"
              role="region"
              aria-label={t(kind)}
              tabIndex={0}
              onKeyDown={(event) => {
                if (
                  event.target === event.currentTarget &&
                  !event.altKey &&
                  !event.ctrlKey &&
                  !event.metaKey &&
                  !event.shiftKey &&
                  (event.key === "ArrowLeft" || event.key === "ArrowRight")
                ) {
                  event.preventDefault();
                  event.currentTarget.scrollLeft +=
                    event.key === "ArrowRight" ? 40 : -40;
                }
              }}
            >
              <table>
                <thead>
                  <tr>
                    {Object.keys(q.data.items[0])
                      .filter(
                        (k) =>
                          ![
                            "organization_id",
                            "details",
                            "evidence_refs",
                          ].includes(k),
                      )
                      .map((k) => (
                        <th key={k}>{k.replaceAll("_", " ")}</th>
                      ))}
                    <th>{t("details")}</th>
                  </tr>
                </thead>
                <tbody>
                  {q.data.items.map((row) => (
                    <tr key={row.id}>
                      {Object.keys(q.data!.items[0])
                        .filter(
                          (k) =>
                            ![
                              "organization_id",
                              "details",
                              "evidence_refs",
                            ].includes(k),
                        )
                        .map((k) => (
                          <td
                            key={k}
                            className={
                              k === "id" || k.endsWith("_id")
                                ? "identifier"
                                : undefined
                            }
                          >
                            <Value value={row[k]} />
                          </td>
                        ))}
                      <td>
                        {[
                          "alerts",
                          "cases",
                          "users",
                          "services",
                          "audit",
                        ].includes(kind) ? (
                          <Link to={`/${kind}/${row.id}`}>
                            {t("details")} →
                          </Link>
                        ) : (
                          "—"
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ))}
        {q.data && (
          <div className="pagination">
            <span>
              {q.data.total} {t(kind).toLowerCase()}
            </span>
            <div>
              <button
                disabled={!history.length}
                onClick={() => {
                  setCursor(history.at(-1) ?? null);
                  setHistory(history.slice(0, -1));
                }}
              >
                {t("previous")}
              </button>
              <button
                disabled={!q.data.next_cursor}
                onClick={() => {
                  setHistory([...history, cursor]);
                  setCursor(q.data!.next_cursor);
                }}
              >
                {t("next")}
              </button>
            </div>
          </div>
        )}
      </State>
    </>
  );
}
function Overview({ session }: { session: Session }) {
  const { t } = useTranslation();
  const q = useQuery({
    queryKey: [session.identity_id, session.organization_id, "overview"],
    queryFn: () =>
      api<OverviewResponse>(`${root(session.organization_id)}/overview`),
  });
  return (
    <>
      <p className="eyebrow">AUTOSOC CORE / {t("operations")}</p>
      <h1>{t("overview")}</h1>
      <p className="muted">{t("warning")}</p>
      <State query={q}>
        <div className="metrics">
          {(
            [
              ["totalAlerts", "alerts_total"],
              ["critical", "alerts_critical"],
              ["openCases", "cases_open"],
            ] as const
          ).map(([label, key]) => (
            <div className="panel metric" key={key}>
              <span>{t(label)}</span>
              <strong>{q.data?.[key] ?? "—"}</strong>
              <small>
                {q.data?.[key] == null ? t("noData") : t("changed")}
              </small>
            </div>
          ))}
        </div>
      </State>
      <div className="panel info">
        <h2>{t("health")}</h2>
        <p>
          {t("laboratory")} · {t("optional")}: {t("notIntegrated")}
        </p>
        <Link to="/health">{t("details")} →</Link>
      </div>
    </>
  );
}
function Health() {
  const { t } = useTranslation();
  const live = useQuery({
    queryKey: ["live"],
    queryFn: () => api<{ status: string }>("/health/live"),
  });
  const ready = useQuery({
    queryKey: ["ready"],
    queryFn: () => api<{ status: string }>("/health/ready"),
  });
  return (
    <>
      <h1>{t("health")}</h1>
      <div className="metrics">
        {[
          [t("live"), live],
          [t("ready"), ready],
        ].map(([label, q]) => (
          <div className="panel metric" key={String(label)}>
            <span>{String(label)}</span>
            <strong>
              {typeof q === "object" && q && "data" in q
                ? display(q.data?.status)
                : "—"}
            </strong>
            <small>
              {typeof q === "object" && q && "error" in q && q.error
                ? t("unavailable")
                : ""}
            </small>
          </div>
        ))}
        <div className="panel metric">
          <span>Worker / Keycloak</span>
          <strong>—</strong>
          <small>{t("unknown")}</small>
        </div>
        <div className="panel metric">
          <span>Wazuh / Ollama / Telegram</span>
          <strong>—</strong>
          <small>{t("notIntegrated")}</small>
        </div>
      </div>
    </>
  );
}
function Profile({ session }: { session: Session }) {
  const { t } = useTranslation();
  return (
    <>
      <h1>{t("profile")}</h1>
      <div className="panel">
        <dl className="detail">
          {Object.entries(session).map(([k, v]) => (
            <React.Fragment key={k}>
              <dt>{k.replaceAll("_", " ")}</dt>
              <dd>
                <Value value={v} />
              </dd>
            </React.Fragment>
          ))}
        </dl>
      </div>
    </>
  );
}
function Settings({ session }: { session: Session }) {
  const { t } = useTranslation();
  const q = useQuery({
    queryKey: [session.identity_id, "settings"],
    queryFn: () =>
      api<Record<string, unknown>>(`${root(session.organization_id)}/settings`),
  });
  return (
    <>
      <h1>{t("settings")}</h1>
      <State query={q}>
        <div className="panel">
          <dl className="detail">
            {Object.entries(q.data || {}).map(([k, v]) => (
              <React.Fragment key={k}>
                <dt>{k}</dt>
                <dd>{display(v)}</dd>
              </React.Fragment>
            ))}
          </dl>
        </div>
      </State>
    </>
  );
}
function Roles({ session }: { session: Session }) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const roles = useQuery({
    queryKey: [session.identity_id, "roles"],
    queryFn: () =>
      api<{ items: { name: string; permissions: string[] }[] }>(
        `${root(session.organization_id)}/roles`,
      ),
  });
  const [user, setUser] = useState("");
  const [role, setRole] = useState("");
  const [pending, setPending] = useState<"assign" | "revoke" | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [success, setSuccess] = useState(false);
  async function change() {
    try {
      await api(
        `${root(session.organization_id)}/users/${encodeURIComponent(user)}/role`,
        pending === "assign"
          ? {
              method: "PUT",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ role }),
            }
          : { method: "DELETE" },
      );
      setSuccess(true);
      setError(null);
      setPending(null);
      await queryClient.invalidateQueries();
    } catch (e) {
      setSuccess(false);
      setError(e);
      setPending(null);
    }
  }
  return (
    <>
      <h1>{t("roles")}</h1>
      <State query={roles}>
        <div className="cards">
          {roles.data?.items.map((r) => (
            <section className="panel role" key={r.name}>
              <h2>{r.name}</h2>
              <Value value={r.permissions} />
            </section>
          ))}
        </div>
      </State>
      {session.permissions.includes("roles:manage") && (
        <section className="panel form">
          <h2>{t("role")}</h2>
          <label>
            {t("user")} UUID
            <input value={user} onChange={(e) => setUser(e.target.value)} />
          </label>
          <label>
            {t("role")}
            <select value={role} onChange={(e) => setRole(e.target.value)}>
              <option value="">{t("select")}</option>
              {roles.data?.items.map((r) => (
                <option key={r.name}>{r.name}</option>
              ))}
            </select>
          </label>
          <div className="actions">
            <button
              disabled={!user || !role}
              onClick={() => setPending("assign")}
            >
              {t("save")}
            </button>
            <button disabled={!user} onClick={() => setPending("revoke")}>
              {t("revoke")}
            </button>
          </div>
          {success && <p role="status">{t("changed")}</p>}
          {error != null && (
            <Failure error={error} retry={() => setError(null)} />
          )}{" "}
          {pending && (
            <div
              role="alertdialog"
              aria-modal="true"
              aria-label={t("confirm")}
              className="confirm"
            >
              <p>
                {t("confirm")}: {user} /{" "}
                {pending === "assign" ? role : t("revoke")}
              </p>
              <button onClick={() => void change()}>{t("confirm")}</button>
              <button onClick={() => setPending(null)}>{t("cancel")}</button>
            </div>
          )}
        </section>
      )}
    </>
  );
}
export function App() {
  const { t, i18n } = useTranslation();
  const queryClient = useQueryClient();
  const [theme, setTheme] = useState("dark");
  const [expired, setExpired] = useState(false);
  const [logoutError, setLogoutError] = useState<unknown>(null);
  const session = useQuery({
    queryKey: ["session"],
    queryFn: () => api<Session>("/auth/session"),
    retry: false,
  });
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);
  useEffect(() => {
    document.documentElement.lang = i18n.language;
  }, [i18n.language]);
  useEffect(() => {
    const expire = () => {
      queryClient.removeQueries({
        predicate: (q) => q.queryKey[0] !== "session",
      });
      setExpired(true);
    };
    const permissions = () => {
      queryClient.removeQueries({
        predicate: (q) =>
          q.queryKey[0] !== "session" && q.getObserversCount() === 0,
      });
      void queryClient.invalidateQueries({ queryKey: ["session"] });
    };
    window.addEventListener("autosoc:session-expired", expire);
    window.addEventListener("autosoc:permissions-changed", permissions);
    return () => {
      window.removeEventListener("autosoc:session-expired", expire);
      window.removeEventListener("autosoc:permissions-changed", permissions);
    };
  }, [queryClient]);
  useEffect(() => {
    if (session.error)
      queryClient.removeQueries({
        predicate: (q) => q.queryKey[0] !== "session",
      });
  }, [session.error, queryClient]);
  if (expired) return <SignIn />;
  if (session.isPending)
    return (
      <div className="message" role="status">
        {t("loading")}
      </div>
    );
  if (session.error) {
    if ((session.error as ApiError).status === 401) return <SignIn />;
    return (
      <Failure error={session.error} retry={() => void session.refetch()} />
    );
  }
  if (!session.data) return <SignIn />;
  const s = session.data;
  const allowed = (p: string) => s.permissions.includes(p);
  const logout = async () => {
    try {
      await api("/auth/logout", { method: "POST" });
      queryClient.clear();
      window.location.assign("/");
    } catch (error) {
      setLogoutError(error);
    }
  };
  return (
    <div className="shell">
      <aside>
        <Link className="brand" to="/">
          <span className="mark">A</span>
          <strong>AutoSOC</strong>
        </Link>
        <span className="side-label">{t("operations")}</span>
        <nav aria-label={t("operations")}>
          {menus
            .slice(0, 4)
            .filter(([, p]) => allowed(p))
            .map(([name]) => (
              <NavLink
                key={name}
                to={name === "overview" ? "/" : `/${name}`}
                end={name === "overview"}
              >
                {t(name)}
              </NavLink>
            ))}
        </nav>
        <span className="side-label">{t("administration")}</span>
        <nav aria-label={t("administration")}>
          {menus
            .slice(4)
            .filter(([, p]) => allowed(p))
            .map(([name]) => (
              <NavLink key={name} to={`/${name}`}>
                {t(name)}
              </NavLink>
            ))}
        </nav>
        <div className="side-footer">
          <span className="status-dot" /> {t("laboratory")}
        </div>
      </aside>
      <div className="main">
        <header>
          <span className="crumb">AutoSOC / {t("operations")}</span>
          <div className="top-actions">
            <span className="org">
              {t("organization")}: {s.organization_id.slice(0, 8)}
            </span>
            <button
              aria-label={t("language")}
              onClick={() =>
                void i18n.changeLanguage(i18n.language === "es" ? "en" : "es")
              }
            >
              {i18n.language.toUpperCase()}
            </button>
            <button
              aria-label={t("theme")}
              onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
            >
              {theme === "dark" ? "☀" : "☾"}
            </button>
            <Link to="/profile">{s.role || s.identity_type}</Link>
            <button onClick={() => void logout()}>{t("logout")}</button>
          </div>
        </header>
        <main id="content">
          {logoutError != null && (
            <Failure error={logoutError} retry={() => setLogoutError(null)} />
          )}
          <Routes>
            <Route
              path="/"
              element={
                allowed("status:read") ? (
                  <Overview session={s} />
                ) : (
                  <Profile session={s} />
                )
              }
            />
            {menus
              .filter(([name, p]) => name !== "overview" && allowed(p))
              .map(([name]) => (
                <Route
                  key={name}
                  path={`/${name}`}
                  element={
                    name === "health" ? (
                      <Health />
                    ) : name === "settings" ? (
                      <Settings session={s} />
                    ) : name === "roles" ? (
                      <Roles session={s} />
                    ) : (
                      <Collection session={s} kind={name} />
                    )
                  }
                />
              ))}
            {(["alerts", "cases", "users", "services", "audit"] as const)
              .filter((name) => allowed(`${name}:read`))
              .map((name) => (
                <Route
                  key={name}
                  path={`/${name}/:id`}
                  element={<Detail session={s} kind={name} />}
                />
              ))}
            <Route path="/profile" element={<Profile session={s} />} />
            <Route
              path="*"
              element={
                <div className="message" role="alert">
                  {t("denied")}
                </div>
              }
            />
          </Routes>
        </main>
      </div>
    </div>
  );
}
