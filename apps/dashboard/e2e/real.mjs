import { chromium } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { createHmac } from "node:crypto";
import { mkdtempSync, mkdirSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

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
const screenshots = resolve(
  dirname(fileURLToPath(import.meta.url)),
  "../../../docs/phases/F01/evidence/screenshots",
);
mkdirSync(screenshots, { recursive: true });

// Trust only the generated lab CA in an isolated NSS profile.
const profileHome = mkdtempSync(join(tmpdir(), "autosoc-browser-"));
const nss = join(profileHome, ".pki", "nssdb");
mkdirSync(nss, { recursive: true, mode: 0o700 });
const certutil = join(runtime, "../nss-tools/extracted/usr/bin/certutil");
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
  executablePath: "/usr/bin/google-chrome",
  headless: true,
  env: { ...process.env, HOME: profileHome },
});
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
  await page.screenshot({ path: join(screenshots, filename), fullPage: true });
}
async function login(page, username, password) {
  await page.goto("https://localhost:58001/");
  await page.getByRole("link", { name: /Iniciar sesión|Sign in/i }).click();
  await page.locator("#username").fill(username);
  await page.locator("#password").fill(password);
  await page.locator("#kc-login").click();
  await page.locator("#otp").fill(await nextOtp(mfa[username]));
  await page.locator("#kc-login").click();
  await page.waitForURL("https://localhost:58001/", { timeout: 30000 });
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
  await page.goto("https://localhost:58001/");
  // The session probe is asynchronous; wait until the unauthenticated state
  // has rendered before checking the first keyboard stop.
  const signIn = page.getByRole("link", { name: /Iniciar sesión|Sign in/i });
  await signIn.waitFor();
  await page.keyboard.press("Tab");
  assert.equal(
    await signIn.evaluate((element) => document.activeElement === element),
    true,
  );
  await capture(page, "01-login.png");
  await login(page, credentials.username, credentials.password);
  await page
    .getByRole("heading", { name: /Vista general|Overview/i })
    .waitFor();
  const accessibility = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  const severeAccessibility = accessibility.violations.filter((item) =>
    ["serious", "critical"].includes(item.impact),
  );
  if (severeAccessibility.length)
    throw new Error(
      "Accessibility violations: " +
        severeAccessibility.map((item) => item.id).join(", "),
    );
  await capture(page, "02-overview.png");
  await page.getByRole("link", { name: /Alertas|Alerts/i }).click();
  await page.getByText(alertId, { exact: true }).waitFor();
  await page
    .getByText("<img src=x onerror=alert(1)>", { exact: true })
    .waitFor();
  assert.equal(await page.locator("img").count(), 0);
  await capture(page, "03-alerts.png");
  await page.goto("https://localhost:58001/alerts/" + alertId);
  await page.getByText("CRITICAL", { exact: true }).first().waitFor();
  await capture(page, "04-alert-detail.png");
  await page.goto("https://localhost:58001/cases");
  await page.getByText(caseId, { exact: true }).waitFor();
  await capture(page, "05-cases.png");
  await page.goto("https://localhost:58001/cases/" + caseId);
  await page.getByText(caseId, { exact: true }).waitFor();
  await page.getByText("processed", { exact: true }).waitFor();
  await capture(page, "06-case-detail.png");
  await page.goto("https://localhost:58001/processing");
  await page.getByText(caseId, { exact: true }).waitFor();
  await capture(page, "07-processing.png");
  await page.goto("https://localhost:58001/roles");
  await page
    .getByRole("heading", { name: /Roles y permisos|Roles and permissions/i })
    .waitFor();
  await capture(page, "08-roles.png");
  await page.goto("https://localhost:58001/health");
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
    await page.goto("https://localhost:58001" + path);
    await page.getByRole("heading", { name: heading }).waitFor();
    await capture(page, screenshot);
  }

  const secondContext = await browser.newContext({
    viewport: { width: 1440, height: 900 },
  });
  const second = await secondContext.newPage();
  await login(second, credentials.backup_username, credentials.backup_password);
  await second.goto("https://localhost:58001/audit");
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
      "DELETE",
    ),
    200,
  );
  assert.equal(
    await send(second, "/organizations/" + organization + "/cases"),
    403,
  );
  await secondContext.close();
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
      logout: "passed",
    }),
  );
} finally {
  await browser.close();
  rmSync(profileHome, { recursive: true, force: true });
}
