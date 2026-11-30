// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Desktiny contributors
//
// Khả năng truy cập (WCAG 2.1 mức A và AA) của các trang chính, đo bằng axe-core trên stack đang chạy.
// Đăng nhập bằng `staff` (trang đăng nhập đo trước khi đăng nhập). Thoát 1 nếu có lỗi mức nghiêm trọng hoặc cao
// (critical, serious); lỗi mức vừa và nhẹ được liệt kê để sửa dần.
//
//   npm install --prefix /tmp/axe axe-core@4.14.0       # công cụ đo, không phải phụ thuộc của dự án (#13)
//   AXE_SOURCE=/tmp/axe/node_modules/axe-core/axe.min.js BASE_URL=http://localhost:8080 CREDS=infra/identity/generated/demo-credentials.txt node tests/acceptance/tiep-can.mjs
import { chromium } from "playwright";
import fs from "node:fs";

const BASE = (process.env.BASE_URL || "http://localhost:8080").replace(
  /\/$/,
  "",
);
const CREDS =
  process.env.CREDS || "infra/identity/generated/demo-credentials.txt";
const OUT = process.env.OUT || "test-results/tiep-can";
const AXE = fs.readFileSync(
  process.env.AXE_SOURCE || "node_modules/axe-core/axe.min.js",
  "utf8",
);
const TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"];
const PAGES = [
  "/home",
  "/cases",
  "/approvals",
  "/tasks",
  "/drive",
  "/reports",
  "/chat",
  "/feed",
  "/processes",
  "/preferences",
];
const creds = Object.fromEntries(
  fs
    .readFileSync(CREDS, "utf8")
    .split("\n")
    .map((l) => l.match(/^([a-z][a-z-]*)\s*[:=]\s*(\S+)\s*$/))
    .filter(Boolean)
    .map((m) => [m[1], m[2]]),
);
fs.mkdirSync(OUT, { recursive: true });

const browser = await chromium.launch();
const context = await browser.newContext({
  viewport: { width: 1366, height: 900 },
  locale: "vi-VN",
});
const page = await context.newPage();
const report = [];
async function audit(path) {
  await page.waitForLoadState("networkidle").catch(() => {});
  await page.waitForTimeout(800);
  // page.evaluate runs through the debugging protocol, so the pages' own CSP (script-src 'self') does not block axe.
  await page.evaluate(AXE);
  const result = await page.evaluate(
    (tags) =>
      window.axe.run(document, { runOnly: { type: "tag", values: tags } }),
    TAGS,
  );
  const rows = result.violations.map((v) => ({
    id: v.id,
    impact: v.impact,
    help: v.help,
    nodes: v.nodes.length,
    targets: v.nodes.slice(0, 6).map((n) => n.target.join(" ")),
  }));
  report.push({ path, passes: result.passes.length, violations: rows });
  const blocking = rows.filter(
    (r) => r.impact === "critical" || r.impact === "serious",
  );
  console.log(
    `${blocking.length ? "LỖI" : "ĐẠT"}  ${path}: ${result.passes.length} quy tắc đạt, ${rows.length} vi phạm (${blocking.length} nghiêm trọng/cao)`,
  );
  for (const r of rows)
    console.log(
      `      [${r.impact}] ${r.id} ×${r.nodes}: ${r.help} — ${r.targets.join(" | ")}`,
    );
}

await page.goto(`${BASE}/login`);
await audit("/login");
await page
  .getByRole("button", { name: /Đăng nhập/ })
  .first()
  .click();
await page.waitForSelector("#username", { timeout: 60000 });
await page.fill("#username", "staff");
await page.fill("#password", creds.staff);
await page.click("#kc-login");
await page.waitForURL(
  (u) => u.toString().startsWith(BASE) && !u.toString().includes("/identity/"),
  { timeout: 60000 },
);
for (const path of PAGES) {
  await page.goto(BASE + path);
  await audit(path);
}
await browser.close();
fs.writeFileSync(`${OUT}/tiep-can.json`, JSON.stringify(report, null, 2));
const blocking = report.flatMap((p) =>
  p.violations.filter((v) => v.impact === "critical" || v.impact === "serious"),
);
console.log(
  `Tiếp cận: ${report.length} trang, ${blocking.length} loại lỗi nghiêm trọng/cao`,
);
process.exit(blocking.length ? 1 : 0);
