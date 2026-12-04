// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Desktiny contributors
// Reorder a list by dragging a row's handle (mouse, pen or touch), or with ↑/↓ on the focused handle.
// The rows must be the list's items, in order, as the children of one parent, each with data-key.
import { nextTick, ref, type Ref } from 'vue'

/** Move `key` to position `to` in place; false when nothing changes. */
export function moveTo(list: string[], key: string, to: number) {
  const from = list.indexOf(key)
  const target = Math.max(0, Math.min(list.length - 1, to))
  if (from < 0 || from === target) return false
  list.splice(from, 1)
  list.splice(target, 0, key)
  return true
}

export function useSortable(list: Ref<string[]>, labelOf: (key: string) => string) {
  const dragging = ref<string | null>(null)
  /** Read by a polite live region, so a screen reader hears where the row went. */
  const announce = ref('')
  const said = (key: string) =>
    (announce.value = `${labelOf(key)}: vị trí ${list.value.indexOf(key) + 1} trên ${list.value.length}`)

  function pointerdown(event: PointerEvent, key: string) {
    if (event.button !== 0) return
    const handle = event.currentTarget as HTMLElement
    const parent = handle.closest('[data-key]')?.parentElement
    if (!parent) return
    event.preventDefault()
    handle.setPointerCapture(event.pointerId)
    dragging.value = key
    const move = (e: PointerEvent) => {
      // The new place is how many other rows have their middle above the pointer.
      const above = [...parent.children].filter((row) => {
        if ((row as HTMLElement).dataset.key === key) return false
        const box = row.getBoundingClientRect()
        return e.clientY > box.top + box.height / 2
      }).length
      moveTo(list.value, key, above)
    }
    const end = () => {
      handle.removeEventListener('pointermove', move)
      dragging.value = null
      said(key)
    }
    handle.addEventListener('pointermove', move)
    handle.addEventListener('pointerup', end, { once: true })
    handle.addEventListener('pointercancel', end, { once: true })
  }

  function keydown(event: KeyboardEvent, key: string) {
    const step = event.key === 'ArrowUp' ? -1 : event.key === 'ArrowDown' ? 1 : 0
    if (!step) return
    event.preventDefault()
    const handle = event.currentTarget as HTMLElement
    if (moveTo(list.value, key, list.value.indexOf(key) + step)) {
      said(key)
      // Reordering can move the focused node; keep focus on the handle the person is using.
      void nextTick(() => handle.focus())
    }
  }

  return { dragging, announce, pointerdown, keydown }
}
