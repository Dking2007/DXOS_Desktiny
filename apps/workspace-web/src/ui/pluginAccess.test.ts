// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Desktiny contributors
import { describe, expect, it } from 'vitest'
import { accessSummary } from './pluginAccess'

const label = (role: string) =>
  ({ manager: 'Trưởng phòng', director: 'Giám đốc' })[role] ?? role

describe('accessSummary', () => {
  it('says everyone when nothing is chosen', () => {
    expect(accessSummary(undefined, label, {})).toBe('Mọi người')
    expect(accessSummary({ roles: [], departments: [] }, label, {})).toBe(
      'Mọi người',
    )
  })
  it('names the roles and the departments', () => {
    expect(
      accessSummary(
        { roles: ['manager', 'director'], departments: ['d1'] },
        label,
        { d1: 'Phòng Hành chính' },
      ),
    ).toBe('Vai trò Trưởng phòng, Giám đốc · Phòng Hành chính')
  })
  it('does not hide a department that was removed', () => {
    expect(accessSummary({ roles: [], departments: ['gone'] }, label, {})).toBe(
      'Phòng ban đã xoá',
    )
  })
})
