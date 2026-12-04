// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Desktiny contributors
//
// Acceptance run through the browser, on a stack installed from the release files (docs/nghiem-thu.md):
// sign in → install the Expansion Pack's look and a packaged plugin → create a dossier with a file → submit →
// return → fix and resubmit with a second file → approve to the end, then check the final state, the file
// versions pinned at each submission and the history against what was clicked.
//
//   BASE_URL=http://localhost:8080 CREDS=infra/identity/generated/demo-credentials.txt \
//   PACK_DIR=<expansion pack goi-cai>/dist OUT=nghiem-thu-ket-qua node tests/acceptance/nghiem-thu.mjs
//
// Writes OUT/ket-qua.json (every step, pass or fail, with its time) and one screenshot per step. Passwords are read
// from CREDS and never printed.
import { chromium } from 'playwright'
import fs from 'node:fs'
import path from 'node:path'

const BASE = (process.env.BASE_URL || 'http://localhost:8080').replace(/\/$/, '')
const CREDS = process.env.CREDS || 'infra/identity/generated/demo-credentials.txt'
const PACK_DIR = process.env.PACK_DIR || ''
const OUT = process.env.OUT || 'nghiem-thu-ket-qua'
// The version in a file name changes with every Pack release, so each .zip is found by its name.
function builtZip(folder, name) {
  if (!PACK_DIR) return ''
  const found = fs.readdirSync(path.join(PACK_DIR, folder)).filter((f) => f.startsWith(`${name}-`) && /^[\d.]+\.zip$/.test(f.slice(name.length + 1)))
  if (found.length !== 1) throw new Error(`${PACK_DIR}/${folder}: cần đúng một ${name}-<phiên bản>.zip, thấy ${found.length}`)
  return `${folder}/${found[0]}`
}
const PACK_ZIP = process.env.PACK_ZIP || builtZip('mot-cua-xa', 'goi-mot-cua-xa')
const PLUGIN_ZIP = process.env.PLUGIN_ZIP || builtZip('mot-cua-xa', 'plugin-tinh-han')
const APPROVERS = (process.env.APPROVERS || 'manager,director,manager-b,lanh-dao-mfa').split(',')
fs.mkdirSync(OUT, { recursive: true })

const creds = Object.fromEntries(
  fs
    .readFileSync(CREDS, 'utf8')
    .split('\n')
    .map((line) => line.match(/^([a-z][a-z-]*)\s*[:=]\s*(\S+)\s*$/))
    .filter(Boolean)
    .map((m) => [m[1], m[2]]),
)
const steps = []
const started = Date.now()
let shot = 0
async function step(name, page, run) {
  const t0 = Date.now()
  const entry = { step: name, ok: false, ms: 0, detail: '' }
  steps.push(entry)
  try {
    entry.detail = (await run()) ?? ''
    entry.ok = true
  } catch (error) {
    entry.detail = String(error?.message ?? error).split('\n')[0].slice(0, 300)
  }
  entry.ms = Date.now() - t0
  if (page) {
    const slug = name.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/gi, 'd').toLowerCase()
    entry.screenshot = `${String(++shot).padStart(2, '0')}-${slug.replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')}.png`
    await page.screenshot({ path: path.join(OUT, entry.screenshot) }).catch(() => {})
  }
  console.log(`${entry.ok ? 'ĐẠT ' : 'LỖI '} ${name} (${(entry.ms / 1000).toFixed(1)} s)${entry.detail ? ' — ' + entry.detail : ''}`)
  if (!entry.ok) throw new Error(`Dừng ở bước: ${name}`)
}

