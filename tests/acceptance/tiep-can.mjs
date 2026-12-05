// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Desktiny contributors
//
// Khả năng truy cập (WCAG 2.1 mức A và AA) đo bằng axe-core trên stack đang chạy: trang đăng nhập, 10 trang danh sách,
// chi tiết hồ sơ và công việc, sơ đồ phóng to, hộp thoại tạo hồ sơ, bảng lệnh (người dùng `staff`) và 5 tab console
// kỹ thuật (`technical-admin`). Thoát 1 nếu có lỗi mức nghiêm trọng hoặc cao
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
let page = await context.newPage();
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
// Chế độ tối (giao diện mặc định "theo thiết bị"): cùng các trang, để màu chữ trên nền màu được đo cả hai phía.
await page.emulateMedia({ colorScheme: "dark" });
for (const path of PAGES) {
  await page.goto(BASE + path);
  await audit(`${path} (tối)`);
}
// Kiểu xem thứ hai của Hồ sơ và Công việc, không hiện ra nếu người dùng chưa chọn. Trả về mặc định khi đo xong.
await page.evaluate(() => {
  localStorage.setItem("dx-cases-view", "table");
  localStorage.setItem("dx-tasks-view", "list");
});
for (const path of ["/cases", "/tasks"]) {
  await page.goto(BASE + path);
  await audit(`${path} › dạng bảng (tối)`);
}
await page.emulateMedia({ colorScheme: "light" });
for (const path of ["/cases", "/tasks"]) {
  await page.goto(BASE + path);
  await audit(`${path} › dạng bảng`);
}
await page.evaluate(() => {
  localStorage.removeItem("dx-cases-view");
  localStorage.removeItem("dx-tasks-view");
});

// Trang chi tiết: lấy hồ sơ và công việc đầu tiên mà `staff` thấy.
const firstId = (url) =>
  page.evaluate(
    async (u) => ((await (await fetch(u)).json()).items ?? [])[0]?.id ?? null,
    url,
  );
const caseId = await firstId("/workspace/v1/cases?limit=1");
if (caseId) {
  await page.goto(`${BASE}/cases/${caseId}`);
  await audit("/cases/:id");
  await page.goto(`${BASE}/cases/${caseId}?tab=history`);
  await audit("/cases/:id?tab=history");
}
const taskId = await firstId("/workspace/v1/tasks?limit=1");
if (taskId) {
  await page.goto(`${BASE}/tasks/${taskId}`);
  await audit("/tasks/:id");
  const enlarge = page.getByRole("button", { name: /Phóng to sơ đồ/ }).first();
  if (await enlarge.isVisible().catch(() => false)) {
    await enlarge.click();
    await page.locator("dialog[open]").first().waitFor();
    await audit("/tasks/:id › sơ đồ phóng to");
    await page.keyboard.press("Escape");
  }
}

// Hộp thoại: tạo hồ sơ, bảng lệnh (Ctrl K).
await page.goto(`${BASE}/cases`);
await page.waitForLoadState("networkidle").catch(() => {});
await page.getByRole("button", { name: "Tạo hồ sơ" }).first().click();
await page.locator("dialog[open]").first().waitFor();
await audit("/cases › hộp thoại Tạo hồ sơ");
await page.keyboard.press("Escape");
await page.keyboard.press("Control+k");
await page.waitForTimeout(500);
await audit("bảng lệnh Ctrl K");
await page.keyboard.press("Escape");

// Console kỹ thuật của Core, đăng nhập technical-admin trong một phiên riêng.
if (creds["technical-admin"]) {
  const admin = await (
    await browser.newContext({
      viewport: { width: 1366, height: 900 },
      locale: "vi-VN",
    })
  ).newPage();
  const current = page;
  await admin.goto(`${BASE}/console/`);
  await admin.getByRole("link", { name: /Đăng nhập/ }).click();
  await admin.waitForSelector("#username", { timeout: 60000 });
  await admin.fill("#username", "technical-admin");
  await admin.fill("#password", creds["technical-admin"]);
  await admin.click("#kc-login");
  await admin.waitForURL((u) => u.toString().startsWith(`${BASE}/console`), {
    timeout: 60000,
  });
  for (const tab of [
    "Schema & bản ghi",
    "Workflow",
    "Lượt thực thi",
    "Nhật ký hệ thống",
    "Phả hệ & chất lượng",
  ]) {
    await admin
      .getByRole("navigation", { name: "Core console" })
      .getByRole("button", { name: tab })
      .click();
    page = admin;
    await audit(`/console/ › ${tab}`);
  }
  page = current;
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
