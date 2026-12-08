// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Desktiny contributors
import { describe, expect, it } from 'vitest'
import { attachedText, attachedWhere } from './attachedText'

const format = (value: string) => `[${value}]`
const base = { id: 'f1', name: 'bao-gia.xlsx', revision: 1 }

describe('attachedText', () => {
  it('says who attached the file and when', () => {
    expect(
      attachedText(
        {
          ...base,
          added_at: '2026-12-08T03:32:00Z',
          added_by_name: 'Nguyễn Thị Lan',
          added_known: true,
        },
        format,
      ),
    ).toBe('Thêm bởi Nguyễn Thị Lan · [2026-12-08T03:32:00Z]')
  })

  it('names a plugin or an automatic flow the same way, and leaves the person out when unknown', () => {
    expect(
      attachedText(
        {
          ...base,
          added_at: 't',
          added_by_name: 'Quy trình tự động',
          added_known: true,
        },
        format,
      ),
    ).toBe('Thêm bởi Quy trình tự động · [t]')
    expect(
      attachedText(
        { ...base, added_at: 't', added_by_name: '', added_known: true },
        format,
      ),
    ).toBe('Thêm [t]')
  })

  it('does not pass the dossier time off as the attach time for files from before it was recorded', () => {
    expect(
      attachedText(
        { ...base, added_at: 't', added_by_name: 'Lan', added_known: false },
        format,
      ),
    ).toBe('Gắn trước khi có ghi nhận giờ thêm')
  })

  it('keeps the old wording when the server sends no time', () => {
    expect(attachedText(base, format)).toBe('Bản mới nhất trong kho')
  })
})

describe('attachedWhere', () => {
  const at = { ...base, added_at: 't', added_known: true }
  it('names the step and how the dossier stood, with the submission round', () => {
    expect(
      attachedWhere({
        ...at,
        added_step: 'Trưởng phòng duyệt',
        added_status: 'processing',
        added_round: 1,
      }),
    ).toBe('Bước Trưởng phòng duyệt · hồ sơ đang chờ duyệt (sau lần trình 1)')
  })
  it('says a file came while the dossier was returned, without repeating the step', () => {
    expect(
      attachedWhere({
        ...at,
        added_step: 'Bổ sung sau khi bị trả lại',
        added_status: 'needs_revision',
        added_round: 1,
      }),
    ).toBe('hồ sơ bị trả lại, đang bổ sung (sau lần trình 1)')
    expect(
      attachedWhere({
        ...at,
        added_step: 'Soạn hồ sơ',
        added_status: 'draft',
        added_round: 0,
      }),
    ).toBe('hồ sơ bản nháp (chưa trình)')
  })
  it('is empty when where the dossier stood was not recorded', () => {
    expect(
      attachedWhere({ ...at, added_known: false, added_status: 'processing' }),
    ).toBe('')
    expect(attachedWhere(at)).toBe('')
  })
})
