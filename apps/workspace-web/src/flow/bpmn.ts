// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Desktiny contributors
/**
 * A flow as a BPMN 2.0 drawing, for tools that read that standard.
 *
 * Export only, and marked `isExecutable="false"`: people, forms and conditions are described in words, so another
 * engine can show the process but not run it. What the canvas leaves implicit is drawn out: the decision after a step
 * that has several exits, and the ending of an exit nobody connected.
 */
import { BRANCH_LABELS, KINDS, OPERATORS, OUTCOMES, branchLabel, outputs } from './nodes'
import type { ApiGraph, Branch, FlowCondition, NodeKind } from './nodes'
import { fold } from '@dx/web-shared/text.ts'

interface Box {
  x: number
  y: number
  width: number
  height: number
}
interface Item extends Box {
  id: string
  tag: string
  name: string
  note?: string
  /** An event definition, already XML. */
  inner?: string
  /** Boundary events: the step they sit on. */
  attachedTo?: string
  /** Where the name goes when below the shape would be on top of a line. */
  nameAt?: 'above' | 'left'
}
interface Link {
  id: string
  from: Item
  to: Item
  name?: string
}
type ApiNode = ApiGraph['nodes'][number]

const PEOPLE = new Set<NodeKind>(['approval', 'consult', 'input', 'acknowledge', 'assign_task'])
const SENDING = new Set<NodeKind>(['notify', 'send_message', 'send_email'])
// The canvas leaves little room between steps; the drawing needs some for gateways and endings.
const STRETCH_X = 1.5
const STRETCH_Y = 1.5
const TASK = { width: 200, height: 80 }
const GATEWAY = 50
const EVENT = 36
/** How a dossier ends when a decision leads nowhere (the server's IMPLICIT_OUTCOME). */
const IMPLICIT: Partial<Record<Branch, string>> = { approve: 'approved', return: 'needs_revision', reject: 'rejected' }

