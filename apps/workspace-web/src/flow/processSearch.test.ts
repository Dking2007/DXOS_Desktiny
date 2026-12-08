// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Desktiny contributors
import { describe, expect, it } from 'vitest'
import { filterRules } from './processSearch'
import type { Searchable } from './processSearch'

const step = (id: string, label: string) => ({
  id,
  type: 'approval' as const,
  position: { x: 0, y: 0 },
  label,
  data: {},
})
const rules: (Searchable & { id: string })[] = [
  {
    id: 'mua',
    kind: 'process',
    name: 'Đề nghị mua sắm văn phòng phẩm',
    description: '',
    form_name: 'Đề nghị mua sắm',
    trigger: 'case.submitted',
    graph: {
      nodes: [
        step('a', 'Trưởng phòng duyệt'),
        step('b', 'Trình giám đốc duyệt'),
      ],
      edges: [],
    },
  },
  {
    id: 'nghi',
    kind: 'process',
    name: 'Nghỉ phép',
    description: 'Đơn xin nghỉ của nhân viên',
    form_name: 'Đơn nghỉ phép',
    trigger: 'case.submitted',
    graph: { nodes: [step('a', 'Trưởng phòng duyệt')], edges: [] },
  },
  {
    id: 'nhac',
    kind: 'automation',
    name: 'Nhắc việc quá hạn',
    description: '',
    form_name: null,
    trigger: 'task.overdue',
    graph: { nodes: [], edges: [] },
  },
]
const labels = {
  'task.overdue': 'Công việc quá hạn',
  'case.submitted': 'Hồ sơ được trình',
}
const ids = (query: string, kind: 'all' | 'process' | 'automation' = 'all') =>
  filterRules(rules, query, kind, labels).map((rule) => rule.id)

describe('process list search', () => {
  it('keeps everything for an empty query', () => {
    expect(ids('  ')).toEqual(['mua', 'nghi', 'nhac'])
  })
  it('matches without accents or case, on name, description, form, trigger and step names', () => {
    expect(ids('MUA SAM')).toEqual(['mua'])
    expect(ids('nhan vien')).toEqual(['nghi'])
    expect(ids('đơn nghỉ')).toEqual(['nghi'])
    expect(ids('cong viec qua han')).toEqual(['nhac'])
    expect(ids('giám đốc')).toEqual(['mua'])
    expect(ids('truong phong')).toEqual(['mua', 'nghi'])
  })
  it('needs every word, in any order, and filters by kind', () => {
    expect(ids('phep duyet')).toEqual(['nghi'])
    expect(ids('duyet xyz')).toEqual([])
    expect(ids('', 'automation')).toEqual(['nhac'])
    expect(ids('qua han', 'process')).toEqual([])
  })
})
