// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Desktiny contributors
import { describe, expect, it } from 'vitest'
import { ref } from 'vue'
import { moveTo, useSortable } from './sortable'

describe('moveTo', () => {
  it('moves a key and clamps the target', () => {
    const list = ['a', 'b', 'c']
    expect(moveTo(list, 'a', 2)).toBe(true)
    expect(list).toEqual(['b', 'c', 'a'])
    expect(moveTo(list, 'a', 9)).toBe(false)
    expect(moveTo(list, 'b', -3)).toBe(false)
    expect(moveTo(list, 'x', 0)).toBe(false)
  })
})

describe('useSortable', () => {
  const key = (name: string) =>
    ({ key: name, preventDefault() {}, currentTarget: { focus() {} } }) as unknown as KeyboardEvent

  it('moves with the arrow keys and says where the row went', () => {
    const list = ref(['home', 'tasks', 'cases'])
    const sortable = useSortable(list, (k) => k.toUpperCase())
    sortable.keydown(key('ArrowDown'), 'home')
    expect(list.value).toEqual(['tasks', 'home', 'cases'])
    expect(sortable.announce.value).toBe('HOME: vị trí 2 trên 3')
    sortable.keydown(key('ArrowUp'), 'tasks')
    expect(list.value).toEqual(['tasks', 'home', 'cases'])
    sortable.keydown(key('Enter'), 'cases')
    expect(list.value).toEqual(['tasks', 'home', 'cases'])
  })

  it('drops a dragged row below the rows whose middle the pointer passed', () => {
    const list = ref(['a', 'b', 'c'])
    const rows = list.value.map((k, i) => ({
      dataset: { key: k },
      getBoundingClientRect: () => ({ top: i * 40, height: 40 }),
    }))
    const handlers: Record<string, (e: unknown) => void> = {}
    const handle = {
      closest: () => ({ parentElement: { children: rows } }),
      setPointerCapture() {},
      addEventListener: (type: string, fn: (e: unknown) => void) => (handlers[type] = fn),
      removeEventListener() {},
    }
    const sortable = useSortable(list, (k) => k)
    sortable.pointerdown({ button: 0, pointerId: 1, currentTarget: handle, preventDefault() {} } as never, 'a')
    expect(sortable.dragging.value).toBe('a')
    handlers.pointermove!({ clientY: 105 }) // past the middles of b (60) and c (100)
    expect(list.value).toEqual(['b', 'c', 'a'])
    handlers.pointerup!({})
    expect(sortable.dragging.value).toBe(null)
  })
})
