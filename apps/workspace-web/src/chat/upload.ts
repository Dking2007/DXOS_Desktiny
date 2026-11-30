// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Desktiny contributors
import { ApiError, csrfCookie, newIntent } from '@dx/web-shared/api.ts'
import type { ChatAttachment } from '@dx/web-shared/types.ts'
import { formatDate, formatTime, preferences } from '../ui/preferences'

export const MAX_FILE_BYTES = 50 * 1024 * 1024
export const ACCEPT =
  'image/png,image/jpeg,image/gif,image/webp,video/mp4,video/webm,video/quicktime,audio/mpeg,audio/ogg,audio/wav,' +
  '.pdf,.txt,.csv,.docx,.xlsx,.pptx,.zip,.m4v,.mov'

/** Upload one chat attachment with progress. */
export function uploadAttachment(
  conversationId: string,
  file: File,
  csrf: string,
  onProgress: (fraction: number) => void,
): { promise: Promise<ChatAttachment>; abort: () => void } {
  return uploadWithProgress<ChatAttachment>(
    `/conversations/${conversationId}/attachments`,
    file,
    csrf,
    onProgress,
  )
}

/**
 * POST one file to a Workspace endpoint with progress. `fetch` cannot report upload progress,
 * so this uses XMLHttpRequest with the same cookie session and CSRF header as the API client.
 */
export function uploadWithProgress<T>(
  path: string,
  file: File,
  csrf: string,
  onProgress: (fraction: number) => void,
): { promise: Promise<T>; abort: () => void } {
  // Only a Workspace API route of this origin: no scheme, no dot segment (CodeQL js/client-side-request-forgery).
  if (!/^\/[A-Za-z0-9/_-]*$/.test(path) || path.split('/').includes('..'))
    throw new Error(`Đường dẫn tải lên không hợp lệ: ${path}`)
  const xhr = new XMLHttpRequest()
  const promise = new Promise<T>((resolve, reject) => {
    xhr.open('POST', `/workspace/v1${path}`)
    xhr.withCredentials = true
    xhr.setRequestHeader('X-CSRF-Token', csrf || csrfCookie('workspace'))
    xhr.setRequestHeader('Idempotency-Key', newIntent())
    xhr.upload.onprogress = (event) =>
      event.lengthComputable && onProgress(event.loaded / event.total)
    xhr.onload = () => {
      let body: Record<string, unknown> = {}
      try {
        body = JSON.parse(xhr.responseText)
      } catch {
        // A non-JSON error page still becomes a readable error below.
      }
      if (xhr.status >= 200 && xhr.status < 300) resolve(body as unknown as T)
      else
        reject(
          new ApiError(
            xhr.status,
            String(body.code ?? 'upload_failed'),
            typeof body.detail === 'string'
              ? body.detail
              : 'Không tải được tệp lên.',
          ),
        )
    }
    xhr.onerror = () =>
      reject(new ApiError(0, 'network_error', 'Mất kết nối khi tải tệp lên.'))
    xhr.onabort = () => reject(new ApiError(0, 'aborted', 'Đã hủy tải lên.'))
    const form = new FormData()
    form.append('file', file)
    xhr.send(form)
  })
  return { promise, abort: () => xhr.abort() }
}

export function fileSize(bytes: number) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

/** Stable pastel colour per person, so the same sender always looks the same. */
export function avatarColor(seed: string) {
  let hash = 0
  for (const char of seed) hash = (hash * 31 + char.charCodeAt(0)) | 0
  const hues = [188, 205, 262, 330, 24, 145, 46, 220]
  // 33% lightness keeps white initials at 4.7:1 or more on every hue (WCAG AA for small text).
  return `hsl(${hues[Math.abs(hash) % hues.length]} 55% 33%)`
}

export function initials(name: string) {
  return name
    .split(' ')
    .filter(Boolean)
    .slice(-2)
    .map((word) => word[0])
    .join('')
    .toUpperCase()
}

export function dayLabel(iso: string) {
  const date = new Date(iso)
  const today = new Date()
  const yesterday = new Date()
  yesterday.setDate(today.getDate() - 1)
  const same = (a: Date, b: Date) => a.toDateString() === b.toDateString()
  if (same(date, today)) return 'Hôm nay'
  if (same(date, yesterday)) return 'Hôm qua'
  return `${date.toLocaleDateString('vi-VN', { weekday: 'long' })}, ${formatDate(date)}`
}

// Plain string work (no Intl formatter built per message); follows the person's 24h/12h choice.
export function timeLabel(iso: string) {
  return formatTime(iso)
}

/** Short time for the conversation list: clock today, weekday this week, date otherwise. */
export function listTime(iso: string) {
  const date = new Date(iso)
  const now = new Date()
  if (date.toDateString() === now.toDateString()) return timeLabel(iso)
  if (now.getTime() - date.getTime() < 6 * 86400000)
    return date.toLocaleDateString('vi-VN', { weekday: 'short' })
  // Day and month only: the person's date format without its year.
  const full = formatDate(date)
  return preferences.value.dateFormat === 'ymd'
    ? full.slice(5)
    : full.slice(0, 5)
}

/** True when `file` matches the chat composer's accept list (MIME type or file extension). */
export function fileAllowed(
  file: { name: string; type: string },
  accept = ACCEPT,
) {
  const name = file.name.toLowerCase()
  return accept
    .split(',')
    .some((rule) =>
      rule.startsWith('.')
        ? name.endsWith(rule)
        : !!file.type && file.type === rule,
    )
}

/** Why a picked file cannot be attached, or null when it can. */
export function attachmentProblem(file: {
  name: string
  type: string
  size: number
}) {
  if (!fileAllowed(file)) return 'Loại tệp không hỗ trợ'
  if (file.size > MAX_FILE_BYTES) return `Vượt ${fileSize(MAX_FILE_BYTES)}`
  return null
}

/** Plain-text preview of a message that only carries attachments. */
export function attachmentSummary(kinds: string[]) {
  if (!kinds.length) return ''
  if (kinds.every((k) => k === 'image'))
    return kinds.length > 1 ? `${kinds.length} ảnh` : 'Ảnh'
  if (kinds.includes('video')) return 'Video'
  return `${kinds.length} tệp đính kèm`
}
