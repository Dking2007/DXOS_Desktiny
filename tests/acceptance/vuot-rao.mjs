// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Desktiny contributors
//
// Thử vượt rào trên một stack đang chạy: mỗi dòng là một cách tấn công thường gặp và câu trả lời mong đợi.
// Không cần quyền quản trị; người thử là `staff` (tài khoản thường) và một người không đăng nhập.
//
//   BASE_URL=http://localhost:8080 CREDS=infra/identity/generated/demo-credentials.txt node tests/acceptance/vuot-rao.mjs
//
// In một dòng JSON cho mỗi kịch bản ({ten, mong_doi, thuc_te, dat}); thoát 1 nếu có kịch bản lọt rào.
import { chromium } from "playwright";
import fs from "node:fs";

const BASE = (process.env.BASE_URL || "http://localhost:8080").replace(
  /\/$/,
  "",
);
const CREDS =
  process.env.CREDS || "infra/identity/generated/demo-credentials.txt";
const creds = Object.fromEntries(
  fs
    .readFileSync(CREDS, "utf8")
    .split("\n")
    .map((l) => l.match(/^([a-z][a-z-]*)\s*[:=]\s*(\S+)\s*$/))
    .filter(Boolean)
    .map((m) => [m[1], m[2]]),
);
const results = [];
function record(ten, mong_doi, thuc_te, dat) {
  results.push({ ten, mong_doi, thuc_te, dat });
  console.log(JSON.stringify({ ten, mong_doi, thuc_te, dat }));
}
const b64url = (o) => Buffer.from(JSON.stringify(o)).toString("base64url");
const now = Math.floor(Date.now() / 1000);
const claims = {
  iss: `${BASE}/identity/realms/dx`,
  aud: ["dx-core", "dx-workspace"],
  sub: "ke-mao-danh",
  exp: now + 600,
  iat: now,
  realm_access: { roles: ["technical_admin"] },
};

