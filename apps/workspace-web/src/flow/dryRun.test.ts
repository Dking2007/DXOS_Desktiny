// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Desktiny contributors
import { describe, expect, it } from 'vitest'
import {
  blankAnswers,
  buildSample,
  decisionSteps,
  sampleFields,
  splitSample,
  walkOrder,
} from './dryRun'
import type { FlowNodeData, NodeKind } from './nodes'

const n = (
  id: string,
  kind: NodeKind,
  config: Record<string, unknown> = {},
  label = '',
) => ({
  id,
  data: { kind, label, config } as FlowNodeData,
})
const e = (source: string, target: string) => ({ source, target })

describe('dry-run sample', () => {
  const nodes = [
    n('end', 'finish', { result: 'approved' }),
    n('ok', 'approval', { allow_reject: false }, 'Giám đốc duyệt'),
    n('start', 'trigger'),
    n('c', 'if', { conditions: [] }),
    n('tp', 'approval', {}, 'Trưởng phòng duyệt'),
    n('hoi', 'ai', { choices: ['Gấp', ' ', 'Thường'] }),
    n('api', 'http_request'),
    n('lone', 'consult'),
  ]
  const edges = [
    e('start', 'tp'),
    e('tp', 'c'),
    e('c', 'ok'),
    e('ok', 'hoi'),
    e('hoi', 'api'),
    e('api', 'end'),
  ]

  it('lists the steps a record meets first, then the unconnected ones', () => {
    expect(walkOrder(nodes, edges).map((node) => node.id)).toEqual([
      'start',
      'tp',
      'c',
      'ok',
      'hoi',
      'api',
      'end',
      'lone',
    ])
  })

  it('offers a pick only where a step can leave more than one way, labelled as on the canvas', () => {
    const steps = decisionSteps(nodes, edges)
    expect(steps.map((step) => step.id)).toEqual([
      'tp',
      'ok',
      'hoi',
      'api',
      'lone',
    ])
    expect(steps[0]).toMatchObject({
      label: 'Trưởng phòng duyệt',
      choices: [
        { value: 'approve', label: 'Duyệt' },
        { value: 'return', label: 'Trả lại' },
        { value: 'reject', label: 'Từ chối' },
      ],
    })
    expect(steps[1]!.choices.map((c) => c.value)).toEqual(['approve', 'return'])
    expect(steps[2]!.choices.map((c) => c.value)).toEqual(['', 'Gấp', 'Thường'])
    expect(steps[3]!.choices.map((c) => c.label)).toEqual(['Thành công', 'Lỗi'])
    expect(steps[4]!.choices.map((c) => c.label)).toEqual([
      'Đồng ý',
      'Không đồng ý',
    ])
  })

  it('asks for the record fields by type, without ids, the form or the picks', () => {
    const fields = sampleFields(
      {
        title: 'Đề xuất',
        priority: 'high',
        file_count: 1,
        file_names: ['a.docx'],
        official: true,
        owner_id: null,
        form: {},
        decisions: {},
        status: 'x',
      },
      { title: 'Tên hồ sơ', file_count: 'Số tài liệu đính kèm' },
      ['status'],
    )
    expect(fields).toEqual([
      { key: 'title', label: 'Tên hồ sơ', input: 'text' },
      { key: 'priority', label: 'priority', input: 'priority' },
      { key: 'file_count', label: 'Số tài liệu đính kèm', input: 'number' },
      { key: 'file_names', label: 'file_names', input: 'list' },
      { key: 'official', label: 'official', input: 'checkbox' },
    ])
  })

  it('sends only the picks that differ from the default exit, and reads a sample back', () => {
    const steps = decisionSteps(nodes, edges)
    const parts = {
      values: { title: 'Đề xuất' },
      answers: {
        ...blankAnswers([
          { key: 'so_tien', label: 'Số tiền', type: 'number' },
          { key: 'gap', label: 'Gấp', type: 'checkbox' },
        ]),
        so_tien: 6,
      },
      decisions: {
        tp: 'approve',
        ok: 'return',
        hoi: '',
        api: 'error',
        gone: 'reject',
      },
    }
    const sample = buildSample(parts, steps, true)
    expect(sample).toEqual({
      title: 'Đề xuất',
      form: { so_tien: 6, gap: false },
      decisions: { ok: 'return', api: 'error' },
    })
    expect(buildSample(parts, steps, false)).not.toHaveProperty('form')
    expect(splitSample(sample)).toEqual({
      values: { title: 'Đề xuất' },
      answers: { so_tien: 6, gap: false },
      decisions: { ok: 'return', api: 'error' },
    })
    expect(splitSample({ decisions: 'x' })).toEqual({
      values: {},
      answers: {},
      decisions: {},
    })
  })
})
