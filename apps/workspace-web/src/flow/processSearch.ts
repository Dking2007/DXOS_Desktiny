// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Desktiny contributors
/** Finding a flow on the "Quy trình nghiệp vụ" list by any word people would remember it by. */
import { fold } from '@dx/web-shared/text.ts'
import type { ApiGraph, FlowKind } from './nodes'

export interface Searchable {
  kind: FlowKind
  name: string
  description: string
  form_name: string | null
  trigger: string
  graph: ApiGraph
}

export type KindFilter = 'all' | FlowKind

/** Name, description, form, trigger label and every step's name, folded so "giam doc" finds "Giám đốc". */
export function searchText(
  rule: Searchable,
  triggerLabel: Record<string, string>,
): string {
  const steps = rule.graph.nodes.map((node) => node.label ?? '')
  return fold(
    [
      rule.name,
      rule.description,
      rule.form_name ?? '',
      triggerLabel[rule.trigger] ?? '',
      ...steps,
    ].join(' '),
  )
}

/** Every word typed must appear somewhere; an empty query keeps everything of the chosen kind. */
export function filterRules<T extends Searchable>(
  rules: T[],
  query: string,
  kind: KindFilter,
  triggerLabel: Record<string, string>,
): T[] {
  const words = fold(query).split(/\s+/).filter(Boolean)
  return rules.filter(
    (rule) =>
      (kind === 'all' || rule.kind === kind) &&
      (!words.length ||
        words.every((word) => searchText(rule, triggerLabel).includes(word))),
  )
}
