// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Desktiny contributors
//
// Malware scanning at the door, three cases, signed in as `staff` (docs/nghiem-thu.md):
//   CASE=sach      a clean file is accepted
//   CASE=eicar     the EICAR test file is refused
//   CASE=dung      with ClamAV stopped, an upload is refused (nothing unscanned is kept)
//
//   BASE_URL=http://localhost:8080 CREDS=infra/identity/generated/demo-credentials.txt CASE=sach node tests/acceptance/kiem-dich.mjs
//
// Prints one line: the case, the HTTP status, the error code if any, and whether the file shows up in the Drive.
import { chromium } from 'playwright'
import fs from 'node:fs'

const BASE = (process.env.BASE_URL || 'http://localhost:8080').replace(/\/$/, '')
const CREDS = process.env.CREDS || 'infra/identity/generated/demo-credentials.txt'
const CASE = process.env.CASE || 'sach'
const creds = Object.fromEntries(
  fs.readFileSync(CREDS, 'utf8').split('\n').map((l) => l.match(/^([a-z][a-z-]*)\s*[:=]\s*(\S+)\s*$/)).filter(Boolean).map((m) => [m[1], m[2]]),
)
// The standard antivirus test string (eicar.org): harmless, recognised by every scanner. Kept in two halves so that
// antivirus on a developer's machine does not quarantine this source file.
const EICAR = 'X5O!P%@AP[4\\PZX54(P^)7CC)7}$' + 'EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*'
const name = `kiem-dich-${CASE}-${Date.now()}.txt`
const content = CASE === 'eicar' ? EICAR : `Biên bản họp giao ban, ${new Date().toISOString()}`

const browser = await chromium.launch()
const page = await (await browser.newContext()).newPage()
await page.goto(`${BASE}/login`)
await page.getByRole('button', { name: /Đăng nhập/ }).first().click()
await page.waitForSelector('#username', { timeout: 60000 })
await page.fill('#username', 'staff')
await page.fill('#password', creds.staff)
await page.click('#kc-login')
await page.waitForURL((u) => u.toString().startsWith(BASE) && !u.toString().includes('/identity/'), { timeout: 60000 })
const result = await page.evaluate(
  async ({ name, content }) => {
    const csrf = decodeURIComponent((document.cookie.match(/dx_workspace_csrf=([^;]+)/) || [])[1] || '')
    const form = new FormData()
    form.append('file', new Blob([content], { type: 'text/plain' }), name)
    const r = await fetch('/workspace/v1/drive/files', {
      method: 'POST',
      headers: { 'X-CSRF-Token': csrf, 'Idempotency-Key': crypto.randomUUID() },
      body: form,
    })
    const body = await r.json().catch(() => ({}))
    const listed = await (await fetch(`/workspace/v1/drive/files?q=${encodeURIComponent(name)}`)).json().catch(() => ({}))
    return {
      status: r.status,
      code: body.code ?? body.error?.code ?? null,
      message: body.message ?? body.error?.message ?? null,
      in_drive: (listed.items ?? []).some((f) => f.name === name),
    }
  },
  { name, content },
)
console.log(JSON.stringify({ case: CASE, file: name, ...result }))
await browser.close()
