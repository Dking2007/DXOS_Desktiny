// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Desktiny contributors
/**
 * The dry-run drawer asks for a sample with ordinary inputs instead of JSON: the record's own
 * fields, the form's answers and, for each step that can leave more than one way, the exit to take.
 * Everything here is plain data so the drawer and its JSON view stay two faces of one sample.
 */
import { KINDS, branchLabel, outputs } from './nodes'
import type { FlowNodeData, NodeKind } from './nodes'

export interface FormInput {
  key: string
  label: string
  type: 'text' | 'textarea' | 'number' | 'date' | 'select' | 'checkbox'
  options?: string[] | null
  required?: boolean | null
}

export interface DecisionStep {
  id: string
  kind: NodeKind
  label: string
  /** Exits in the order the canvas shows them; the first is what happens when nothing is picked. */
  choices: { value: string; label: string }[]
}

export type SampleField = {
  key: string
  label: string
  input: 'priority' | 'number' | 'checkbox' | 'list' | 'text'
}

export interface SampleParts {
  values: Record<string, unknown>
  answers: Record<string, unknown>
  decisions: Record<string, string>
}

type GraphNode = { id: string; data?: FlowNodeData }
type GraphEdge = { source: string; target: string }

/** Conditions follow the data, and a called process is walked step by step, so there is nothing to pick. */
const NO_PICK = new Set<NodeKind>(['trigger', 'if', 'switch', 'subprocess'])

export const PRIORITIES: Record<string, string> = {
  low: 'Thấp',
  normal: 'Bình thường',
  high: 'Cao',
  urgent: 'Khẩn',
}

/** Nodes in the order a record meets them: breadth first from the trigger, then any left unconnected. */
export function walkOrder(nodes: GraphNode[], edges: GraphEdge[]): GraphNode[] {
  const byId = new Map(nodes.map((node) => [node.id, node]))
  const start = nodes.find((node) => node.data?.kind === 'trigger')
  const seen = new Set<string>()
  const queue = start ? [start.id] : []
  while (queue.length) {
    const id = queue.shift()!
    if (seen.has(id) || !byId.has(id)) continue
    seen.add(id)
    for (const edge of edges) if (edge.source === id) queue.push(edge.target)
  }
  return [
    ...[...seen].map((id) => byId.get(id)!),
    ...nodes.filter((node) => !seen.has(node.id)),
  ]
}

/** Steps whose exit the person running the test chooses, in walking order. */
export function decisionSteps(
  nodes: GraphNode[],
  edges: GraphEdge[],
): DecisionStep[] {
  const steps: DecisionStep[] = []
  for (const node of walkOrder(nodes, edges)) {
    const data = node.data
    if (!data || NO_PICK.has(data.kind)) continue
    const label = data.label || KINDS[data.kind].title
    if (data.kind === 'ai') {
      const answers = ((data.config.choices as string[] | undefined) ?? [])
        .map((c) => String(c).trim())
        .filter(Boolean)
      // Left on the first choice, the dry run really asks the AI, as it always has.
      const choices = [
        { value: '', label: 'Để AI trả lời' },
        ...answers.map((a) => ({ value: a, label: a })),
      ]
      if (answers.length)
        steps.push({ id: node.id, kind: data.kind, label, choices })
      continue
    }
    const exits = outputs(data.kind, data.config)
    if (exits.length < 2) continue
    steps.push({
      id: node.id,
      kind: data.kind,
      label,
      choices: exits.map((branch) => ({
        value: branch,
        label: branchLabel(data.kind, branch, data.config),
      })),
    })
  }
  return steps
}

/** The record's own fields worth asking for; ids, the form and the picks have inputs of their own. */
export function sampleFields(
  sample: Record<string, unknown>,
  labels: Record<string, string>,
  hide: string[] = [],
): SampleField[] {
  return Object.entries(sample)
    .filter(
      ([key]) =>
        !['form', 'decisions', ...hide].includes(key) && !key.endsWith('_id'),
    )
    .map(([key, value]) => ({
      key,
      label: labels[key] ?? key,
      input:
        key === 'priority'
          ? 'priority'
          : typeof value === 'number'
            ? 'number'
            : typeof value === 'boolean'
              ? 'checkbox'
              : Array.isArray(value)
                ? 'list'
                : 'text',
    }))
}

/** A blank answer for each form field: unticked boxes, empty everything else. */
export function blankAnswers(inputs: FormInput[]): Record<string, unknown> {
  return Object.fromEntries(
    inputs.map((input) => [
      input.key,
      input.type === 'checkbox' ? false : null,
    ]),
  )
}

/** The sample the server walks; an exit left on its default is not sent. */
export function buildSample(
  parts: SampleParts,
  steps: DecisionStep[],
  withForm: boolean,
): Record<string, unknown> {
  const decisions = Object.fromEntries(
    steps
      .filter(
        (step) =>
          parts.decisions[step.id] &&
          parts.decisions[step.id] !== step.choices[0]?.value,
      )
      .map((step) => [step.id, parts.decisions[step.id]!]),
  )
  return {
    ...parts.values,
    ...(withForm ? { form: parts.answers } : {}),
    decisions,
  }
}

/** Reads a sample (from the JSON view) back into the inputs. */
export function splitSample(data: Record<string, unknown>): SampleParts {
  const { form, decisions, ...values } = data
  const picks =
    decisions && typeof decisions === 'object'
      ? (decisions as Record<string, unknown>)
      : {}
  return {
    values,
    answers:
      form && typeof form === 'object'
        ? { ...(form as Record<string, unknown>) }
        : {},
    decisions: Object.fromEntries(
      Object.entries(picks).map(([key, value]) => [key, String(value)]),
    ),
  }
}
