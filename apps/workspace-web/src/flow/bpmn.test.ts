// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Desktiny contributors
import { describe, expect, it } from 'vitest'
import { bpmnFileName, toBpmn } from './bpmn'
import { TEMPLATES } from './nodes'
import type { ApiGraph, Branch, NodeKind } from './nodes'

const node = (id: string, type: NodeKind, x: number, data: Record<string, unknown> = {}, label = '') => ({
  id,
  type,
  label,
  position: { x, y: 100 },
  data,
})
const edge = (source: string, target: string, branch: Branch | null = null) => ({
  id: `${source}:${branch}->${target}`,
  source,
  target,
  branch,
})
const flowsOf = (xml: string) =>
  [...xml.matchAll(/<bpmn:sequenceFlow id="(\w+)"(?: name="([^"]*)")? sourceRef="(\w+)" targetRef="(\w+)"/g)].map(
    ([, id, name, from, to]) => ({ id: id!, name, from: from!, to: to! }),
  )
const idOf = (xml: string, name: string) => xml.match(new RegExp(`id="(\\w+)" name="${name}"`))?.[1]

const HARD: ApiGraph = {
  nodes: [
    node('t', 'trigger', 0, { event: 'case.submitted' }),
    node('a "b"&<c>', 'input', 300, { due_in_days: 2, overdue: { action: 'branch' } }, 'Nhập "số" <liệu> &\u0001'),
    node('d', 'approval', 600, {}, 'Lãnh đạo'),
    node('p', 'consult', 900, {}, 'Hỏi ý kiến'),
    node('n', 'notify', 1200, {}, 'Báo tin'),
    node('m', 'send_email', 1200, {}, 'Gửi thư'),
    node('f', 'finish', 1500, { result: 'approved' }, 'Xong'),
  ],
  edges: [
    edge('t', 'a "b"&<c>'),
    edge('a "b"&<c>', 'd', 'submitted'),
    edge('d', 'a "b"&<c>', 'return'),
    edge('d', 'p', 'approve'),
    edge('p', 'n', 'approve'),
    edge('p', 'm', 'approve'),
    edge('n', 'f'),
    edge('m', 'f'),
  ],
}

describe('BPMN export', () => {
  it.each([...TEMPLATES.map((t) => [t.key, t.graph] as const), ['hard', HARD] as const])(
    'draws every step and line of %s, and refers only to what it drew',
    (_key, graph) => {
      const xml = toBpmn(graph, 'Thử')
      const process = xml.slice(0, xml.indexOf('</bpmn:process>'))
      const ids = [...process.matchAll(/ id="(\w+)"/g)].map((m) => m[1]!)
      expect(new Set(ids).size).toBe(ids.length)
      const flows = flowsOf(xml)
      for (const { id, from, to } of flows) {
        expect(ids).toContain(from)
        expect(ids).toContain(to)
        expect(xml).toContain(`<bpmndi:BPMNEdge id="${id}_di"`)
      }
      const shapes = [...xml.matchAll(/<bpmndi:BPMNShape id="\w+" bpmnElement="(\w+)"/g)].map((m) => m[1]!)
      expect(shapes.length).toBe(ids.length - flows.length - 2) // less the definitions and the process
      expect(xml).not.toMatch(/NaN|undefined|="-\d/)
      // Nothing is left hanging: whatever is not an ending leads somewhere.
      for (const id of shapes) if (!id.startsWith('endEvent')) expect(flows.some((f) => f.from === id)).toBe(true)
    },
  )

  it('never claims to be executable', () => {
    expect(toBpmn(HARD, 'Thử')).toContain('isExecutable="false"')
  })

  it('escapes names and drops what XML cannot hold', () => {
    const xml = toBpmn(HARD, 'A & "B" <C>')
    expect(xml).toContain('name="A &amp; &quot;B&quot; &lt;C&gt;"')
    expect(xml).toContain('name="Nhập &quot;số&quot; &lt;liệu&gt; &amp;"')
    expect(xml).not.toContain('\u0001')
  })

  it('draws the deadline on the step and the endings of exits nobody connected', () => {
    const xml = toBpmn(HARD, 'Thử')
    expect(xml).toMatch(/<bpmn:boundaryEvent [^>]*name="Quá hạn" attachedToRef="userTask_2">.*P2D/)
    const rejected = idOf(xml, 'Từ chối')
    expect(rejected).toMatch(/^endEvent/)
    expect(flowsOf(xml).find((f) => f.to === rejected)?.name).toBe('Từ chối')
  })

  it('starts every step an exit leads to, rather than choosing one', () => {
    const xml = toBpmn(HARD, 'Thử')
    const flows = flowsOf(xml)
    const fork = flows.find((f) => f.name === 'Đồng ý')!.to
    expect(fork).toMatch(/^parallelGateway/)
    expect(flows.filter((f) => f.from === fork).map((f) => f.to)).toEqual([idOf(xml, 'Báo tin'), idOf(xml, 'Gửi thư')])
  })

  it('names one line after every exit that shares it', () => {
    const graph: ApiGraph = {
      nodes: [node('t', 'trigger', 0), node('c', 'consult', 300), node('f', 'finish', 600)],
      edges: [edge('t', 'c'), edge('c', 'f', 'approve'), edge('c', 'f', 'reject')],
    }
    expect(flowsOf(toBpmn(graph, 'Thử')).map((f) => f.name)).toContain('Đồng ý / Không đồng ý')
  })

  it('makes a file name any system accepts', () => {
    expect(bpmnFileName('Đăng ký kết hôn (xã)')).toBe('dang-ky-ket-hon-xa.bpmn')
    expect(bpmnFileName('***')).toBe('quy-trinh.bpmn')
  })
})
