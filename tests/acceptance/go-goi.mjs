// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Desktiny contributors
//
// Removes the pack in use through the browser and checks what is left: the default look is back, no process of the
// pack can be started, and dossiers filed under it still open. scripts/thu_doi_goi.sh runs it before installing
// another pack on the same stack.
//
//   BASE_URL=http://localhost:8080 CREDS=infra/identity/generated/demo-credentials.txt OUT=… node tests/acceptance/go-goi.mjs
import { chromium } from 'playwright'
import fs from 'node:fs'
import path from 'node:path'

const BASE = (process.env.BASE_URL || 'http://localhost:8080').replace(/\/$/, '')
const OUT = process.env.OUT || 'doi-goi-ket-qua'
fs.mkdirSync(OUT, { recursive: true })
const creds = Object.fromEntries(
  fs
    .readFileSync(process.env.CREDS || 'infra/identity/generated/demo-credentials.txt', 'utf8')
    .split('\n')
    .map((line) => line.match(/^([a-z][a-z-]*)\s*[:=]\s*(\S+)\s*$/))
    .filter(Boolean)
    .map((m) => [m[1], m[2]]),
)
const browser = await chromium.launch()
async function login(user) {
  const page = await (await browser.newContext({ viewport: { width: 1440, height: 900 }, locale: 'vi-VN' })).newPage()
  await page.goto(`${BASE}/login`)
  await page.getByRole('button', { name: /Đăng nhập/ }).first().click()
  await page.fill('#username', user)
  await page.fill('#password', creds[user])
  await page.click('#kc-login')
  await page.waitForURL((u) => u.toString().startsWith(BASE) && !u.toString().includes('/identity/'), { timeout: 60000 })
  await page.evaluate(async () => {
    const me = await (await fetch('/workspace/v1/me')).json()
    localStorage.setItem(`dx-workspace-tour-v1:${me.id}`, '1')
  })
  return page
}
const api = (page, url) =>
  page.evaluate(async (url) => {
    const r = await fetch(`/workspace/v1${url}`)
    return { status: r.status, body: await r.json().catch(() => null) }
  }, url)
function check(ok, text) {
  console.log(`${ok ? 'ĐẠT ' : 'LỖI '} ${text}`)
  if (!ok) process.exitCode = 1
}

try {
  const director = await login('director')
  const staff = await login('staff')
  const look = (await api(director, '/appearance')).body
  const pack = (await api(director, '/packs')).body.installed.find((item) => item.pack_id === look.pack_id)
  if (!pack) throw new Error('chưa có gói giao diện nào đang dùng; chạy nghiem-thu.mjs trước')
  const offered = (await api(staff, '/processes/available')).body.items
  const dossiers = (await api(staff, '/cases?mine=true&limit=50')).body.items.filter((item) =>
    offered.some((process) => process.form_id === item.form_id),
  )
  check(offered.length > 0 && dossiers.length > 0, `trước khi gỡ: gói ${pack.name} ${pack.version}, ${offered.length} quy trình, ${dossiers.length} hồ sơ của staff`)

  await director.goto(`${BASE}/packs`)
  await director.locator('article', { hasText: pack.name }).getByRole('button', { name: 'Gỡ', exact: true }).first().click()
  const dialog = director.locator('dialog[open]')
  await dialog.getByRole('button', { name: 'Gỡ gói' }).click()
  await dialog.waitFor({ state: 'detached', timeout: 60000 })
  await director.reload()
  await director.waitForLoadState('networkidle')
  await director.screenshot({ path: path.join(OUT, 'sau-khi-go.png') })

  check((await api(staff, '/appearance')).body.pack_id === null, 'đã gỡ: giao diện về mặc định')
  const left = (await api(staff, '/processes/available')).body.items.filter((item) => offered.some((old) => old.id === item.id))
  check(left.length === 0, `không còn quy trình nào của gói để tạo hồ sơ (còn ${left.length})`)
  const forms = (await api(staff, '/forms?limit=200')).body.items.filter((form) => offered.some((old) => old.form_id === form.id))
  check(forms.length === 0, `không còn biểu mẫu nào của gói để tạo hồ sơ ngoài quy trình (còn ${forms.length})`)
  const opened = await Promise.all(dossiers.map((item) => api(staff, `/cases/${item.id}`)))
  check(opened.every((r) => r.status === 200 && r.body.form.fields.length > 0), `${opened.length} hồ sơ cũ vẫn mở được, đủ biểu mẫu`)
} catch (error) {
  check(false, String(error?.message ?? error).split('\n')[0])
} finally {
  await browser.close()
}
