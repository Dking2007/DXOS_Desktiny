// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Desktiny contributors
import type { CaseAttachment } from '@dx/web-shared/types.ts'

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
