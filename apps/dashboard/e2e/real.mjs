import { chromium } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { createHmac } from "node:crypto";
import {
  mkdtempSync,
  mkdirSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const apiBase = process.env.AUTOSOC_E2E_API_BASE || "https://localhost:58001";
const runtime = process.env.F01_E2E_RUNTIME;
const organization = process.env.F01_E2E_ORG;
const alertId = process.env.F01_E2E_ALERT;
const caseId = process.env.F01_E2E_CASE;
const ca = process.env.F01_E2E_CA;
const secondId = process.env.F01_E2E_USER2;
const foreignOrg = process.env.F01_E2E_FOREIGN_ORG;
const foreignCase = process.env.F01_E2E_FOREIGN_CASE;
if (
  !runtime ||
  !organization ||
  !alertId ||
  !caseId ||
  !ca ||
  !secondId ||
  !foreignOrg ||
  !foreignCase
)
  throw new Error("Missing isolated E2E fixture configuration");

const credentials = JSON.parse(
  readFileSync(join(runtime, "secrets.json"), "utf8"),
);
const mfa = JSON.parse(readFileSync(join(runtime, "mfa.json"), "utf8"));
if (
  !mfa[credentials.username]?.secret ||
  !mfa[credentials.backup_username]?.secret
)
  throw new Error("MFA fixtures have not been enrolled");
// Trust only the generated lab CA in an isolated NSS profile.
const profileHome = mkdtempSync(join(tmpdir(), "autosoc-browser-"));
const nss = join(profileHome, ".pki", "nssdb");
mkdirSync(nss, { recursive: true, mode: 0o700 });
const certutil =
  process.env.F01_E2E_CERTUTIL ||
  join(runtime, "../nss-tools/extracted/usr/bin/certutil");
execFileSync(certutil, ["-N", "-d", "sql:" + nss, "--empty-password"]);
execFileSync(certutil, [
  "-A",
  "-d",
  "sql:" + nss,
  "-n",
  "AutoSOC F01 lab CA",
  "-t",
  "C,,",
  "-i",
  ca,
]);

function decodeBase32(input) {
  const alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";
  let bits = "";
  for (const char of input.toUpperCase().replaceAll("=", "")) {
    const index = alphabet.indexOf(char);
    if (index < 0) throw new Error("Invalid OTP fixture");
    bits += index.toString(2).padStart(5, "0");
  }
  return Buffer.from(
    (bits.match(/.{8}/g) || []).map((part) => parseInt(part, 2)),
  );
}
async function nextOtp(otp) {
  const lastCounter = Number(otp.last_counter ?? -1);
  const nowCounter = Math.floor(Date.now() / 30000);
  if (nowCounter <= lastCounter)
    await new Promise((resolve) =>
      setTimeout(resolve, (lastCounter + 1) * 30000 - Date.now() + 500),
    );
  const counter = Math.floor(Date.now() / 30000);
  const message = Buffer.alloc(8);
  message.writeBigUInt64BE(BigInt(counter));
  const digest = createHmac("sha256", decodeBase32(otp.secret))
    .update(message)
    .digest();
  const offset = digest[digest.length - 1] & 15;
  return String((digest.readUInt32BE(offset) & 0x7fffffff) % 1000000).padStart(
    6,
    "0",
  );
}

const browser = await chromium.launch({
  ...(process.env.F01_E2E_CHROME
    ? { executablePath: process.env.F01_E2E_CHROME }
    : {}),
  headless: true,
  env: { ...process.env, HOME: profileHome },
});
const defaultEvidenceDir = resolve(
  join(dirname(fileURLToPath(import.meta.url)), "../evidence/accessibility"),
);
const evidence = resolve(process.env.F01_E2E_EVIDENCE || defaultEvidenceDir);
mkdirSync(dirname(evidence), { recursive: true });
const screenshotDir = resolve(
  process.env.F01_E2E_SCREENSHOTS ||
    (evidence.endsWith(".json") ? dirname(evidence) : evidence),
);
mkdirSync(screenshotDir, { recursive: true });
const accessibilityChecks = [];
async function checkAxe(page, route, theme = "dark") {
  const result = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  const serious = result.violations.filter((item) =>
    ["serious", "critical"].includes(item.impact),
  );
  const contrast = result.violations.filter(
    (item) => item.id === "color-contrast",
  );
  accessibilityChecks.push({
    route,
    theme,
    violations: result.violations.map(({ id, impact, nodes }) => ({
      id,
      impact,
      nodes: nodes.length,
    })),
    serious_critical: serious.length,
    contrast_violations: contrast.reduce(
      (sum, item) => sum + item.nodes.length,
      0,
    ),
  });
  if (serious.length || contrast.length)
    throw new Error(
      `Axe ${route} (${theme}): ` +
        [...new Set([...serious, ...contrast].map((item) => item.id))].join(
          ", ",
        ),
    );
}
async function capture(page, filename) {
  // Only synthetic IDs occur here. Remove them from screenshots to avoid
  // spreading identifiers; no login form, token or cookie is ever captured.
  await page.evaluate(() => {
    const organizationLabel = document.querySelector(".org");
    if (organizationLabel)
      organizationLabel.textContent = "Organización: [synthetic-id]";
    const walker = document.createTreeWalker(
      document.body,
      NodeFilter.SHOW_TEXT,
    );
    while (walker.nextNode()) {
      const node = walker.currentNode;
      node.textContent = node.textContent.replace(
        /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/gi,
        "[synthetic-id]",
      );
    }
  });
  await page.screenshot({
    path: join(screenshotDir, filename),
    fullPage: true,
  });
}
async function login(page, username, password) {
  await page.goto(apiBase + "/");
  await page.getByRole("link", { name: /Iniciar sesión|Sign in/i }).click();
  await page.locator("#username").fill(username);
  await page.locator("#password").fill(password);
  await page.locator("#kc-login").click();
  await page.locator("#otp").fill(await nextOtp(mfa[username]));
  await page.locator("#kc-login").click();
  await page.waitForURL(apiBase + "/", { timeout: 30000 });
}
async function send(page, path, method = "GET", body = null) {
  return page.evaluate(
    async ({ path, method, body }) => {
      const token = document.cookie
        .split("; ")
        .find((x) => x.startsWith("__Host-autosoc_csrf="))
        ?.split("=")[1];
      const headers = {};
      if (method !== "GET" && token)
        headers["X-CSRF-Token"] = decodeURIComponent(token);
      if (body !== null) headers["Content-Type"] = "application/json";
      return (
        await fetch("/api/v1" + path, {
          method,
          headers,
          ...(body === null ? {} : { body: JSON.stringify(body) }),
        })
      ).status;
    },
    { path, method, body },
  );
}
try {
  const context = await browser.newContext({
    viewport: { width: 1440, height: 900 },
  });
  const page = await context.newPage();
  await page.goto(apiBase + "/");
  // The session probe is asynchronous; wait until the unauthenticated state
  // has rendered before checking the first keyboard stop.
  const signIn = page.getByRole("link", { name: /Iniciar sesión|Sign in/i });
  await signIn.waitFor();
  await page.keyboard.press("Tab");
  assert.equal(
    await signIn.evaluate((element) => document.activeElement === element),
    true,
  );
  await checkAxe(page, "/login", "dark");
  await capture(page, "01-login.png");
  await page.setViewportSize({ width: 320, height: 740 });
  const anonymous320 = await page.evaluate(() => ({
    viewport: document.documentElement.clientWidth,
    document: document.documentElement.scrollWidth,
    body: document.body.scrollWidth,
  }));
  assert.ok(
    anonymous320.document <= anonymous320.viewport &&
      anonymous320.body <= anonymous320.viewport,
    `320px anonymous login view overflows: ${JSON.stringify(anonymous320)}`,
  );
  await checkAxe(page, "/login", "dark-320px");
  await capture(page, "01-login-320px.png");
  await page.setViewportSize({ width: 1440, height: 900 });
  await login(page, credentials.username, credentials.password);
  await page
    .getByRole("heading", { name: /Vista general|Overview/i })
    .waitFor();
  await checkAxe(page, "/", "dark");
  await capture(page, "02-overview.png");
  const focusable = page.locator("a[href], button:not(:disabled)").first();
  await page.keyboard.press("Tab");
  assert.equal(
    await focusable.evaluate((element) => document.activeElement === element),
    true,
    "Tab reaches the first dashboard navigation action",
  );
  assert.ok(
    Number.parseFloat(
      await focusable.evaluate(
        (element) => getComputedStyle(element).outlineWidth,
      ),
    ) >= 2,
    "keyboard focus indicator is visible",
  );
  const themeButton = page.getByRole("button", { name: /Tema|Theme/i });
  const mainRoutes = [
    ["/", /Vista general|Overview/i],
    ["/alerts", /Alertas|Alerts/i],
    ["/alerts/" + alertId, /Detalle|Details/i],
    ["/cases", /Casos|Cases/i],
    ["/cases/" + caseId, /Detalle|Details/i],
    ["/processing", /Procesamiento|Processing/i],
    ["/roles", /Roles y permisos|Roles and permissions/i],
    ["/health", /Salud del sistema|System health/i],
    ["/users", /Identidades|Users/i],
    ["/services", /Servicios|Services/i],
    ["/settings", /Configuración|Settings/i],
    ["/profile", /Perfil|Profile/i],
  ];
  for (const [route, heading] of mainRoutes) {
    await page.goto(apiBase + route);
    await page.getByRole("heading", { name: heading }).waitFor();
    await page.waitForTimeout(100);
    await checkAxe(page, route, "dark");
    if (route === "/") {
      await themeButton.click();
      await checkAxe(page, route, "light");
      await themeButton.click();
    }
  }
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(apiBase + "/");
  await page
    .getByRole("heading", { name: /Vista general|Overview/i })
    .waitFor();
  const mobileLayout = await page.evaluate(() => ({
    viewport: document.documentElement.clientWidth,
    page: document.documentElement.scrollWidth,
  }));
  assert.ok(
    mobileLayout.page <= mobileLayout.viewport,
    `mobile layout overflows: ${JSON.stringify(mobileLayout)}`,
  );
  await page.goto(apiBase + "/alerts");
  await page.getByRole("heading", { name: /Alertas|Alerts/i }).waitFor();
  await page.locator("tbody tr").first().waitFor();
  const mobileAlertsLayout = await page.evaluate(() => ({
    viewport: document.documentElement.clientWidth,
    page: document.documentElement.scrollWidth,
  }));
  assert.ok(
    mobileAlertsLayout.page <= mobileAlertsLayout.viewport,
    `mobile alerts layout overflows: ${JSON.stringify(mobileAlertsLayout)}`,
  );
  // WCAG reflow is evaluated at the 320 CSS px minimum. Check every primary
  // authenticated view, including detail pages, instead of only the landing
  // page. Data tables may scroll within their own keyboard-accessible region;
  // navigation labels must wrap without horizontal clipping.
  await page.setViewportSize({ width: 320, height: 740 });
  const responsive320 = [];
  for (const [route, heading] of mainRoutes) {
    await page.goto(apiBase + route);
    await page.getByRole("heading", { name: heading }).waitFor();
    await page.waitForTimeout(100);
    const layout = await page.evaluate(() => ({
      viewport: document.documentElement.clientWidth,
      document: document.documentElement.scrollWidth,
      body: document.body.scrollWidth,
      main: document.querySelector("main#content")?.scrollWidth ?? null,
      tables: [...document.querySelectorAll("table")].map((table) => ({
        client: table.parentElement?.clientWidth ?? table.clientWidth,
        scroll: table.parentElement?.scrollWidth ?? table.scrollWidth,
      })),
      navigation: [...document.querySelectorAll("aside nav")].map((nav) => ({
        label: nav.getAttribute("aria-label"),
        client: nav.clientWidth,
        scroll: nav.scrollWidth,
        links: [...nav.querySelectorAll("a")].map((link) => ({
          text: link.textContent?.trim() ?? "",
          client: link.clientWidth,
          scroll: link.scrollWidth,
          left: link.getBoundingClientRect().left,
          right: link.getBoundingClientRect().right,
        })),
      })),
      roleCards: [...document.querySelectorAll(".role")].map((card) => ({
        client: card.clientWidth,
        scroll: card.scrollWidth,
      })),
    }));
    assert.ok(
      layout.document <= layout.viewport && layout.body <= layout.viewport,
      `320px document overflows on ${route}: ${JSON.stringify(layout)}`,
    );
    assert.ok(
      layout.navigation.length > 0 &&
        layout.navigation.every(
          (nav) =>
            nav.scroll <= nav.client &&
            nav.links.every(
              (link) =>
                link.scroll <= link.client &&
                link.left >= 0 &&
                link.right <= layout.viewport,
            ),
        ),
      `320px navigation labels are clipped or horizontally scrollable on ${route}: ${JSON.stringify(layout.navigation)}`,
    );
    if (route === "/roles") {
      assert.ok(
        layout.roleCards.length > 0,
        "role permission matrix is rendered",
      );
      assert.ok(
        layout.roleCards.every((card) => card.scroll <= card.client),
        `role and permission cards overflow at 320px: ${JSON.stringify(layout.roleCards)}`,
      );
    }
    await checkAxe(page, route, "dark-320px");
    responsive320.push({ route, ...layout });
    if (route === "/processing") await capture(page, "07-processing-320px.png");
  }
  await page.goto(apiBase + "/processing");
  await page
    .getByRole("heading", { name: /Procesamiento|Processing/i })
    .waitFor();
  await page.locator(".table-wrap").waitFor();
  let tableRegionByKeyboard = false;
  let tableScrollByKeyboard = null;
  for (let tab = 0; tab < 40; tab += 1) {
    await page.keyboard.press("Tab");
    const focused = await page.evaluate(() => {
      const element = document.activeElement;
      return {
        tableRegion: element?.classList.contains("table-wrap") ?? false,
        role: element?.getAttribute("role"),
        label: element?.getAttribute("aria-label"),
        outlineWidth: Number.parseFloat(getComputedStyle(element).outlineWidth),
      };
    });
    if (focused.tableRegion) {
      assert.equal(focused.role, "region");
      assert.ok(focused.label, "scrolling data table has an accessible name");
      assert.ok(
        focused.outlineWidth >= 2,
        "scrollable data table has a visible keyboard focus indicator",
      );
      const before = await page.locator(".table-wrap").evaluate((element) => ({
        left: element.scrollLeft,
        max: element.scrollWidth - element.clientWidth,
      }));
      assert.ok(
        before.max > 0,
        "processing table has horizontal overflow to scroll",
      );
      for (let arrow = 0; arrow < 5; arrow += 1)
        await page.keyboard.press("ArrowRight");
      const afterRight = await page
        .locator(".table-wrap")
        .evaluate((element) => element.scrollLeft);
      assert.ok(
        afterRight > before.left,
        `keyboard ArrowRight scrolls the 320px data region (${before.left} -> ${afterRight})`,
      );
      await page.keyboard.press("ArrowLeft");
      const afterLeft = await page
        .locator(".table-wrap")
        .evaluate((element) => element.scrollLeft);
      assert.ok(
        afterLeft < afterRight,
        `keyboard ArrowLeft scrolls back within the 320px data region (${afterRight} -> ${afterLeft})`,
      );
      tableScrollByKeyboard = {
        before: before.left,
        afterRight,
        afterLeft,
        max: before.max,
      };
      tableRegionByKeyboard = true;
      break;
    }
  }
  assert.equal(
    tableRegionByKeyboard,
    true,
    "processing data table is reachable via keyboard at 320px",
  );
  // Exercise keyboard navigation at the narrow viewport: the Cases link must
  // be reachable in tab order, show its focus indicator, and activate with
  // Enter. This catches mobile nav clipping that mouse-only checks miss.
  await page.goto(apiBase + "/");
  await page
    .getByRole("heading", { name: /Vista general|Overview/i })
    .waitFor();
  let reachedCasesByKeyboard = false;
  for (let tab = 0; tab < 40; tab += 1) {
    await page.keyboard.press("Tab");
    const focused = await page.evaluate(() => {
      const element = document.activeElement;
      return {
        label: element?.textContent?.trim() ?? "",
        isLink: element?.matches("a[href]") ?? false,
        outlineWidth: Number.parseFloat(getComputedStyle(element).outlineWidth),
        visible: Boolean(
          element?.getBoundingClientRect().width &&
            element.getBoundingClientRect().height,
        ),
      };
    });
    if (focused.isLink && /Casos|Cases/i.test(focused.label)) {
      assert.ok(focused.visible, "Cases navigation link is visible at 320px");
      assert.ok(
        focused.outlineWidth >= 2,
        "Cases navigation link has a visible keyboard focus indicator",
      );
      await page.keyboard.press("Enter");
      await page.getByRole("heading", { name: /Casos|Cases/i }).waitFor();
      reachedCasesByKeyboard = true;
      break;
    }
  }
  assert.equal(
    reachedCasesByKeyboard,
    true,
    "Cases view is reachable and activatable from the keyboard at 320px",
  );
  await page.goto(apiBase + "/");
  await page
    .getByRole("heading", { name: /Vista general|Overview/i })
    .waitFor();
  await page.emulateMedia({ reducedMotion: "reduce" });
  const reducedMotion = await page.evaluate(() => {
    const style = getComputedStyle(document.querySelector("button"));
    const milliseconds = (value) => {
      const duration = Number.parseFloat(value);
      return value.trim().endsWith("ms") ? duration : duration * 1000;
    };
    return {
      preference: matchMedia("(prefers-reduced-motion: reduce)").matches,
      transitionDuration: style.transitionDuration.split(",").map(milliseconds),
      animationDuration: style.animationDuration.split(",").map(milliseconds),
    };
  });
  assert.equal(reducedMotion.preference, true);
  assert.ok(
    [
      ...reducedMotion.transitionDuration,
      ...reducedMotion.animationDuration,
    ].every((value) => value <= 0.02),
    "reduced motion limits button animation and transition to 0.02 ms",
  );
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.getByRole("link", { name: /Alertas|Alerts/i }).click();
  await page.locator("tbody tr").first().waitFor();
  const nextPage = page.getByRole("button", { name: /Siguiente|Next/i });
  assert.equal(
    await nextPage.isEnabled(),
    true,
    "alerts fixture has a next cursor",
  );
  const firstPageRow = await page.locator("tbody tr").first().innerText();
  await nextPage.click();
  await page.waitForTimeout(100);
  const secondPageRow = await page.locator("tbody tr").first().innerText();
  assert.notEqual(
    secondPageRow,
    firstPageRow,
    "next cursor changes page contents",
  );
  await page.getByRole("button", { name: /Anterior|Previous/i }).click();
  await page.waitForTimeout(100);
  assert.equal(
    await page.locator("tbody tr").first().innerText(),
    firstPageRow,
    "previous cursor returns to the first page",
  );
  let alertPageCount = 1;
  while (!(await page.getByText(alertId, { exact: true }).count())) {
    const next = page.getByRole("button", { name: /Siguiente|Next/i });
    if (!(await next.isEnabled())) break;
    await next.click();
    alertPageCount += 1;
    await page.locator("tbody tr").first().waitFor();
  }
  assert.ok(
    await page.getByText(alertId, { exact: true }).count(),
    "target alert is found by following pagination cursors",
  );
  await page
    .getByText("<img src=x onerror=alert(1)>", { exact: true })
    .waitFor();
  assert.equal(await page.locator("img").count(), 0);
  await capture(page, "03-alerts.png");
  await page.goto(apiBase + "/alerts/" + alertId);
  await page.getByText("CRITICAL", { exact: true }).first().waitFor();
  await capture(page, "04-alert-detail.png");
  async function waitForCaseInCollection() {
    await page.locator("tbody tr").first().waitFor();
    const target = page.getByText(caseId, { exact: true });
    if (!(await target.count())) {
      await page.getByRole("button", { name: /Siguiente|Next/i }).click();
    }
    await target.waitFor();
  }
  await page.goto(apiBase + "/cases");
  await waitForCaseInCollection();
  await capture(page, "05-cases.png");
  await page.goto(apiBase + "/cases/" + caseId);
  await page.getByText(caseId, { exact: true }).waitFor();
  await page.getByText("processed", { exact: true }).waitFor();
  await capture(page, "06-case-detail.png");
  await page.goto(apiBase + "/processing");
  await waitForCaseInCollection();
  await capture(page, "07-processing.png");
  await page.goto(apiBase + "/roles");
  await page
    .getByRole("heading", { name: /Roles y permisos|Roles and permissions/i })
    .waitFor();
  await capture(page, "08-roles.png");
  await page.goto(apiBase + "/health");
  await page
    .getByRole("heading", { name: /Salud del sistema|System health/i })
    .waitFor();
  await capture(page, "09-health.png");
  for (const [path, heading, screenshot] of [
    ["/users", /Identidades|Users/i, "10-users.png"],
    ["/services", /Servicios|Services/i, "11-services.png"],
    ["/settings", /Configuración|Settings/i, "13-settings.png"],
    ["/profile", /Perfil|Profile/i, "14-profile.png"],
  ]) {
    await page.goto(apiBase + path);
    await page.getByRole("heading", { name: heading }).waitFor();
    await capture(page, screenshot);
  }

  const secondContext = await browser.newContext({
    viewport: { width: 1440, height: 900 },
  });
  const second = await secondContext.newPage();
  await login(second, credentials.backup_username, credentials.backup_password);
  await second.goto(apiBase + "/audit");
  await second
    .getByRole("alert")
    .getByText(/Acceso denegado|Access denied/i)
    .waitFor();
  await capture(second, "12-audit-denied.png");
  assert.equal(
    await send(
      second,
      "/organizations/" + foreignOrg + "/cases/" + foreignCase,
    ),
    404,
  );
  assert.equal(
    await send(
      second,
      "/organizations/" + organization + "/users/" + secondId + "/role",
      "PUT",
      { role: "Administrator" },
    ),
    403,
  );
  assert.equal(
    await send(
      page,
      "/organizations/" + organization + "/users/" + secondId + "/role",
      "PUT",
      {
        role: "Auditor",
      },
    ),
    200,
  );
  await second.goto(apiBase + "/audit");
  await second.getByRole("heading", { name: /Auditoría|Audit/i }).waitFor();
  await second.locator("tbody tr").first().waitFor();
  await checkAxe(second, "/audit", "dark");
  await capture(second, "13-audit-authorized.png");
  assert.ok(
    await second.locator("tbody tr").count(),
    "authorized auditor sees audit records",
  );
  await second.locator("tbody tr").first().getByRole("link").click();
  await second.getByRole("heading", { name: /Detalle|Details/i }).waitFor();
  assert.equal(
    await send(
      page,
      "/organizations/" + organization + "/users/" + secondId + "/role",
      "DELETE",
    ),
    200,
  );
  assert.equal(
    await send(second, "/organizations/" + organization + "/audit"),
    403,
  );
  await secondContext.close();
  assert.equal(
    await send(
      page,
      "/organizations/" + organization + "/users/" + secondId + "/role",
      "PUT",
      {
        role: "SOC Analyst",
      },
    ),
    200,
  );
  await page.getByRole("button", { name: /Cerrar sesión|Log out/i }).click();
  await page.getByRole("link", { name: /Iniciar sesión|Sign in/i }).waitFor();
  await context.close();
  console.log(
    JSON.stringify({
      browser: "chrome",
      https_ca: "verified",
      mfa: "passed",
      alert: "visible",
      case: "processed",
      untrusted_text: "escaped",
      direct_route: "denied",
      foreign_organization: "denied",
      privilege_escalation: "denied",
      role_revocation: "effective",
      accessibility_wcag_a_aa_serious_critical: 0,
      accessibility_routes_scanned: accessibilityChecks.length,
      keyboard_focus: "visible",
      responsive_390px: mobileLayout,
      responsive_alerts_390px: mobileAlertsLayout,
      responsive_login_320px: anonymous320,
      responsive_320px: responsive320,
      table_region_keyboard_320px: "reachable_with_visible_focus",
      table_scroll_keyboard_320px: tableScrollByKeyboard,
      keyboard_navigation_320px: "cases_link_focused_and_activated",
      reduced_motion: reducedMotion,
      pagination: "next_and_previous_passed",
      target_alert_page: alertPageCount,
      auditor_ui: "authorized_and_denied_roles_passed",
      browser_version: browser.version(),
      browser_executable:
        process.env.F01_E2E_CHROME || "playwright bundled chromium",
      logout: "passed",
    }),
  );
  writeFileSync(
    evidence.endsWith(".json")
      ? evidence
      : join(evidence, "F01-C_ACCESSIBILITY.json"),
    JSON.stringify(
      {
        date: new Date().toISOString().slice(0, 10),
        browser_requested:
          process.env.F01_E2E_CHROME || "playwright bundled chromium",
        browser_actual: browser.version(),
        axe_standard: ["WCAG 2.0 A/AA", "WCAG 2.1 A/AA"],
        routes: accessibilityChecks,
        keyboard_focus: "visible",
        contrast: "axe color-contrast included in WCAG A/AA scan",
        responsive_390px: mobileLayout,
        responsive_alerts_390px: mobileAlertsLayout,
        responsive_login_320px: anonymous320,
        responsive_320px: responsive320,
        table_region_keyboard_320px: "reachable_with_visible_focus",
        table_scroll_keyboard_320px: tableScrollByKeyboard,
        keyboard_navigation_320px: "cases_link_focused_and_activated",
        reduced_motion: reducedMotion,
        pagination: "next_and_previous_passed",
        target_alert_page: alertPageCount,
        auditor_ui: "authorized_and_denied_roles_passed",
      },
      null,
      2,
    ) + "\n",
  );
} finally {
  await browser.close();
  rmSync(profileHome, { recursive: true, force: true });
}