// Characters XML 1.0 cannot hold at all, not even escaped.
// eslint-disable-next-line no-control-regex
const UNPRINTABLE = /[\u0000-\u0008\u000b\u000c\u000e-\u001f￾￿]|[\ud800-\udbff](?![\udc00-\udfff])|(?<![\ud800-\udbff])[\udc00-\udfff]/g
function xml(text: string) {
  return text
    .replace(UNPRINTABLE, '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/\r?\n/g, '&#10;')
}

function conditionText(c: FlowCondition) {
  const value = c.operator === 'empty' || c.operator === 'not_empty' ? '' : ` ${JSON.stringify(c.value ?? '')}`
  return `${c.field} ${OPERATORS[c.operator] ?? c.operator}${value}`
}

function note(node: ApiNode): string {
  const c = node.data
  const lines: string[] = []
  if (Array.isArray(c.conditions) && c.conditions.length)
    lines.push((c.conditions as FlowCondition[]).map(conditionText).join(c.mode === 'any' ? ' hoặc ' : ' và '))
  if (node.type === 'switch') lines.push(`Xét trường: ${String(c.field ?? '')}`)
  if (typeof c.instructions === 'string' && c.instructions) lines.push(c.instructions)
  if (PEOPLE.has(node.type) && Number(c.due_in_days) > 0) lines.push(`Hạn: ${String(c.due_in_days)} ngày`)
  if (Array.isArray(c.required_documents) && c.required_documents.length)
    lines.push(`Giấy tờ: ${(c.required_documents as string[]).join('; ')}`)
  if (node.type === 'join' && c.mode === 'any') lines.push('Đi tiếp khi nhánh đầu tiên tới; các nhánh tới sau được bỏ qua.')
  return lines.join('\n')
}

function shapeOf(node: ApiNode): Pick<Item, 'tag' | 'inner'> {
  switch (node.type) {
    case 'trigger':
      return { tag: 'startEvent' }
    case 'finish':
    case 'request_info':
    case 'sub_end':
      return { tag: 'endEvent' }
    case 'if':
    case 'switch':
      return { tag: 'exclusiveGateway' }
    case 'parallel':
      return { tag: 'parallelGateway' }
    case 'join':
      // "All" waits for the branches that can still arrive, which is what an inclusive gateway does.
      return { tag: node.data.mode === 'any' ? 'complexGateway' : 'inclusiveGateway' }
    case 'wait':
      return {
        tag: 'intermediateCatchEvent',
        inner: timer(`PT${Number(node.data.minutes) || 60}M`),
      }
    case 'wait_until': {
      const until = node.data.mode === 'condition' ? note(node) : `Đến ngày ở trường ${String(node.data.date_field ?? '')}`
      return {
        tag: 'intermediateCatchEvent',
        inner: `<bpmn:conditionalEventDefinition><bpmn:condition xsi:type="bpmn:tFormalExpression">${xml(until)}</bpmn:condition></bpmn:conditionalEventDefinition>`,
      }
    }
    case 'subprocess':
      return { tag: 'callActivity' }
    default:
      return { tag: PEOPLE.has(node.type) ? 'userTask' : SENDING.has(node.type) ? 'sendTask' : 'serviceTask' }
  }
}
function timer(duration: string) {
  return `<bpmn:timerEventDefinition><bpmn:timeDuration xsi:type="bpmn:tFormalExpression">${duration}</bpmn:timeDuration></bpmn:timerEventDefinition>`
}

function nameOf(node: ApiNode) {
  if (node.label) return node.label
  if (node.type === 'finish') return OUTCOMES[String(node.data.result ?? 'approved')] ?? KINDS.finish.title
  if (node.type === 'trigger' && node.data.event === 'case.submitted') return 'Hồ sơ được trình'
  return KINDS[node.type]?.title ?? node.type
}

/** The size a tag is drawn at, centred where the canvas had the step. */
function place(node: ApiNode, tag: string): Box {
  const x = node.position.x * STRETCH_X
  const middle = node.position.y * STRETCH_Y + TASK.height / 2
  const side = /Event$/.test(tag) ? EVENT : /Gateway$/.test(tag) ? GATEWAY : 0
  if (!side) return { x, y: middle - TASK.height / 2, ...TASK }
  return { x: x + (TASK.width - side) / 2, y: middle - side / 2, width: side, height: side }
}

const mid = (box: Box) => box.y + box.height / 2
const right = (box: Box) => box.x + box.width

function route(link: Link, floor: number): [number, number][] {
  const { from, to } = link
  const target: [number, number] = [to.x, mid(to)]
  if (from.attachedTo || to.x < right(from) + 10) {
    const x = from.x + from.width / 2
    const start: [number, number] = [x, from.y + from.height]
    // An ending drawn under or above its decision.
    if (Math.abs(to.x + to.width / 2 - x) < 1)
      return to.y > from.y ? [start, [x, to.y]] : [[x, from.y], [x, to.y + to.height]]
    if (from.attachedTo && to.x > right(from)) return [start, [x, target[1]], target].filter((p, i) => i !== 1 || p[1] > start[1]) as [number, number][]
    // Going back: under everything, then up into the step.
    const into = to.x + to.width / 2
    return [start, [x, floor], [into, floor], [into, to.y + to.height]]
  }
  const start: [number, number] = [right(from), mid(from)]
  if (Math.abs(start[1] - target[1]) < 1) return [start, target]
  // Turning right after the step keeps the line off the steps it passes; lines that meet keep their own rows until then.
  const meets = to.tag === 'inclusiveGateway' || to.tag === 'complexGateway'
  const half = (start[0] + target[0]) / 2
  const turn = meets ? Math.max(target[0] - 28, half) : Math.min(start[0] + 28, half)
  return [start, [turn, start[1]], [turn, target[1]], target]
}

export function toBpmn(graph: ApiGraph, name: string): string {
  const items: Item[] = []
  const links: Link[] = []
  const add = (item: Omit<Item, 'id'>): Item => {
    const made = { id: `${item.tag}_${items.length + 1}`, ...item }
    items.push(made)
    return made
  }
  const connect = (from: Item, to: Item, label?: string): Link => {
    const link = { id: `flow_${links.length + 1}`, from, to, name: label }
    links.push(link)
    return link
  }

  const entry = new Map<string, Item>()
  for (const node of graph.nodes) {
    const shape = shapeOf(node)
    entry.set(node.id, add({ ...shape, ...place(node, shape.tag), name: nameOf(node), note: note(node) }))
  }

  for (const node of graph.nodes) {
    const item = entry.get(node.id)!
    if (item.tag === 'endEvent') continue
    const leaving = graph.edges.filter((edge) => edge.source === node.id && entry.has(edge.target))
    const exits = outputs(node.type, node.data)
    if (!exits.length) {
      for (const edge of leaving) connect(item, entry.get(edge.target)!)
      if (!leaving.length)
        connect(item, add({ tag: 'endEvent', name: 'Kết thúc', x: right(item) + 60, y: mid(item) - EVENT / 2, width: EVENT, height: EVENT }))
      continue
    }

    const overdue = exits.includes('overdue') && Number(node.data.due_in_days) > 0
    const decided = exits.filter((branch) => !(overdue && branch === 'overdue'))
    let from = item
    if (decided.length > 1 && !/Gateway$/.test(item.tag)) {
      from = add({ tag: 'exclusiveGateway', name: '', x: right(item) + 24, y: mid(item) - GATEWAY / 2, width: GATEWAY, height: GATEWAY })
      connect(item, from)
    }
    // Where an unconnected exit ends: under the decision, then above it, then further out.
    const centre = from.x + from.width / 2 - EVENT / 2
    const spots: [number, number][] = [
      [centre, mid(from) + 62],
      [centre, mid(from) - 72 - EVENT],
      [right(from) + 40, mid(from) + 62],
      [right(from) + 40, mid(from) - 72 - EVENT],
    ]
    // A line going back leaves from under the decision.
    if (leaving.some((edge) => edge.branch !== 'overdue' && entry.get(edge.target)!.x < right(from))) spots.shift()
    // Exits that lead to the same steps are one line with both names.
    const drawn = new Map<string, Link>()
    for (const branch of exits) {
      const label = branchLabel(node.type, branch, node.data) ?? BRANCH_LABELS[branch] ?? branch
      let source = from
      if (overdue && branch === 'overdue')
        source = add({
          tag: 'boundaryEvent',
          name: label,
          inner: timer(`P${Number(node.data.due_in_days)}D`),
          attachedTo: item.id,
          x: item.x + 30,
          y: item.y + item.height - EVENT / 2,
          width: EVENT,
          height: EVENT,
          nameAt: 'left',
        })
      const targets = leaving.filter((edge) => edge.branch === branch)
      const text = source === from && decided.length > 1 ? label : undefined
      if (targets.length) {
        const same = targets.map((edge) => edge.target).sort().join('\n')
        const before = source === from ? drawn.get(same) : undefined
        if (before) {
          before.name = `${before.name} / ${label}`
          continue
        }
        // One exit to several steps starts them all; a decision's own lines would be one or the other.
        let start = source
        if (targets.length > 1) {
          start = add({ tag: 'parallelGateway', name: '', x: right(source) + 45, y: mid(source) - GATEWAY / 2, width: GATEWAY, height: GATEWAY })
          const link = connect(source, start, text)
          if (source === from) drawn.set(same, link)
        }
        for (const edge of targets) {
          const link = connect(start, entry.get(edge.target)!, start === source ? text : undefined)
          if (start === source && source === from) drawn.set(same, link)
        }
        continue
      }
      const outcome = IMPLICIT[branch]
      const free = !leaving.some((edge) => edge.branch && edge.branch !== 'return' && edge.branch !== 'overdue')
      const spot: [number, number] =
        source !== from
          ? [source.x, source.y + EVENT + 30]
          : free && branch === exits[0]
            ? [right(from) + 60, mid(from) - EVENT / 2]
            : (spots.shift() ?? [right(from) + 100, mid(from) + 62])
      const ending = add({
        tag: 'endEvent',
        name: outcome ? OUTCOMES[outcome]! : 'Kết thúc',
        x: spot[0],
        y: spot[1],
        width: EVENT,
        height: EVENT,
        nameAt: spot[1] < from.y - EVENT ? 'above' : undefined,
      })
      connect(source, ending, text)
    }
  }

  // Drawing tools expect the picture at positive coordinates.
  const left = Math.min(0, ...items.map((item) => item.x)) - 40
  const top = Math.min(0, ...items.map((item) => item.y)) - 40
  for (const item of items) {
    item.x = Math.round(item.x - left)
    item.y = Math.round(item.y - top)
  }
  const floor = Math.max(...items.map((item) => item.y + item.height)) + 50

  const element = (item: Item) => {
    const attached = item.attachedTo ? ` attachedToRef="${item.attachedTo}"` : ''
    const inside = [
      item.note && `<bpmn:documentation>${xml(item.note)}</bpmn:documentation>`,
      ...links.filter((link) => link.to === item).map((link) => `<bpmn:incoming>${link.id}</bpmn:incoming>`),
      ...links.filter((link) => link.from === item).map((link) => `<bpmn:outgoing>${link.id}</bpmn:outgoing>`),
      item.inner,
    ].filter(Boolean)
    return `    <bpmn:${item.tag} id="${item.id}" name="${xml(item.name)}"${attached}>${inside.join('')}</bpmn:${item.tag}>`
  }
  const flow = (link: Link) =>
    `    <bpmn:sequenceFlow id="${link.id}"${link.name ? ` name="${xml(link.name)}"` : ''} sourceRef="${link.from.id}" targetRef="${link.to.id}" />`
  const bounds = (box: Box) => `<dc:Bounds x="${box.x}" y="${box.y}" width="${box.width}" height="${box.height}" />`
  const label = (item: Item) => {
    if (!item.nameAt) return ''
    const width = Math.min(90, item.name.length * 6 + 10)
    const at =
      item.nameAt === 'above'
        ? { x: Math.round(item.x + (item.width - width) / 2), y: item.y - 20 }
        : { x: item.x - width - 4, y: item.y + item.height - 8 }
    return `<bpmndi:BPMNLabel>${bounds({ ...at, width, height: 14 })}</bpmndi:BPMNLabel>`
  }
  const shape = (item: Item) =>
    `      <bpmndi:BPMNShape id="${item.id}_di" bpmnElement="${item.id}"${item.tag === 'exclusiveGateway' ? ' isMarkerVisible="true"' : ''}>${bounds(item)}${label(item)}</bpmndi:BPMNShape>`
  const edge = (link: Link) =>
    `      <bpmndi:BPMNEdge id="${link.id}_di" bpmnElement="${link.id}">${route(link, floor)
      .map(([x, y]) => `<di:waypoint x="${Math.round(x)}" y="${Math.round(y)}" />`)
      .join('')}</bpmndi:BPMNEdge>`

  return `<?xml version="1.0" encoding="UTF-8"?>
<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL" xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI" xmlns:dc="http://www.omg.org/spec/DD/20100524/DC" xmlns:di="http://www.omg.org/spec/DD/20100524/DI" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" id="definitions" targetNamespace="https://github.com/Dking2007/DXOS_Desktiny" exporter="Desktiny">
  <bpmn:process id="process" name="${xml(name)}" isExecutable="false">
${[...items.map(element), ...links.map(flow)].join('\n')}
  </bpmn:process>
  <bpmndi:BPMNDiagram id="diagram">
    <bpmndi:BPMNPlane id="plane" bpmnElement="process">
${[...items.map(shape), ...links.map(edge)].join('\n')}
    </bpmndi:BPMNPlane>
  </bpmndi:BPMNDiagram>
</bpmn:definitions>
`
}

/** "Đăng ký kết hôn" → "dang-ky-ket-hon.bpmn". */
export function bpmnFileName(name: string) {
  const slug = fold(name)
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
  return `${slug.slice(0, 60) || 'quy-trinh'}.bpmn`
}
