// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Desktiny contributors
import type { CaseAttachment } from '@dx/web-shared/types.ts'

/** How a dossier stood when a file was attached, in the words of its status badge. */
const STATUS: Record<string, string> = {
  draft: 'bản nháp',
  pending_workflow_start: 'đang khởi tạo',
  submitted: 'đã trình',
  processing: 'đang chờ duyệt',
  needs_revision: 'bị trả lại, đang bổ sung',
}

/** "Thêm bởi Lan · 08/12/2026 10:32" under a dossier's file. A file attached before times were recorded
 * says the time is not known instead of showing the dossier's creation time as if it were exact. */
export function attachedText(
  file: CaseAttachment,
  format: (value: string) => string,
): string {
  if (!file.added_at) return 'Bản mới nhất trong kho'
  if (file.added_known === false) return 'Gắn trước khi có ghi nhận giờ thêm'
  const when = format(file.added_at)
  return file.added_by_name
    ? `Thêm bởi ${file.added_by_name} · ${when}`
    : `Thêm ${when}`
}

/** "Bước Trưởng phòng duyệt · hồ sơ bị trả lại, đang bổ sung (sau lần trình 1)": where the dossier stood
 * when the file came. Empty when that was not recorded. */
export function attachedWhere(file: CaseAttachment): string {
  if (file.added_known === false) return ''
  const parts: string[] = []
  // Drafting and completing after a return are the status itself; a step name adds nothing there.
  const own = !['draft', 'needs_revision'].includes(file.added_status ?? '')
  if (file.added_step && own) parts.push(`Bước ${file.added_step}`)
  const status = file.added_status
    ? (STATUS[file.added_status] ?? file.added_status)
    : ''
  if (status) {
    const round = file.added_round
      ? ` (sau lần trình ${file.added_round})`
      : file.added_status === 'draft'
        ? ' (chưa trình)'
        : ''
    parts.push(`hồ sơ ${status}${round}`)
  }
  return parts.join(' · ')
}