const browser = await chromium.launch()
const pages = {}
async function login(user) {
  if (pages[user]) return pages[user]
  if (!creds[user]) throw new Error(`không có mật khẩu cho ${user} trong ${CREDS}`)
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, locale: 'vi-VN' })
  const page = await ctx.newPage()
  await page.goto(`${BASE}/login`)
  await page.getByRole('button', { name: /Đăng nhập/ }).first().click()
  await page.waitForSelector('#username', { timeout: 60000 })
  await page.fill('#username', user)
  await page.fill('#password', creds[user])
  await page.click('#kc-login')
  await page.waitForURL((u) => u.toString().startsWith(BASE) && !u.toString().includes('/identity/'), { timeout: 60000 })
  // The first-visit tour covers the page; mark it seen, as a person who went through it would have.
  await page.evaluate(async () => {
    const me = await (await fetch('/workspace/v1/me')).json()
    localStorage.setItem(`dx-workspace-tour-v1:${me.id}`, '1')
  })
  pages[user] = page
  return page
}
const api = (page, url) =>
  page.evaluate(async (url) => {
    const r = await fetch(`/workspace/v1${url}`)
    return { status: r.status, body: await r.json().catch(() => null) }
  }, url)

const report = { base_url: BASE, started_at: new Date(started).toISOString(), steps }
let caseId = ''
try {
  const staff = await login('staff')
  await step('Đăng nhập staff qua Keycloak', staff, async () => {
    await staff.goto(`${BASE}/home`)
    await staff.waitForLoadState('networkidle')
    return (await api(staff, '/me')).body.display_name
  })

  const director = await login('director')
  if (PACK_DIR) {
    await step('Cài gói giao diện từ tệp phát hành', director, async () => {
      await director.goto(`${BASE}/packs`)
      await director.waitForLoadState('networkidle')
      await director.locator('input[type=file][accept*="zip"]').first().setInputFiles(path.join(PACK_DIR, PACK_ZIP))
      const dialog = director.locator('dialog[open]')
      const install = dialog.getByRole('button', { name: /^(Cài gói|Nâng cấp)$/ })
      // A second run on the same stack finds the pack installed already; the result checked below is the same.
      if (await install.waitFor({ timeout: 15000 }).then(() => true, () => false)) {
        await install.click()
        await dialog.waitFor({ state: 'detached', timeout: 60000 })
      } else await director.keyboard.press('Escape')
      await director.reload()
      const row = director.locator('.pack-row, li, article, div', { has: director.getByText('Đang dùng giao diện', { exact: true }) }).last()
      await director.getByText('Đang dùng giao diện', { exact: true }).first().waitFor({ timeout: 15000 })
      const packs = (await api(director, '/packs')).body
      const active = JSON.stringify(packs).match(/"active[^"]*":\s*"([^"]+)"/)?.[1]
      return `${PACK_ZIP} → đang dùng giao diện của gói ${active ?? (await row.innerText()).split('\n')[0]}`
    })
    await step('Cài và duyệt quyền plugin đóng gói', director, async () => {
      await director.goto(`${BASE}/plugins`)
      await director.waitForLoadState('networkidle')
      const name = path.basename(PLUGIN_ZIP).replace(/-[\d.]+\.zip$/, '')
      const before = (await api(director, '/plugins')).body.items
      if (!before.some((r) => r.id.endsWith(name.replace(/^plugin-/, '')) && r.state === 'enabled')) {
        await director.getByRole('button', { name: 'Cài plugin' }).click()
        await director.locator('dialog[open] input[type=file]').setInputFiles(path.join(PACK_DIR, PLUGIN_ZIP))
        await director.getByRole('button', { name: /Cài và duyệt quyền|Nâng cấp/ }).click({ timeout: 30000 })
        await director.getByRole('button', { name: /Duyệt và bật/ }).click({ timeout: 30000 })
        await director.waitForTimeout(1500)
      }
      const rows = (await api(director, '/plugins')).body.items
      if (!rows.some((r) => r.state === 'enabled')) throw new Error('không có plugin nào ở trạng thái enabled')
      // Switched on is not enough: the page must load its own scripts and styles, which the browser asks for without a cookie.
      const page = (await api(director, '/plugin-slots?slot=page')).body.items.find((i) => i.url.includes('/plugin-files/'))
      if (!page) throw new Error('plugin đóng gói không có trang nào')
      const files = []
      const note = (r) => r.url().includes('/plugin-files/') && files.push([r.status(), r.url().split('/').pop()])
      director.on('response', note)
      await director.goto(`${BASE}/apps/${page.plugin_id}/${page.index}`)
      await director.waitForLoadState('networkidle')
      director.off('response', note)
      const refused = files.filter(([status]) => status >= 400)
      if (refused.length || !files.some(([, name]) => name.endsWith('.js'))) throw new Error(`trang plugin không tải đủ tệp: ${JSON.stringify(files)}`)
      return `${rows.map((r) => `${r.name}=${r.state}`).join(', ')}; trang plugin tải đủ ${files.length} tệp`
    })
  } else steps.push({ step: 'Cài Pack', ok: null, detail: 'bỏ qua: không đặt PACK_DIR' })

  const run = new Date().toISOString().replace(/\D/g, '').slice(0, 14) // a second run on the same stack has its own files
  const fileA = path.join(OUT, `to-trinh-${run}.txt`)
  const fileB = path.join(OUT, `giay-to-bo-sung-${run}.txt`)
  fs.writeFileSync(fileA, `Tờ trình nghiệm thu, lần 1, ${new Date().toISOString()}\n`)
  fs.writeFileSync(fileB, `Giấy tờ bổ sung sau khi bị trả lại, ${new Date().toISOString()}\n`)
  async function upload(file) {
    await staff.goto(`${BASE}/drive`)
    await staff.waitForLoadState('networkidle')
    await staff.locator('.drive-new').click()
    await staff.getByRole('menuitem', { name: 'Tải tệp lên' }).click()
    await staff.locator('#upload-file').setInputFiles(file)
    await staff.locator('dialog[open]').getByRole('button', { name: 'Tải lên' }).click()
    await staff.locator('dialog[open]').waitFor({ state: 'detached', timeout: 60000 })
    const name = path.basename(file)
    await staff.getByText(name).first().waitFor({ timeout: 60000 })
    return name
  }
  await step('Tải tệp 1 lên Kho tài liệu', staff, () => upload(fileA))

  const title = `Nghiệm thu ${new Date().toISOString().slice(0, 16)}`
  await step('Tạo hồ sơ nháp', staff, async () => {
    await staff.goto(`${BASE}/cases?create=1`)
    await staff.waitForLoadState('networkidle')
    const dialog = staff.locator('dialog[open]')
    await dialog.locator('#case-title').fill(title)
    await dialog.locator('#case-form').selectOption({ index: 1 })
    await staff.waitForTimeout(500)
    for (const input of await dialog.locator('.schema-form input[required]:not([type=checkbox])').all()) {
      const type = await input.getAttribute('type')
      await input.fill(type === 'number' ? '1' : type === 'date' ? '2026-12-01' : type === 'email' ? 'nghiem.thu@example.org' : '001099012345')
    }
    for (const select of await dialog.locator('.schema-form select[required]').all()) await select.selectOption({ index: 1 })
    for (const area of await dialog.locator('.schema-form textarea[required]').all()) await area.fill('Nội dung nghiệm thu')
    await dialog.getByRole('button', { name: 'Tạo bản nháp' }).click()
    await staff.waitForURL(/\/cases\/[a-z0-9-]+/, { timeout: 30000 })
    caseId = staff.url().split('/cases/')[1].split(/[?#]/)[0]
    return `${title} (${caseId})`
  })

  async function attach(name) {
    await staff.goto(`${BASE}/cases/${caseId}`)
    await staff.waitForLoadState('networkidle')
    await staff.locator('.sticky-actions').getByRole('button', { name: 'Chỉnh sửa' }).click()
    await staff.getByRole('tab', { name: /^Tài liệu/ }).click() // editing opens on the information tab
    await staff.getByRole('button', { name: 'Chọn từ kho' }).click()
    const picker = staff.locator('dialog[open]')
    await picker.locator('.picker-row', { hasText: name }).locator('input').check()
    await picker.getByRole('button', { name: /^Đính kèm 1 tệp/ }).click()
    await staff.locator('.case-selection', { hasText: name }).waitFor()
    await staff.getByRole('button', { name: 'Lưu bản nháp' }).click()
    await staff.locator('.sticky-actions', { hasText: 'Lưu bản nháp' }).waitFor({ state: 'detached', timeout: 30000 })
  }
  async function submit() {
    await staff.goto(`${BASE}/cases/${caseId}`)
    await staff.waitForLoadState('networkidle')
    await staff.getByRole('button', { name: 'Chuyển duyệt' }).click()
    const dialog = staff.locator('dialog[open]')
    await dialog.getByRole('button', { name: /Chuyển duyệt|Xác nhận/ }).last().click()
    // Submitting starts the workflow in the background: wait (up to 30 s) until a step waits for an approver.
    let body = {}
    for (let i = 0; i < 60; i++) {
      await staff.waitForTimeout(500)
      body = (await api(staff, `/cases/${caseId}`)).body
      if (body.status === 'processing' && (body.approval_tasks ?? []).some((t) => !t.decision)) break
      if (!['processing', 'pending_workflow_start', 'needs_revision', 'draft'].includes(body.status)) break
    }
    return body.status
  }
  async function fileCount(expected) {
    for (let i = 0; i < 20; i++) {
      const count = (await api(staff, `/cases/${caseId}`)).body.file_ids.length
      if (count === expected) return `${count} tệp`
      await staff.waitForTimeout(500)
    }
    throw new Error(`hồ sơ không có đúng ${expected} tệp sau khi lưu`)
  }
  await step('Đính tệp 1 vào hồ sơ', staff, async () => {
    await attach(path.basename(fileA))
    return fileCount(1)
  })
  await step('Trình hồ sơ (lần 1)', staff, submit)

  async function whoDecides() {
    // The step may reach the approver's inbox a moment after the case shows it: look again for up to 30 s.
    for (let round = 0; round < 10; round++) {
      for (const user of APPROVERS) {
        if (!creds[user]) continue
        const page = await login(user) // signs in once, then reuses the page
        const inbox = (await api(page, '/approval-tasks')).body
        if ((inbox?.items ?? []).some((t) => t.case_id === caseId)) return [user, page]
      }
      await staff.waitForTimeout(3000)
    }
    throw new Error('không tìm thấy người được giao bước duyệt trong ' + APPROVERS.join(', '))
  }
  async function decide(page, action, reason) {
    await page.goto(`${BASE}/cases/${caseId}`)
    await page.waitForLoadState('networkidle')
    const before = (await api(page, `/cases/${caseId}`)).body
    const waiting = new Set((before.approval_tasks ?? []).filter((t) => !t.decision).map((t) => t.id))
    await page.locator('.sticky-actions').getByRole('button', { name: action }).click()
    const dialog = page.locator('dialog[open]')
    if (reason) await dialog.locator('#decision-reason').fill(reason)
    await dialog.getByRole('button', { name: /Trả lại hồ sơ|Xác nhận phê duyệt|Xác nhận chuyển duyệt|Xác nhận/ }).last().click()
    // The workflow applies the decision in the background: wait (up to 30 s) until the case shows its result, i.e.
    // returned, finished, or a new step waiting for the next approver; a fixed delay was too short on slow runners.
    let now = before
    for (let i = 0; i < 60; i++) {
      await page.waitForTimeout(500)
      now = (await api(page, `/cases/${caseId}`)).body
      if (reason && now.status === 'needs_revision') break
      if (!reason && !['processing', 'pending_workflow_start'].includes(now.status)) break
      if (!reason && (now.approval_tasks ?? []).some((t) => !t.decision && !waiting.has(t.id))) break
    }
    return now.status
  }
  await step('Người duyệt trả lại kèm lý do', null, async () => {
    const [user, page] = await whoDecides()
    const status = await decide(page, 'Trả lại', 'Thiếu giấy tờ bổ sung, đề nghị đính kèm.')
    await page.screenshot({ path: path.join(OUT, `${String(++shot).padStart(2, '0')}-tra-lai.png`) })
    if (status !== 'needs_revision') throw new Error(`trạng thái ${status}, mong đợi needs_revision`)
    return `${user} trả lại → ${status}`
  })

  await step('Tải tệp 2 lên Kho tài liệu', staff, () => upload(fileB))
  await step('Sửa hồ sơ: đính thêm tệp 2', staff, async () => {
    await attach(path.basename(fileB))
    return fileCount(2)
  })
  await step('Trình lại (lần 2)', staff, submit)

  let rounds = 0
  for (;;) {
    const status = (await api(staff, `/cases/${caseId}`)).body.status
    if (status !== 'processing' && status !== 'pending_workflow_start') break
    if (++rounds > 6) throw new Error('quá 6 bước duyệt')
    await step(`Duyệt bước ${rounds}`, null, async () => {
      const [user, page] = await whoDecides()
      const after = await decide(page, /^(Phê duyệt|Đồng ý)$/)
      await page.screenshot({ path: path.join(OUT, `${String(++shot).padStart(2, '0')}-duyet-${rounds}.png`) })
      return `${user} duyệt → ${after}`
    })
  }

  await step('Đối chiếu trạng thái cuối, phiên bản tệp và lịch sử', staff, async () => {
    const detail = (await api(staff, `/cases/${caseId}`)).body
    await staff.goto(`${BASE}/cases/${caseId}?tab=history`)
    await staff.waitForLoadState('networkidle')
    const problems = []
    if (detail.status !== 'approved') problems.push(`trạng thái ${detail.status}`)
    if (detail.submissions.length !== 2) problems.push(`${detail.submissions.length} lần trình, mong đợi 2`)
    // Each submission pins the files as they were when sent (files_snapshot): one the first time, two after the fix.
    const pinned = detail.submissions.map((s) => (s.files_snapshot ?? []).length)
    if (pinned[0] !== 1 || pinned[1] !== 2) problems.push(`tệp chốt mỗi lần trình ${JSON.stringify(pinned)}, mong đợi [1,2]`)
    const decisions = detail.approval_tasks
      .filter((t) => t.decision)
      .sort((a, b) => String(a.decided_at).localeCompare(String(b.decided_at)))
      .map((t) => t.decision)
    if (decisions[0] !== 'return' || !decisions.slice(1).every((d) => d === 'approve'))
      problems.push(`quyết định ${decisions.join(',')}`)
    // The progress strip shows the steps in the order the API gives them: the first round before the second.
    const rounds = detail.approval_tasks.map((t) => detail.submissions.findIndex((s) => s.id === t.submission_id))
    if (rounds.some((round, i) => i > 0 && round < rounds[i - 1])) problems.push(`bước duyệt sai thứ tự lần trình: ${rounds.join(',')}`)
    const actions = detail.history.map((h) => h.action)
    const expected = ['case.created', 'case.submitted', 'case.decision', 'case.submitted', 'case.decision']
    let at = 0
    for (const action of actions) if (action === expected[at]) at++
    if (at < expected.length) problems.push(`lịch sử thiếu ${expected[at]} sau ${expected.slice(0, at).join(' → ')}`)
    report.case_files = detail.submissions.map((s) => (s.files_snapshot ?? []).map((f) => ({ name: f.name, version: f.version ?? f.version_number, sha256: f.sha256 ?? f.checksum })))
    report.case = { id: caseId, status: detail.status, submissions: detail.submissions.length, pinned, decisions, history: actions }
    if (problems.length) throw new Error(problems.join('; '))
    return `approved; 2 lần trình (tệp chốt ${pinned.join(' và ')}); quyết định ${decisions.join(' → ')}; ${actions.length} mục lịch sử`
  })
} catch (error) {
  report.stopped = String(error.message)
} finally {
  report.finished_at = new Date().toISOString()
  report.passed = steps.filter((s) => s.ok === true).length
  report.failed = steps.filter((s) => s.ok === false).length
  fs.writeFileSync(path.join(OUT, 'ket-qua.json'), JSON.stringify(report, null, 2))
  console.log(`\n${report.passed} bước đạt, ${report.failed} bước lỗi → ${path.join(OUT, 'ket-qua.json')}`)
  await browser.close()
  process.exitCode = report.failed ? 1 : 0
}