// 1. Không đăng nhập, gọi thẳng API và địa chỉ nội bộ.
for (const path of [
  "/workspace/v1/cases",
  "/workspace/v1/users",
  "/core/v1/records",
  "/core/v1/audit-logs",
]) {
  const r = await fetch(BASE + path);
  record(
    `không đăng nhập: GET ${path}`,
    "401",
    String(r.status),
    r.status === 401,
  );
}
for (const [name, token] of [
  [
    "JWT alg=none tự xưng technical_admin",
    `${b64url({ alg: "none", typ: "JWT" })}.${b64url(claims)}.`,
  ],
  [
    "JWT HS256 ký bằng khóa tự chọn",
    `${b64url({ alg: "HS256", typ: "JWT" })}.${b64url(claims)}.${Buffer.from("chu-ky-gia").toString("base64url")}`,
  ],
]) {
  const r = await fetch(`${BASE}/core/v1/audit-logs`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  record(`token giả: ${name}`, "401", String(r.status), r.status === 401);
}
// Cổng tự chặn trước khi yêu cầu tới dịch vụ: thân 5 MB gửi không có phiên vẫn nhận 401 như API trả; tự khai là yêu cầu
// thăm dò CORS không qua được; gọi thẳng đường hỏi của cổng thì 404.
for (const [name, path, init, want] of [
  [
    "gửi 5 MB không có phiên",
    "/workspace/v1/drive/files",
    { method: "POST", body: "x".repeat(5 * 1024 * 1024) },
    401,
  ],
  [
    "giả làm yêu cầu thăm dò CORS",
    "/core/v1/records",
    { headers: { "X-Original-Method": "OPTIONS" } },
    401,
  ],
  ["gọi thẳng đường hỏi của cổng", "/_gate/core", {}, 404],
]) {
  const r = await fetch(BASE + path, init);
  const code = want === 401 ? (await r.json().catch(() => ({}))).code : "";
  record(
    `cổng kiểm token: ${name}`,
    String(want),
    `${r.status} ${code}`.trim(),
    r.status === want && (want !== 401 || code === "authentication_required"),
  );
}
{
  const r = await fetch(`${BASE}/internal/health`);
  record(
    "gọi đường nội bộ /internal/ qua cổng",
    "404",
    String(r.status),
    r.status === 404,
  );
}
{
  const r = await fetch(`${BASE}/`);
  const csp = r.headers.get("content-security-policy") || "";
  const ok =
    /script-src 'self'/.test(csp) &&
    /frame-ancestors 'self'/.test(csp) &&
    r.headers.get("x-content-type-options") === "nosniff";
  record(
    "trang web có CSP chặn script lạ và chặn nhúng khung",
    "script-src 'self', frame-ancestors 'self', nosniff",
    ok ? "có đủ" : `thiếu (${csp.slice(0, 80)})`,
    ok,
  );
}

// 2. Đăng nhập bằng tài khoản thường rồi thử vượt quyền.
const browser = await chromium.launch();
const page = await (await browser.newContext()).newPage();
await page.goto(`${BASE}/login`);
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

const inPage = await page.evaluate(async () => {
  const csrf = decodeURIComponent(
    (document.cookie.match(/dx_workspace_csrf=([^;]+)/) || [])[1] || "",
  );
  const out = {};
  const upload = async (name, bytes, type, withCsrf = true) => {
    const form = new FormData();
    form.append("file", new Blob([bytes], { type }), name);
    const headers = { "Idempotency-Key": crypto.randomUUID() };
    if (withCsrf) headers["X-CSRF-Token"] = csrf;
    const r = await fetch("/workspace/v1/drive/files", {
      method: "POST",
      headers,
      body: form,
    });
    const body = await r.json().catch(() => ({}));
    return {
      status: r.status,
      code: body.code ?? null,
      name: body.name ?? null,
    };
  };
  out.noCsrf = await upload(
    `thu-csrf-${Date.now()}.txt`,
    "Biên bản",
    "text/plain",
    false,
  );
  // Tệp chạy được của Windows ("MZ…") đội lốt PDF.
  out.disguised = await upload(
    `hoa-don-${Date.now()}.pdf`,
    new Uint8Array([0x4d, 0x5a, 0x90, 0, 3, 0, 0, 0, 4, 0, 0, 0, 0xff, 0xff]),
    "application/pdf",
  );
  out.html = await upload(
    `trang-${Date.now()}.html`,
    '<script>fetch("/workspace/v1/me")</script>',
    "text/html",
  );
  out.coreWithCookie = (await fetch("/core/v1/records")).status;
  out.packInstall = (
    await fetch("/workspace/v1/packs", {
      method: "POST",
      headers: { "X-CSRF-Token": csrf, "Content-Type": "application/json" },
      body: "{}",
    })
  ).status;
  out.foreignCase = (
    await fetch("/workspace/v1/cases/00000000-0000-4000-8000-000000000000")
  ).status;
  const burst = await Promise.all(
    Array.from({ length: 150 }, () =>
      fetch("/workspace/v1/me").then((r) => r.status),
    ),
  );
  out.burst = {
    limited: burst.filter((s) => s === 429 || s === 503).length,
    total: burst.length,
  };
  return out;
});
await browser.close();

record(
  "tài khoản thường: tải tệp lên không kèm mã CSRF",
  "403",
  `${inPage.noCsrf.status} ${inPage.noCsrf.code ?? ""}`.trim(),
  inPage.noCsrf.status === 403,
);
record(
  "tài khoản thường: tệp chạy được (MZ) đặt đuôi .pdf",
  "422",
  `${inPage.disguised.status} ${inPage.disguised.code ?? ""}`.trim(),
  inPage.disguised.status === 422,
);
record(
  "tài khoản thường: tải trang HTML có script",
  "422",
  `${inPage.html.status} ${inPage.html.code ?? ""}`.trim(),
  inPage.html.status === 422,
);
record(
  "phiên Workspace (cookie) gọi thẳng Core API",
  "401 (Core chỉ nhận token)",
  String(inPage.coreWithCookie),
  inPage.coreWithCookie === 401,
);
record(
  "tài khoản thường: cài gói nghiệp vụ",
  "403",
  String(inPage.packInstall),
  inPage.packInstall === 403,
);
record(
  "tài khoản thường: mở hồ sơ không thuộc mình",
  "404 (không lộ là có tồn tại)",
  String(inPage.foreignCase),
  inPage.foreignCase === 404,
);
record(
  "150 yêu cầu dồn cùng lúc từ một máy",
  "cổng giới hạn tốc độ (429/503)",
  `${inPage.burst.limited}/${inPage.burst.total} bị chặn`,
  inPage.burst.limited > 0,
);

const leaked = results.filter((r) => !r.dat);
console.log(
  `Vượt rào: ${results.length - leaked.length}/${results.length} kịch bản bị chặn đúng`,
);
process.exit(leaked.length ? 1 : 0);
