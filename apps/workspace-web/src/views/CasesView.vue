<!-- SPDX-License-Identifier: Apache-2.0 -->
<!-- SPDX-FileCopyrightText: 2026 Desktiny contributors -->
<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter, RouterLink } from 'vue-router'
import { useQueries, useQuery, useQueryClient } from '@tanstack/vue-query'
import {
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  ArrowRight,
  ChevronLeft,
  ChevronRight,
  CalendarClock,
  ChevronDown,
  ChevronsDownUp,
  ChevronsUpDown,
  FilePlus2,
  Files,
  Flame,
  Grid2X2,
  List,
  Paperclip,
  Pencil,
  Search,
  Send,
  SlidersHorizontal,
  X,
} from 'lucide-vue-next'
import { api } from '../api'
import {
  ApiError,
  errorText,
  formatDate,
  newIntent,
  queryString,
} from '@dx/web-shared/api.ts'
import type { Page } from '@dx/web-shared/api.ts'
import type { CaseItem, FormTemplate } from '@dx/web-shared/types.ts'
import type { components } from '@dx/web-shared/generated/workspace-api.ts'
import { initialPayload, validatePayload } from '@dx/web-shared/forms.ts'
import StatePanel from '@dx/web-shared/components/StatePanel.vue'
import ModalDialog from '@dx/web-shared/components/ModalDialog.vue'
import { toast } from '../ui/toast'
import { useSession } from '../stores/session'
import { useDebounced } from '../ui/debounced'
import { confirmDiscard, useUnsavedGuard } from '../ui/unsaved'
import StatusBadge from '@dx/web-shared/components/StatusBadge.vue'
import SchemaForm from '@dx/web-shared/components/SchemaForm.vue'
import CaseFilesField from '../components/CaseFilesField.vue'
import type { AttachedFile } from '../components/attachments'
import { initialsOf } from '../ui/people'
import { caseTone } from '../ui/caseFolder'
const route = useRoute()
const session = useSession()
/** One's own draft or returned dossier: offer to continue it or submit it straight from the list. */
function isMyDraft(item: CaseItem) {
  return (
    ['draft', 'needs_revision'].includes(item.status) &&
    item.owner_id === session.user?.id
  )
}
const router = useRouter()
const queryClient = useQueryClient()
// Archived dossiers are a separate pile rather than a status: they keep their result.
const ARCHIVED = 'archived'
// Every filter lives in the address, so a filtered list can be bookmarked or sent, and the home page can open one.
const initial = route.query
const pick = (key: string) =>
  typeof initial[key] === 'string' ? (initial[key] as string) : ''
const status = ref(pick('status'))
// Folders by default; the table stays one click away. Each person's own choice is remembered on this browser.
type View = 'folders' | 'table'
function storedView(): View {
  try {
    return window.localStorage.getItem('dx-cases-view') === 'table' ? 'table' : 'folders'
  } catch {
    return 'folders'
  }
}
const view = ref<View>(pick('bucket') ? 'table' : storedView())
// Only the switch is remembered: opening a whole shelf shows a table too, but that is not a choice of view.
function chooseView(mode: View) {
  view.value = mode
  try {
    window.localStorage.setItem('dx-cases-view', mode)
  } catch {
    // Storage blocked: the choice lasts for this visit only.
  }
}
// Folders are filed into shelves; how is the person's choice, kept in the address like every filter.
type Grouping = 'track' | 'due' | 'form' | 'owner' | 'none'
const GROUPINGS: { value: Grouping; label: string }[] = [
  { value: 'track', label: 'Theo dõi' },
  { value: 'due', label: 'Hạn' },
  { value: 'form', label: 'Loại hồ sơ' },
  { value: 'owner', label: 'Người lập' },
  { value: 'none', label: 'Không gom' },
]
const group = ref<Grouping>(
  GROUPINGS.some((g) => g.value === initial.group)
    ? (initial.group as Grouping)
    : 'track',
)
const SHELF_KEY = 'dx-cases-shelves-closed'
function storedClosed(): string[] {
  try {
    return JSON.parse(window.localStorage.getItem(SHELF_KEY) ?? '["track:5-ended"]')
  } catch {
    return []
  }
}
const closedShelves = ref<string[]>(storedClosed())
function toggleShelf(key: string) {
  saveClosed(
    closedShelves.value.includes(key)
      ? closedShelves.value.filter((k) => k !== key)
      : [...closedShelves.value, key],
  )
}
function saveClosed(keys: string[]) {
  closedShelves.value = keys
  try {
    window.localStorage.setItem(SHELF_KEY, JSON.stringify(closedShelves.value))
  } catch {
    // Without storage the shelf only stays closed on this page.
  }
}
const isPast = (value: string | null | undefined) =>
  !!value && new Date(value) < new Date()
const typed = ref(pick('q'))
const search = useDebounced(() => typed.value.trim(), 300)
const formFilter = ref(pick('form'))
const ownerFilter = ref(pick('owner')) // '' everyone I may see, 'me', or a person's id
const departmentFilter = ref(pick('dept'))
const priorityFilter = ref(pick('priority'))
const overdueOnly = ref(pick('overdue') === '1')
const bucket = ref(pick('bucket')) // one "Theo dõi" shelf, opened whole in the table
watch(bucket, (name) => (view.value = name ? 'table' : storedView()))
const SORTS = [
  'updated',
  'created',
  'number',
  'title',
  'due',
  'priority',
] as const
const sort = ref(
  SORTS.includes(pick('sort').replace(/^-/, '') as (typeof SORTS)[number])
    ? pick('sort')
    : '-updated',
)
const PAGE_SIZES = [25, 50, 100]
const pageSize = ref(
  PAGE_SIZES.includes(Number(pick('size'))) ? Number(pick('size')) : 25,
)
const pageNo = ref(Math.max(1, Math.floor(Number(pick('page'))) || 1))
// The server pages by offset; its cursor is that offset in URL-safe base64.
const cursor = computed(() =>
  pageNo.value > 1
    ? btoa(String((pageNo.value - 1) * pageSize.value))
        .replace(/\+/g, '-')
        .replace(/\//g, '_')
    : null,
)
const scope = computed(() => ({
  q: search.value,
  form_id: formFilter.value,
  mine: ownerFilter.value === 'me' || undefined,
  owner_id:
    ownerFilter.value && ownerFilter.value !== 'me'
      ? ownerFilter.value
      : undefined,
  department_id: departmentFilter.value,
  priority: priorityFilter.value,
}))
type CasePage = Page<CaseItem> & { total: number }
const statusParams = computed(() =>
  status.value === ARCHIVED ? { archived: true } : { status: status.value },
)
const cases = useQuery({
  queryKey: computed(() => [
    'cases',
    status.value,
    scope.value,
    overdueOnly.value,
    bucket.value,
    sort.value,
    pageSize.value,
    cursor.value,
  ]),
  queryFn: () =>
    api.request<CasePage>(
      `/cases${queryString({
        ...statusParams.value,
        ...scope.value,
        overdue: overdueOnly.value || undefined,
        bucket: bucket.value,
        sort: sort.value,
        limit: pageSize.value,
        cursor: cursor.value,
      })}`,
    ),
  placeholderData: (previous) => previous,
})
interface Facet {
  id: string
  name: string
  count: number
}
interface CaseSummary {
  counts: Record<string, number>
  forms: Facet[]
  owners: Facet[]
  departments: Facet[]
}
const summary = useQuery({
  queryKey: computed(() => ['cases', 'summary', scope.value]),
  queryFn: () =>
    api.request<CaseSummary>(`/cases/summary${queryString(scope.value)}`),
  placeholderData: (previous) => previous,
})
const counts = computed(() => summary.data.value?.counts ?? {})
const TABS = [
  { value: '', label: 'Tất cả', count: () => counts.value.all },
  { value: 'draft', label: 'Bản nháp', count: () => counts.value.draft },
  {
    value: 'processing',
    label: 'Đang xử lý',
    count: () =>
      (counts.value.processing ?? 0) +
      (counts.value.pending_workflow_start ?? 0),
  },
  {
    value: 'needs_revision',
    label: 'Cần sửa',
    count: () => counts.value.needs_revision,
  },
  { value: 'approved', label: 'Đã duyệt', count: () => counts.value.approved },
  { value: 'rejected', label: 'Từ chối', count: () => counts.value.rejected },
  { value: 'cancelled', label: 'Đã hủy', count: () => counts.value.cancelled },
  { value: ARCHIVED, label: 'Lưu trữ', count: () => counts.value.archived },
]
// Tabs that do not fit scroll sideways; arrows show only toward the side that still hides some.
const tabStrip = ref<HTMLElement>()
const tabsLeft = ref(false)
const tabsRight = ref(false)
function measureTabs() {
  const strip = tabStrip.value
  if (!strip) return
  // A few pixels of slack: snapping to the first tab leaves the strip a hair off zero.
  tabsLeft.value = strip.scrollLeft > 8
  tabsRight.value = strip.scrollLeft + strip.clientWidth < strip.scrollWidth - 8
}
function scrollTabs(direction: -1 | 1) {
  const strip = tabStrip.value
  strip?.scrollBy({ left: direction * Math.max(160, strip.clientWidth * 0.6), behavior: 'smooth' })
}
// A mouse wheel moves an overflowing strip sideways, as people expect from a row they cannot see the end of.
function wheelTabs(event: WheelEvent) {
  const strip = tabStrip.value
  if (!strip || strip.scrollWidth <= strip.clientWidth || Math.abs(event.deltaX) > Math.abs(event.deltaY)) return
  event.preventDefault()
  strip.scrollLeft += event.deltaY
}
let tabObserver: ResizeObserver | undefined
onMounted(() => {
  measureTabs()
  if (tabStrip.value && 'ResizeObserver' in window) {
    tabObserver = new ResizeObserver(measureTabs)
    tabObserver.observe(tabStrip.value)
  }
})
onBeforeUnmount(() => tabObserver?.disconnect())
// Counts arrive after the first paint and widen the tabs without resizing the strip.
watch(counts, () => nextTick(measureTabs), { deep: true })
const total = computed(() => cases.data.value?.total ?? 0)
const pageCount = computed(() =>
  Math.max(1, Math.ceil(total.value / pageSize.value)),
)
const shownFrom = computed(() =>
  total.value ? (pageNo.value - 1) * pageSize.value + 1 : 0,
)
const shownTo = computed(() =>
  Math.min(total.value, pageNo.value * pageSize.value),
)
const filtersOpen = ref(false)
const activeFilters = computed(
  () =>
    [
      formFilter.value,
      ownerFilter.value,
      departmentFilter.value,
      priorityFilter.value,
      overdueOnly.value,
    ].filter(Boolean).length,
)
const filtered = computed(
  () =>
    !!(
      search.value ||
      formFilter.value ||
      ownerFilter.value ||
      departmentFilter.value ||
      priorityFilter.value ||
      overdueOnly.value ||
      bucket.value
    ),
)
function sortBy(key: string) {
  const current = sort.value.replace(/^-/, '')
  // Dates and priority read newest/highest first; names, numbers and deadlines read in order.
  const descendingFirst = ['updated', 'created', 'priority'].includes(key)
  sort.value =
    current === key
      ? sort.value.startsWith('-')
        ? key
        : `-${key}`
      : descendingFirst
        ? `-${key}`
        : key
}
function sortState(key: string): 'ascending' | 'descending' | 'none' {
  return sort.value.replace(/^-/, '') !== key
    ? 'none'
    : sort.value.startsWith('-')
      ? 'descending'
      : 'ascending'
}
// Filters and sort go back into the address without adding a history entry for each click.
watch(
  [
    status,
    search,
    formFilter,
    ownerFilter,
    departmentFilter,
    priorityFilter,
    overdueOnly,
    bucket,
    sort,
    pageSize,
    pageNo,
    group,
  ],
  () => {
    const query: Record<string, string> = {}
    const put = (
      key: string,
      value: string | number | boolean,
      empty: string | number | boolean = '',
    ) => {
      if (value !== empty && value !== '' && value !== false)
        query[key] = value === true ? '1' : String(value)
    }
    put('status', status.value)
    put('q', search.value)
    put('form', formFilter.value)
    put('owner', ownerFilter.value)
    put('dept', departmentFilter.value)
    put('priority', priorityFilter.value)
    put('overdue', overdueOnly.value)
    put('bucket', bucket.value)
    put('sort', sort.value, '-updated')
    put('size', pageSize.value, 25)
    put('page', pageNo.value, 1)
    put('group', group.value, 'track')
    if (route.query.create) query.create = String(route.query.create)
    router.replace({ query })
  },
)
const forms = useQuery({
  queryKey: ['forms'],
  queryFn: () => api.request<Page<FormTemplate>>('/forms'),
})
interface AvailableProcess {
  id: string
  name: string
  description: string
  version_no: number
  form_id: string
  form_name: string
  required_file_count: number
}
const processes = useQuery({
  queryKey: ['processes', 'available'],
  queryFn: () => api.request<Page<AvailableProcess>>('/processes/available'),
})
// The dialog needs both lists: while the processes are missing, every form looks like one without a process, and the
// person's choice would vanish once they arrive.
const choicesPending = computed(
  () => forms.isPending.value || processes.isPending.value,
)
const choicesError = computed(
  () => forms.error.value ?? processes.error.value,
)
function retryChoices() {
  if (forms.error.value) forms.refetch()
  if (processes.error.value) processes.refetch()
}
const showCreate = ref(false)
const title = ref('')
const formId = ref('')
const processId = ref('')
const payload = ref<Record<string, unknown>>({})
const attached = ref<AttachedFile[]>([])
const uploading = ref(false)
const priority = ref<'low' | 'normal' | 'high' | 'urgent'>('normal')
const errors = ref<Record<string, string>>({})
const error = ref<unknown>(null)
const busy = ref(false)
const intent = ref(newIntent())
const selectedForm = computed(() =>
  forms.data.value?.items.find((form) => form.id === formId.value),
)
const selectedProcess = computed(() =>
  processes.data.value?.items.find((item) => item.id === processId.value),
)
// People start from a process they may use; a form with none of its own still works by its steps.
const standaloneForms = computed(() => {
  const covered = new Set(
    processes.data.value?.items.map((item) => item.form_id),
  )
  return forms.data.value?.items.filter((form) => !covered.has(form.id)) ?? []
})
const choice = computed({
  get: () =>
    processId.value
      ? `process:${processId.value}`
      : formId.value
        ? `form:${formId.value}`
        : '',
  set: (value: string) => {
    const [kind, id] = value.split(':') as [string, string | undefined]
    processId.value = kind === 'process' ? (id ?? '') : ''
    formId.value =
      kind === 'process'
        ? (processes.data.value?.items.find((item) => item.id === id)
            ?.form_id ?? '')
        : (id ?? '')
  },
})
watch(formId, () => {
  payload.value = initialPayload(selectedForm.value?.fields ?? [])
  errors.value = {}
})
watch(
  [
    status,
    search,
    formFilter,
    ownerFilter,
    departmentFilter,
    priorityFilter,
    overdueOnly,
    bucket,
    sort,
    pageSize,
  ],
  () => {
    pageNo.value = 1
  },
)
const canCreate = computed(() => session.can('cases.create'))
function clearFilters() {
  status.value = ''
  typed.value = ''
  search.value = ''
  formFilter.value = ''
  ownerFilter.value = ''
  departmentFilter.value = ''
  priorityFilter.value = ''
  overdueOnly.value = false
  bucket.value = ''
}
const PRIORITY_LABEL: Record<string, string> = {
  urgent: 'Khẩn',
  high: 'Cao',
  normal: 'Bình thường',
  low: 'Thấp',
}
/** The deadline that matters now: the current step's, else the dossier's own. */
function deadlineOf(item: CaseItem): string | null {
  return (
    item.waiting_on?.find((who) => who.due_at)?.due_at ?? item.due_at ?? null
  )
}
const ENDED = new Set(['approved', 'rejected', 'cancelled', 'withdrawn'])
interface Shelf {
  key: string
  label: string
  hint: string
  tone: string
  items: CaseItem[]
  /** "Theo dõi" shelves: the server's whole count and the bucket that opens them in the table. */
  total?: number
  bucket?: string
}
// Same rules and order as bucket_of in the workspace API (GET /cases?bucket=).
const TRACK = [
  { bucket: 'late', key: '1-late', label: 'Quá hạn', hint: 'Đã qua hạn xử lý, cần đôn đốc', tone: 'late' },
  { bucket: 'mine', key: '2-mine', label: 'Cần bạn xử lý', hint: 'Bản nháp của bạn, hồ sơ bị trả lại để sửa', tone: 'mine' },
  { bucket: 'moving', key: '3-moving', label: 'Đang chờ duyệt', hint: 'Đang nằm ở một người duyệt', tone: 'moving' },
  { bucket: 'draft', key: '4-draft', label: 'Nháp và cần sửa', hint: 'Của người khác, chưa trình hoặc bị trả lại', tone: 'draft' },
  { bucket: 'ended', key: '5-ended', label: 'Đã kết thúc', hint: 'Đã duyệt, từ chối, hủy hoặc lưu trữ', tone: 'ended' },
] // prettier-ignore
function trackBucket(item: CaseItem) {
  const ended = ENDED.has(item.status) || !!item.archived_at
  if (!ended && item.overdue) return 'late'
  if (isMyDraft(item)) return 'mine'
  if (['processing', 'pending_workflow_start', 'submitted'].includes(item.status)) return 'moving'
  return ended ? 'ended' : 'draft'
}
// A shelf shows a few folders; the rest are one click away, so a long list never becomes a wall of folders.
const SHELF_SIZE = 8
const opened = ref<string[]>([])
// "Theo dõi" asks the server for each shelf, so each count is the whole list's, not one page's.
const tracking = computed(
  () => view.value === 'folders' && group.value === 'track' && !bucket.value,
)
const trackPages = useQueries({
  queries: computed(() =>
    TRACK.map((shelf) => ({
      queryKey: ['cases', 'shelf', shelf.bucket, status.value, scope.value, overdueOnly.value, sort.value],
      queryFn: () =>
        api.request<CasePage>(
          `/cases${queryString({ ...statusParams.value, ...scope.value, overdue: overdueOnly.value || undefined, sort: sort.value, bucket: shelf.bucket, limit: SHELF_SIZE })}`,
        ),
      enabled: tracking.value,
      placeholderData: (previous: CasePage | undefined) => previous,
    })),
  ), // prettier-ignore
})
const trackTotal = (index: number) => trackPages.value[index]?.data?.total ?? 0
function openBucket(name: string) {
  bucket.value = name
}
const allClosed = computed(() =>
  shelves.value.every((shelf) => closedShelves.value.includes(`${group.value}:${shelf.key}`)),
)
function toggleAll() {
  const keys = shelves.value.map((shelf) => `${group.value}:${shelf.key}`)
  saveClosed(
    allClosed.value
      ? closedShelves.value.filter((k) => !keys.includes(k))
      : [...new Set([...closedShelves.value, ...keys])],
  )
}
/** The page's folders filed into shelves. "Theo dõi" answers "what needs me, what is stuck, what moves". */
const shelves = computed<Shelf[]>(() => {
  if (tracking.value)
    return TRACK.map((shelf, i) => ({
      ...shelf,
      items: trackPages.value[i]?.data?.items ?? [],
      total: trackTotal(i),
    })).filter((shelf) => shelf.total)
  const items = cases.data.value?.items ?? []
  if (group.value === 'none')
    return [{ key: 'all', label: 'Tất cả', hint: '', tone: 'plain', items }]
  const buckets = new Map<string, Shelf>()
  const put = (
    key: string,
    label: string,
    hint: string,
    tone: string,
    item: CaseItem,
  ) => {
    if (!buckets.has(key))
      buckets.set(key, { key, label, hint, tone, items: [] })
    buckets.get(key)!.items.push(item)
  }
  for (const item of items) {
    const ended = ENDED.has(item.status) || !!item.archived_at
    if (group.value === 'track') {
      const shelf = TRACK.find((t) => t.bucket === trackBucket(item))!
      put(shelf.key, shelf.label, shelf.hint, shelf.tone, item)
    } else if (group.value === 'due') {
      const due = deadlineOf(item)
      const days = due
        ? (new Date(due).getTime() - Date.now()) / 86_400_000
        : null
      if (ended) put('5-ended', 'Đã kết thúc', '', 'ended', item)
      else if (item.overdue || (days !== null && days < 0))
        put('1-late', 'Quá hạn', '', 'late', item)
      else if (days !== null && days <= 7)
        put('2-week', 'Trong 7 ngày', '', 'mine', item)
      else if (days !== null) put('3-later', 'Sau 7 ngày', '', 'moving', item)
      else put('4-none', 'Chưa đặt hạn', '', 'draft', item)
    } else if (group.value === 'form') {
      put(
        `f:${item.form_name || '—'}`,
        item.form_name || 'Không rõ loại',
        '',
        'plain',
        item,
      )
    } else {
      put(
        `o:${item.owner_name || '—'}`,
        item.owner_name || 'Không rõ người lập',
        '',
        'plain',
        item,
      )
    }
  }
  return [...buckets.values()].sort((a, b) =>
    group.value === 'track' || group.value === 'due'
      ? a.key.localeCompare(b.key)
      : b.items.length - a.items.length || a.label.localeCompare(b.label, 'vi'),
  )
})
/** One mark per approval step: done, where it is now, returned, or still ahead. */
function stepMarks(item: CaseItem): string[] {
  const p = item.progress
  if (!p?.total) return []
  return Array.from({ length: p.total }, (_, i) =>
    i < p.done
      ? 'done'
      : i === p.done && item.status === 'needs_revision'
        ? 'returned'
        : i === p.done &&
            ['processing', 'pending_workflow_start'].includes(item.status)
          ? 'now'
          : 'ahead',
  )
}
function stepText(item: CaseItem): string {
  const p = item.progress
  if (!p) return item.status === 'draft' ? 'Chưa trình' : ''
  const round = p.round > 1 ? ` · lần trình ${p.round}` : ''
  if (item.status === 'approved')
    return `Đã duyệt đủ ${p.total ?? p.done} bước${round}`
  if (item.status === 'needs_revision')
    return `Bị trả lại ở bước ${p.done + 1}${p.total ? `/${p.total}` : ''}${round}`
  if (ENDED.has(item.status)) return `Dừng sau ${p.done} bước đã duyệt${round}`
  if (p.total) return `Bước ${Math.min(p.done + 1, p.total)}/${p.total}${round}`
  // A process flow has no fixed number of steps: say what was approved, or let the status badge speak.
  return p.done ? `Đã duyệt ${p.done} bước${round}` : ''
}
function openCreate() {
  if (!canCreate.value) return
  // A dialog closed with "discard" starts empty next time.
  title.value = ''
  processId.value = ''
  formId.value = ''
  attached.value = []
  uploading.value = false
  errors.value = {}
  showCreate.value = true
  error.value = null
  intent.value = newIntent()
  priority.value = 'normal'
}
const createDirty = computed(
  () =>
    !!title.value.trim() ||
    !!formId.value ||
    priority.value !== 'normal' ||
    attached.value.length > 0 ||
    uploading.value ||
    JSON.stringify(payload.value) !==
      JSON.stringify(initialPayload(selectedForm.value?.fields ?? [])),
)
useUnsavedGuard(() => showCreate.value && createDirty.value)
const createBlocked = computed(() =>
  !title.value.trim()
    ? 'Nhập tên hồ sơ trước.'
    : !selectedForm.value
      ? 'Chọn quy trình trước.'
      : '',
)
async function closeCreate() {
  if (!busy.value && (await confirmDiscard(createDirty.value))) {
    showCreate.value = false
    if (route.query.create) router.replace('/cases')
  }
}
watch(
  () => route.query.create,
  (value) => {
    if (value && !showCreate.value) openCreate()
  },
  { immediate: true },
)
async function create() {
  if (busy.value || createBlocked.value || !selectedForm.value) return
  errors.value = validatePayload(selectedForm.value.fields, payload.value)
  if (Object.keys(errors.value).length) return
  busy.value = true
  error.value = null
  try {
    const item = await api.request<CaseItem>('/cases', {
      method: 'POST',
      headers: { 'Idempotency-Key': intent.value },
      body: JSON.stringify({
        title: title.value,
        form_id: formId.value,
        process_id: processId.value || null,
        payload: payload.value,
        file_ids: attached.value.map((file) => file.id),
        priority: priority.value,
      } satisfies components['schemas']['CaseCreate']),
    })
    await queryClient.invalidateQueries({ queryKey: ['cases'] })
    showCreate.value = false
    toast.success('Đã tạo hồ sơ nháp. Kiểm tra lại rồi bấm “Chuyển duyệt”.')
    await router.push(`/cases/${item.id}`)
  } catch (cause) {
    error.value = cause
  } finally {
    busy.value = false
  }
}
</script>
<template>
  <h1 class="sr-only">Hồ sơ</h1>
  <section class="card">
    <div class="toolbar">
      <div class="tab-scroller" :class="{ 'more-left': tabsLeft, 'more-right': tabsRight }">
      <button
        v-show="tabsLeft"
        type="button"
        class="icon-button tab-arrow left"
        aria-label="Xem các tab phía trước"
        title="Xem các tab phía trước"
        @click="scrollTabs(-1)"
      >
        <ChevronLeft :size="18" />
      </button>
      <div
        ref="tabStrip"
        class="tabs"
        role="tablist"
        aria-label="Trạng thái hồ sơ"
        @scroll.passive="measureTabs"
        @wheel="wheelTabs"
      >
        <button
          v-for="tab in TABS"
          :key="tab.value"
          class="tab"
          role="tab"
          :aria-selected="status === tab.value"
          :class="{ active: status === tab.value }"
          @click="
            (event) => {
              status = tab.value
              ;(event.currentTarget as HTMLElement).scrollIntoView({ block: 'nearest', inline: 'nearest', behavior: 'smooth' })
            }
          "
        >
          {{ tab.label
          }}<span v-if="tab.count() !== undefined" class="tab-count">{{
            tab.count()
          }}</span>
        </button>
      </div>
      <button
        v-show="tabsRight"
        type="button"
        class="icon-button tab-arrow right"
        aria-label="Xem các tab phía sau"
        title="Xem các tab phía sau"
        @click="scrollTabs(1)"
      >
        <ChevronRight :size="18" />
      </button>
      </div>
      <button
        v-if="canCreate"
        class="button small toolbar-create"
        @click="openCreate"
      >
        <FilePlus2 :size="16" />Tạo hồ sơ
      </button>
    </div>
    <div class="filter-bar">
      <label class="search-box"
        ><Search :size="17" /><input
          v-model="typed"
          type="search"
          placeholder="Tìm hồ sơ…"
          aria-label="Tìm hồ sơ"
      /></label>
      <button
        type="button"
        class="filter-toggle"
        :aria-expanded="filtersOpen"
        @click="filtersOpen = !filtersOpen"
      >
        <SlidersHorizontal :size="15" />Bộ lọc<span
          v-if="activeFilters"
          class="tab-count"
          >{{ activeFilters }}</span
        >
      </button>
      <div class="filter-fields" :class="{ open: filtersOpen }">
        <label class="filter">
          <span class="sr-only">Loại hồ sơ</span>
          <select v-model="formFilter" aria-label="Loại hồ sơ">
            <option value="">Mọi loại hồ sơ</option>
            <option
              v-for="form in summary.data.value?.forms"
              :key="form.id"
              :value="form.id"
            >
              {{ form.name }} ({{ form.count }})
            </option>
          </select>
        </label>
        <label class="filter">
          <span class="sr-only">Người lập</span>
          <select v-model="ownerFilter" aria-label="Người lập">
            <option value="">Mọi người lập</option>
            <option value="me">Do tôi lập ({{ counts.mine ?? 0 }})</option>
            <option
              v-for="owner in summary.data.value?.owners"
              :key="owner.id"
              :value="owner.id"
            >
              {{ owner.name }} ({{ owner.count }})
            </option>
          </select>
        </label>
        <label
          v-if="(summary.data.value?.departments.length ?? 0) > 1"
          class="filter"
        >
          <span class="sr-only">Phòng</span>
          <select v-model="departmentFilter" aria-label="Phòng">
            <option value="">Mọi phòng</option>
            <option
              v-for="dept in summary.data.value?.departments"
              :key="dept.id"
              :value="dept.id"
            >
              {{ dept.name }} ({{ dept.count }})
            </option>
          </select>
        </label>
        <label class="filter">
          <span class="sr-only">Mức độ</span>
          <select v-model="priorityFilter" aria-label="Mức độ">
            <option value="">Mọi mức độ</option>
            <option value="urgent">Khẩn</option>
            <option value="high">Cao</option>
            <option value="normal">Bình thường</option>
            <option value="low">Thấp</option>
          </select>
        </label>
        <label class="filter check" :class="{ on: overdueOnly }">
          <input v-model="overdueOnly" type="checkbox" />Quá hạn<span
            v-if="counts.overdue"
            class="tab-count danger"
            >{{ counts.overdue }}</span
          >
        </label>
      </div>
      <button
        v-if="filtered"
        type="button"
        class="link-button"
        @click="clearFilters"
      >
        <X :size="14" />Bỏ bộ lọc
      </button>
      <span class="filter-total" aria-live="polite">
        <template v-if="total"
          >{{ shownFrom }}–{{ shownTo }} trong <strong>{{ total }}</strong> hồ
          sơ</template
        >
      </span>
      <div class="view-switch" role="group" aria-label="Cách xem">
        <button
          type="button"
          :class="{ active: view === 'folders' }"
          :aria-pressed="view === 'folders'"
          aria-label="Xem dạng tập hồ sơ"
          title="Xem dạng tập hồ sơ"
          @click="chooseView('folders')"
        >
          <Grid2X2 :size="17" /></button
        ><button
          type="button"
          :class="{ active: view === 'table' }"
          :aria-pressed="view === 'table'"
          aria-label="Xem dạng bảng"
          title="Xem dạng bảng"
          @click="chooseView('table')"
        >
          <List :size="17" />
        </button>
      </div>
    </div>
    <p v-if="bucket" class="bucket-note">
      Đang xem cả kệ
      <strong>{{ TRACK.find((t) => t.bucket === bucket)?.label ?? bucket }}</strong>
      <button type="button" class="button small ghost" @click="bucket = ''">
        <X :size="14" aria-hidden="true" />Bỏ lọc kệ
      </button>
    </p>
    <StatePanel
      :loading="cases.isPending.value"
      :error="cases.error.value"
      :empty="cases.data.value?.items.length === 0"
      :title="
        status || filtered ? 'Không có hồ sơ phù hợp' : 'Tạo hồ sơ đầu tiên'
      "
      :description="
        status || filtered
          ? 'Đổi bộ lọc, tìm bằng từ khác, hoặc bỏ bộ lọc để xem tất cả.'
          : 'Hồ sơ là đề nghị cần người có thẩm quyền duyệt: chọn mẫu, điền thông tin, đính kèm tài liệu rồi chuyển duyệt.'
      "
      @retry="cases.refetch()"
      ><button
        v-if="status || filtered"
        class="button small secondary"
        @click="clearFilters"
      >
        Xóa bộ lọc</button
      ><button v-else-if="canCreate" class="button small" @click="openCreate">
        <FilePlus2 :size="16" />Tạo hồ sơ
      </button></StatePanel
    >
    <div
      v-if="view === 'folders' && cases.data.value?.items.length"
      class="cabinet"
      :class="{ busy: cases.isFetching.value }"
    >
      <div class="cabinet-bar" role="group" aria-label="Xếp tập hồ sơ theo">
        <span class="cabinet-label">Xếp theo</span>
        <button
          v-for="option in GROUPINGS"
          :key="option.value"
          type="button"
          class="cabinet-option"
          :class="{ active: group === option.value }"
          :aria-pressed="group === option.value"
          @click="group = option.value"
        >
          {{ option.label }}
        </button>
        <button type="button" class="cabinet-option cabinet-all" @click="toggleAll">
          <ChevronsDownUp v-if="!allClosed" :size="14" aria-hidden="true" /><ChevronsUpDown
            v-else
            :size="14"
            aria-hidden="true"
          />{{ allClosed ? 'Mở tất cả' : 'Thu gọn tất cả' }}
        </button>
      </div>
      <div v-if="tracking" class="track-kpis" role="group" aria-label="Số hồ sơ theo từng kệ">
        <button
          v-for="(shelf, i) in TRACK"
          :key="shelf.bucket"
          type="button"
          class="kpi"
          :class="`shelf-${shelf.tone}`"
          :title="`${shelf.hint}. Mở cả kệ trong bảng`"
          @click="openBucket(shelf.bucket)"
        >
          <span class="kpi-label">{{ shelf.label }}</span
          ><strong class="kpi-num">{{ trackTotal(i) }}</strong>
        </button>
        <div class="track-bar" aria-hidden="true">
          <span
            v-for="(shelf, i) in TRACK"
            :key="shelf.bucket"
            :class="`shelf-${shelf.tone}`"
            :style="{ flexGrow: trackTotal(i) }"
          />
        </div>
      </div>
      <section
        v-for="shelf in shelves"
        :key="shelf.key"
        class="shelf"
        :class="`shelf-${shelf.tone}`"
      >
        <h2 v-if="group !== 'none'" class="shelf-head">
          <button
            type="button"
            :aria-expanded="!closedShelves.includes(`${group}:${shelf.key}`)"
            @click="toggleShelf(`${group}:${shelf.key}`)"
          >
            <ChevronDown
              :size="16"
              class="shelf-chevron"
              aria-hidden="true"
            /><span class="shelf-name">{{ shelf.label }}</span
            ><span class="shelf-count">{{ shelf.total ?? shelf.items.length }}</span
            ><small v-if="shelf.hint" class="shelf-hint">{{
              shelf.hint
            }}</small>
          </button>
        </h2>
        <ul
          v-show="!closedShelves.includes(`${group}:${shelf.key}`)"
          class="folders"
        >
          <li
            v-for="item in opened.includes(shelf.key) ? shelf.items : shelf.items.slice(0, SHELF_SIZE)"
            :key="item.id"
            class="folder"
            :class="[
              `tone-${caseTone(item.status, item.archived_at)}`,
              { overdue: item.overdue && !ENDED.has(item.status) },
            ]"
          >
            <span class="folder-tab mono">{{ item.code }}</span>
            <div class="folder-body">
              <div class="folder-top">
                <span class="folder-form" :title="item.form_name">{{
                  item.form_name || 'Hồ sơ'
                }}</span>
                <span
                  v-if="item.priority === 'urgent' || item.priority === 'high'"
                  class="folder-flag"
                  :class="item.priority"
                  ><Flame :size="12" />{{
                    item.priority === 'urgent' ? 'Khẩn' : 'Cao'
                  }}</span
                >
              </div>
              <RouterLink
                :to="`/cases/${item.id}`"
                class="folder-title"
                :title="item.title"
                >{{ item.title }}</RouterLink
              >
              <div class="folder-progress">
                <span
                  v-if="stepMarks(item).length"
                  class="steps"
                  aria-hidden="true"
                  ><span
                    v-for="(mark, i) in stepMarks(item)"
                    :key="i"
                    class="step"
                    :class="mark"
                /></span>
                <span class="step-text">{{ stepText(item) }}</span>
                <StatusBadge
                  v-if="
                    !stepText(item) || !item.progress || ENDED.has(item.status)
                  "
                  :status="item.status"
                  class="folder-badge"
                />
              </div>
              <div class="folder-holder">
                <template v-if="item.waiting_on?.length">
                  <span class="holder-who" :title="item.waiting_on[0]!.label"
                    >Đang ở
                    <strong>{{
                      item.waiting_on[0]!.name || 'chưa có người nhận'
                    }}</strong
                    ><template v-if="item.waiting_on.length > 1">
                      +{{ item.waiting_on.length - 1 }}</template
                    ></span
                  >
                  <span
                    v-if="item.waiting_on[0]!.due_at"
                    class="holder-due"
                    :class="{ late: isPast(item.waiting_on[0]!.due_at) }"
                    ><CalendarClock :size="12" />{{
                      formatDate(item.waiting_on[0]!.due_at)
                    }}</span
                  >
                </template>
                <div v-else-if="isMyDraft(item)" class="inline-actions">
                  <RouterLink
                    :to="`/cases/${item.id}?action=edit`"
                    class="mini secondary"
                    ><Pencil :size="13" />Soạn</RouterLink
                  ><RouterLink
                    :to="`/cases/${item.id}?action=submit`"
                    class="mini"
                    ><Send :size="13" />Trình</RouterLink
                  >
                </div>
                <span
                  v-else-if="item.status === 'pending_workflow_start'"
                  class="holder-who"
                  >Đang chuyển tới người duyệt…</span
                >
                <span
                  v-else-if="deadlineOf(item) && !ENDED.has(item.status)"
                  class="holder-due"
                  :class="{ late: item.overdue }"
                  ><CalendarClock :size="12" />Hạn
                  {{ formatDate(deadlineOf(item)!) }}</span
                >
              </div>
              <footer class="folder-foot">
                <span class="folder-owner" :title="item.owner_name"
                  ><span class="folder-avatar" aria-hidden="true">{{
                    initialsOf(item.owner_name)
                  }}</span
                  >{{ item.owner_name || '—' }}</span
                >
                <span
                  v-if="item.file_ids?.length"
                  class="folder-meta"
                  :title="`${item.file_ids.length} tài liệu`"
                  ><Paperclip :size="12" />{{ item.file_ids.length }}</span
                >
                <span class="folder-meta">{{
                  formatDate(item.updated_at || item.created_at)
                }}</span>
              </footer>
            </div>
          </li>
        </ul>
        <p
          v-if="
            !closedShelves.includes(`${group}:${shelf.key}`) &&
            (shelf.bucket
              ? shelf.total! > shelf.items.length
              : shelf.items.length > SHELF_SIZE && !opened.includes(shelf.key))
          "
          class="shelf-more"
        >
          <button
            v-if="shelf.bucket"
            type="button"
            class="button small secondary"
            @click="openBucket(shelf.bucket)"
          >
            Xem cả {{ shelf.total }} hồ sơ trong bảng<ArrowRight :size="15" aria-hidden="true" />
          </button>
          <button v-else type="button" class="button small secondary" @click="opened.push(shelf.key)">
            Hiện thêm {{ shelf.items.length - SHELF_SIZE }} hồ sơ
          </button>
        </p>
      </section>
    </div>
    <div
      v-else-if="cases.data.value?.items.length"
      class="table-wrap data-table"
      :class="{ busy: cases.isFetching.value }"
    >
      <table>
        <thead>
          <tr>
            <th
              v-for="col in [
                { key: 'number', label: 'Mã', cls: 'col-code' },
                { key: 'title', label: 'Hồ sơ', cls: 'col-title' },
                { key: '', label: 'Người lập', cls: 'col-owner' },
                { key: '', label: 'Trạng thái', cls: 'col-status' },
                { key: '', label: 'Đang chờ', cls: 'col-waiting' },
                { key: 'due', label: 'Hạn', cls: 'col-due' },
                { key: 'updated', label: 'Cập nhật', cls: 'col-updated' },
              ]"
              :key="col.label"
              :class="col.cls"
              :aria-sort="col.key ? sortState(col.key) : undefined"
              scope="col"
            >
              <button
                v-if="col.key"
                type="button"
                class="sort-button"
                @click="sortBy(col.key)"
              >
                {{ col.label
                }}<ArrowUp
                  v-if="sortState(col.key) === 'ascending'"
                  :size="13"
                /><ArrowDown
                  v-else-if="sortState(col.key) === 'descending'"
                  :size="13"
                /><ArrowUpDown v-else :size="13" class="sort-idle" />
              </button>
              <template v-else>{{ col.label }}</template>
            </th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="item in cases.data.value.items"
            :key="item.id"
            :class="{ overdue: item.overdue }"
          >
            <td class="col-code mono">{{ item.code }}</td>
            <td class="col-title">
              <RouterLink
                :to="`/cases/${item.id}`"
                class="row-link"
                :title="item.title"
                >{{ item.title }}</RouterLink
              >
              <span class="row-sub"
                ><span
                  v-if="item.priority === 'urgent' || item.priority === 'high'"
                  class="flag"
                  :class="item.priority"
                  >{{ PRIORITY_LABEL[item.priority] }}</span
                >{{ item.form_name || 'Hồ sơ'
                }}<template v-if="item.file_ids?.length">
                  · <Paperclip :size="12" />{{ item.file_ids.length }}</template
                ></span
              >
            </td>
            <td class="col-owner">
              <span class="cell-line" :title="item.owner_name">{{
                item.owner_name || '—'
              }}</span>
            </td>
            <td class="col-status"><StatusBadge :status="item.status" /></td>
            <td class="col-waiting">
              <template v-if="item.waiting_on?.length">
                <span
                  class="who"
                  :title="
                    item.waiting_on
                      .map((w) => `${w.name} (${w.label})`)
                      .join(', ')
                  "
                  >{{ item.waiting_on[0]!.name || 'Chưa có người nhận'
                  }}<span v-if="item.waiting_on.length > 1" class="more"
                    >+{{ item.waiting_on.length - 1 }}</span
                  ></span
                ><span class="row-sub">{{ item.waiting_on[0]!.label }}</span>
              </template>
              <div v-else-if="isMyDraft(item)" class="inline-actions">
                <RouterLink
                  :to="`/cases/${item.id}?action=edit`"
                  class="mini secondary"
                  ><Pencil :size="13" />Soạn</RouterLink
                ><RouterLink
                  :to="`/cases/${item.id}?action=submit`"
                  class="mini"
                  ><Send :size="13" />Trình</RouterLink
                >
              </div>
              <span
                v-else-if="item.status === 'pending_workflow_start'"
                class="muted"
                >Đang chuyển duyệt…</span
              >
              <span v-else class="muted">—</span>
            </td>
            <td class="col-due nowrap">
              <template v-if="deadlineOf(item)"
                ><span :class="{ 'overdue-text': item.overdue }">{{
                  formatDate(deadlineOf(item))
                }}</span
                ><span v-if="item.overdue" class="row-sub overdue-text"
                  >Quá hạn</span
                ></template
              ><span v-else class="muted">—</span>
            </td>
            <td class="col-updated muted nowrap">
              {{ formatDate(item.updated_at || item.created_at, true) }}
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <nav
      v-if="total > PAGE_SIZES[0]!"
      class="pager"
      aria-label="Phân trang hồ sơ"
    >
      <label class="pager-size"
        >Mỗi trang
        <select v-model.number="pageSize" aria-label="Số hồ sơ mỗi trang">
          <option v-for="size in PAGE_SIZES" :key="size" :value="size">
            {{ size }}
          </option>
        </select></label
      >
      <span class="pager-pos">Trang {{ pageNo }} / {{ pageCount }}</span>
      <button
        class="button secondary small"
        :disabled="pageNo <= 1"
        @click="pageNo -= 1"
      >
        <ChevronLeft :size="15" />Trước</button
      ><button
        class="button secondary small"
        :disabled="pageNo >= pageCount"
        @click="pageNo += 1"
      >
        Sau<ChevronRight :size="15" />
      </button>
    </nav>
  </section>
  <ModalDialog v-if="showCreate" title="Tạo hồ sơ mới" wide @close="closeCreate"
    ><div v-if="error" class="notice error error-inline" role="alert">
      <div>
        {{ errorText(error)
        }}<code v-if="error instanceof ApiError && error.traceId">{{
          error.traceId
        }}</code>
      </div>
    </div>
    <StatePanel
      v-if="choicesPending || choicesError"
      :loading="choicesPending"
      :error="choicesError"
      @retry="retryChoices"
    />
    <div
      v-else-if="forms.data.value?.items.length === 0"
      class="notice warning"
    >
      Chưa có biểu mẫu đã phát hành. Nhờ lãnh đạo phòng hoặc ban giám đốc tạo
      mẫu trong Thiết lập trước.
    </div>
    <form v-else @submit.prevent="create">
      <div class="stack">
        <div class="form-grid">
          <div class="field full-width">
            <label for="case-title"
              >Tên hồ sơ<span class="required"> *</span></label
            ><input
              id="case-title"
              v-model="title"
              required
              maxlength="255"
              autofocus
              placeholder="Ví dụ: Đề nghị phê duyệt kế hoạch công tác"
            />
          </div>
          <div class="field full-width">
            <label for="case-form"
              >Quy trình<span class="required"> *</span></label
            ><select id="case-form" v-model="choice" required>
              <option value="">Chọn quy trình</option>
              <optgroup
                v-if="processes.data.value?.items.length"
                label="Quy trình nghiệp vụ"
              >
                <option
                  v-for="item in processes.data.value.items"
                  :key="item.id"
                  :value="`process:${item.id}`"
                >
                  {{ item.name }}
                </option>
              </optgroup>
              <optgroup
                v-if="standaloneForms.length"
                label="Biểu mẫu chưa có quy trình"
              >
                <option
                  v-for="form in standaloneForms"
                  :key="form.id"
                  :value="`form:${form.id}`"
                >
                  {{ form.name }}
                </option>
              </optgroup></select
            ><small v-if="selectedProcess"
              >{{
                selectedProcess.description || selectedForm?.description
              }}
              Biểu mẫu “{{ selectedProcess.form_name }}”, phiên bản
              {{ selectedProcess.version_no
              }}<template v-if="selectedProcess.required_file_count">
                · cần ít nhất {{ selectedProcess.required_file_count }} tài
                liệu</template
              >.</small
            ><small v-else-if="selectedForm?.description">{{
              selectedForm.description
            }}</small>
          </div>
        </div>
        <div class="form-grid">
          <div class="field">
            <label for="case-priority">Mức độ</label
            ><select id="case-priority" v-model="priority">
              <option value="low">Thấp</option>
              <option value="normal">Bình thường</option>
              <option value="high">Cao</option>
              <option value="urgent">Khẩn</option>
            </select>
          </div>
        </div>
        <template v-if="selectedForm"
          ><hr class="divider case-divider" />
          <div>
            <span class="eyebrow">THÔNG TIN HỒ SƠ</span
            ><SchemaForm
              v-model="payload"
              :fields="selectedForm.fields"
              :errors="errors"
              :disabled="busy"
            />
          </div>
          <div>
            <span class="eyebrow">TÀI LIỆU ĐÍNH KÈM</span>
            <CaseFilesField
              v-model="attached"
              v-model:uploading="uploading"
              :disabled="busy"
            />
          </div>
          <div class="notice">
            <Files :size="19" /><span
              >Hồ sơ được lưu dưới dạng <strong>bản nháp</strong>. Bạn có thể
              kiểm tra lại trước khi chuyển duyệt.</span
            >
          </div></template
        >
      </div>
      <div class="form-actions">
        <button
          class="button secondary"
          type="button"
          :disabled="busy"
          @click="closeCreate"
        >
          Hủy</button
        ><button
          class="button"
          :disabled="busy || uploading || !!createBlocked"
          :title="createBlocked"
        >
          {{ busy ? 'Đang tạo…' : 'Tạo bản nháp' }}
        </button>
      </div>
    </form></ModalDialog
  >
</template>
<style scoped>
/* A long list is read as a table: one line per dossier, columns that line up, a sticky header, totals in view. */
.tab-count {
  margin-left: 6px;
  padding: 0 6px;
  border-radius: 999px;
  background: var(--surface-3);
  color: var(--muted);
  font-size: 12px;
  font-variant-numeric: tabular-nums;
}
.tab.active .tab-count {
  background: var(--surface);
  color: inherit;
}
.tab-count.danger {
  background: var(--red-soft);
  color: var(--red-ink);
}
.filter-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2) var(--space-3);
  padding: var(--space-3) var(--space-5);
  border-bottom: 1px solid var(--border);
  background: var(--surface-2);
}
.filter select {
  height: 34px;
  max-width: 230px;
  padding: 0 28px 0 10px;
  border: 1px solid var(--border);
  border-radius: 8px;
  background-color: var(--surface);
  font-size: 14px;
}
.filter.check {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 34px;
  padding: 0 10px;
  border: 1px solid var(--border);
  border-radius: 8px;
  background: var(--surface);
  font-size: 14px;
  cursor: pointer;
}
.filter.check.on {
  border-color: var(--red-line);
  background: var(--red-soft);
  color: var(--red-ink);
}
.link-button {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  border: 0;
  background: none;
  color: var(--teal-ink);
  font: inherit;
  font-size: 14px;
  cursor: pointer;
}
.link-button:hover {
  text-decoration: underline;
}
.filter-total {
  margin-left: auto;
  color: var(--muted);
  font-size: 14px;
  font-variant-numeric: tabular-nums;
}
.data-table {
  max-height: calc(100vh - 290px);
  overflow: auto;
}
.data-table.busy {
  opacity: 0.6;
}
.data-table table {
  table-layout: fixed;
  min-width: 980px;
}
.data-table thead th {
  position: sticky;
  top: 0;
  z-index: 1;
  background: var(--surface-2);
  font-size: 12.5px;
}
.data-table td {
  padding-top: 9px;
  padding-bottom: 9px;
  vertical-align: top;
  font-size: 14px;
}
.data-table tbody tr:hover {
  background: var(--surface-2);
}
.data-table tbody tr.overdue td:first-child {
  box-shadow: inset 3px 0 0 var(--red-ink);
}
.col-code {
  width: 104px;
  font-size: 13px;
  white-space: nowrap;
}
.col-title {
  width: auto;
}
.col-owner {
  width: 140px;
}
.col-status {
  width: 124px;
}
.col-waiting {
  width: 176px;
}
.col-due {
  width: 104px;
}
.col-updated {
  width: 146px;
}
.col-title .row-link,
.cell-line,
.col-waiting .who {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.col-title .row-link {
  font-weight: 600;
}
.row-sub {
  display: flex;
  align-items: center;
  gap: 4px;
  overflow: hidden;
  color: var(--muted);
  font-size: 12.5px;
  white-space: nowrap;
  text-overflow: ellipsis;
}
.flag {
  padding: 0 6px;
  border-radius: 4px;
  font-size: 11.5px;
  font-weight: 600;
}
.flag.urgent {
  background: var(--red-soft);
  color: var(--red-ink);
}
.flag.high {
  background: var(--amber-soft);
  color: var(--amber-ink);
}
.who .more {
  margin-left: 6px;
  color: var(--muted);
  font-size: 12px;
}
.sort-button {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 0;
  border: 0;
  background: none;
  color: inherit;
  font: inherit;
  letter-spacing: inherit;
  text-transform: inherit;
  cursor: pointer;
}
.sort-button:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}
.sort-idle {
  opacity: 0.35;
}
/* Status tabs and the create button share one row: tabs that do not fit scroll sideways instead of
   dropping a lone tab onto a second line and the button onto a third. */
.toolbar {
  flex-wrap: nowrap;
  padding-block: var(--space-3);
}
.tab-scroller {
  position: relative;
  display: flex;
  align-items: center;
  flex: 1 1 auto;
  min-width: 0;
}
.toolbar .tabs {
  flex: 1 1 auto;
  min-width: 0;
  flex-wrap: nowrap;
  overflow-x: auto;
  padding: 2px;
  scrollbar-width: none;
  overscroll-behavior-x: contain;
  scroll-snap-type: x proximity;
}
/* Fade only the edge that still hides tabs, under the arrow that reveals them. */
.more-right .tabs {
  mask-image: linear-gradient(to right, #000 calc(100% - 56px), transparent);
}
.more-left .tabs {
  mask-image: linear-gradient(to left, #000 calc(100% - 56px), transparent);
}
.more-left.more-right .tabs {
  mask-image: linear-gradient(to right, transparent, #000 56px, #000 calc(100% - 56px), transparent);
}
.tab-arrow {
  position: absolute;
  z-index: 1;
  top: 50%;
  transform: translateY(-50%);
  width: 32px;
  height: 32px;
  border: 1px solid var(--border);
  border-radius: 999px;
  background: var(--surface);
  color: var(--navy);
  box-shadow: var(--shadow-sm);
}
.tab-arrow:hover {
  background: var(--teal-soft);
  color: var(--teal-ink);
}
.tab-arrow.left {
  left: 0;
}
.tab-arrow.right {
  right: 0;
}
.toolbar .tabs::-webkit-scrollbar {
  display: none;
}
.toolbar .tab {
  flex: none;
  padding-inline: 12px;
  scroll-snap-align: start;
}
.toolbar-create {
  flex: none;
  margin-left: auto;
}
.filter-bar .search-box {
  min-width: 220px;
  height: 34px;
}
.filter-bar .view-switch {
  margin-left: var(--space-2);
}
.inline-actions {
  display: flex;
  gap: 6px;
}
.mini {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  height: 26px;
  padding: 0 9px;
  border: 1px solid var(--teal-ink);
  border-radius: 6px;
  background: var(--teal-ink);
  color: var(--on-teal);
  font-size: 12.5px;
  font-weight: 600;
  text-decoration: none;
  white-space: nowrap;
}
.mini.secondary {
  border-color: var(--border);
  background: var(--surface);
  color: var(--text);
}
.pager {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: var(--space-3);
  padding: var(--space-3) var(--space-5);
  border-top: 1px solid var(--border);
  font-size: 14px;
}
.pager-size {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-right: auto;
  color: var(--muted);
}
.pager-size select {
  height: 30px;
  padding: 0 24px 0 8px;
  border: 1px solid var(--border);
  border-radius: 6px;
}
.pager-pos {
  color: var(--muted);
  font-variant-numeric: tabular-nums;
}
.filter-fields {
  display: contents;
}
.filter-toggle {
  display: none;
}
@media (max-width: 760px) {
  .filter-bar .search-box {
    flex: 1;
    min-width: 0;
  }
  .filter-toggle {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    height: 34px;
    padding: 0 12px;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--surface);
    font: inherit;
    font-size: 14px;
  }
  .filter-fields {
    display: none;
  }
  .filter-fields.open {
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
    width: 100%;
  }
  .filter-total {
    width: 100%;
    margin-left: 0;
  }
  .filter select {
    max-width: 100%;
  }
}
.toolbar-end {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  flex-wrap: wrap;
}
.view-switch {
  display: inline-flex;
  padding: 3px;
  border: 1px solid var(--border);
  border-radius: 10px;
  background: var(--surface-2);
}
.view-switch button {
  display: grid;
  place-items: center;
  width: 34px;
  height: 30px;
  border: 0;
  border-radius: 7px;
  background: none;
  color: var(--muted);
  cursor: pointer;
}
.view-switch button.active {
  background: var(--surface);
  color: var(--teal-ink);
  box-shadow: 0 1px 3px rgb(15 23 42 / 12%);
}
.view-switch button:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}
/* Each dossier is a folder: a tab with its number, a cover tinted by where it stands, and the
   edge of the papers inside showing underneath. */
/* The cabinet: shelves of folders. A folder keeps its tab and the sheets peeking out below; colour says where it
   stands, the row of marks says how far it got, and "Đang ở" says who holds it now. */
.cabinet {
  padding: 0 var(--space-5) var(--space-6);
  transition: opacity 0.15s;
}
.cabinet.busy {
  opacity: 0.6;
}
.cabinet-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  padding: 14px 0 4px;
}
.cabinet-label {
  margin-right: 4px;
  color: var(--muted);
  font-size: 13.5px;
}
.cabinet-option {
  height: 30px;
  padding: 0 12px;
  border: 1px solid var(--border);
  border-radius: 999px;
  background: var(--surface);
  color: var(--text);
  font: inherit;
  font-size: 13.5px;
  cursor: pointer;
}
.cabinet-option:hover {
  border-color: var(--navy);
}
.cabinet-option.active {
  border-color: var(--navy);
  background: var(--navy);
  color: var(--on-navy);
}
.cabinet-option:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}
.shelf,
.kpi,
.track-bar > span {
  --shelf-ink: var(--muted);
}
.shelf {
  margin-top: 18px;
  padding: 2px 14px 12px;
  border: 1px solid var(--border-soft);
  border-top: 3px solid var(--shelf-ink);
  border-radius: 10px;
  background: color-mix(in srgb, var(--shelf-ink) 4%, var(--surface));
}
/* "Theo dõi" at a glance: one tile per shelf, and the shares as one bar (SmartMeet's thanh tỉ lệ). */
.track-kpis {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(130px, 1fr));
  gap: 10px;
  margin-top: 14px;
}
.kpi {
  display: grid;
  gap: 2px;
  padding: 10px 12px;
  border: 1px solid var(--border);
  border-top: 3px solid var(--shelf-ink);
  border-radius: 10px;
  background: var(--surface);
  color: var(--navy);
  font: inherit;
  text-align: left;
  cursor: pointer;
}
.kpi:hover {
  border-color: var(--shelf-ink);
}
.kpi:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}
.kpi-label {
  color: var(--muted);
  font-size: 13px;
}
.kpi-num {
  color: var(--shelf-ink);
  font-size: 22px;
  font-variant-numeric: tabular-nums;
}
.track-bar {
  display: flex;
  grid-column: 1 / -1;
  gap: 2px;
  height: 6px;
  overflow: hidden;
  border-radius: 999px;
  background: var(--surface-3);
}
.track-bar > span {
  flex-basis: 0;
  background: var(--shelf-ink);
}
.shelf-more {
  margin: 14px 0 0;
}
.cabinet-all {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  margin-left: auto;
}
.bucket-note {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin: 0 0 10px;
  color: var(--ink-2);
}
.shelf-late {
  --shelf-ink: var(--red-ink);
}
.shelf-mine {
  --shelf-ink: var(--amber-ink);
}
.shelf-moving {
  --shelf-ink: var(--teal-ink);
}
.shelf-ended {
  --shelf-ink: var(--green-ink);
}
.shelf-head {
  margin: 0;
  border-bottom: 2px solid
    color-mix(in srgb, var(--shelf-ink) 35%, var(--border));
}
.shelf-head button {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 8px;
  width: 100%;
  padding: 6px 2px 8px;
  border: 0;
  background: none;
  color: inherit;
  font: inherit;
  text-align: left;
  cursor: pointer;
}
.shelf-head button:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
  border-radius: 6px;
}
.shelf-chevron {
  align-self: center;
  color: var(--muted);
  transition: transform 0.15s;
}
.shelf-head button[aria-expanded='false'] .shelf-chevron {
  transform: rotate(-90deg);
}
.shelf-name {
  color: var(--shelf-ink);
  font-size: 15px;
  font-weight: 700;
}
.shelf-count {
  min-width: 22px;
  padding: 0 7px;
  border-radius: 999px;
  background: color-mix(in srgb, var(--shelf-ink) 12%, var(--surface));
  color: var(--shelf-ink);
  font-size: 12.5px;
  font-weight: 700;
  text-align: center;
  font-variant-numeric: tabular-nums;
}
.shelf-hint {
  color: var(--muted);
  font-size: 13px;
  font-weight: 400;
}
.folders {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 30px 16px;
  margin: 0;
  padding: 30px 0 6px;
  list-style: none;
}
.folder {
  --tone-ink: var(--muted);
  --tone-soft: var(--surface-3);
  --tone-line: var(--border);
  position: relative;
  display: flex;
  min-width: 0;
}
.tone-moving {
  --tone-ink: var(--teal-ink);
  --tone-soft: var(--teal-soft);
  --tone-line: var(--teal-line);
}
.tone-attention {
  --tone-ink: var(--amber-ink);
  --tone-soft: var(--amber-soft);
  --tone-line: var(--amber-line);
}
.tone-done {
  --tone-ink: var(--green-ink);
  --tone-soft: var(--green-soft);
  --tone-line: var(--green-line);
}
.tone-stopped {
  --tone-ink: var(--red-ink);
  --tone-soft: var(--red-soft);
  --tone-line: var(--red-line);
}
.folder-tab {
  position: absolute;
  top: -19px;
  left: 0;
  z-index: 1;
  max-width: 60%;
  height: 20px;
  padding: 2px 14px 0 12px;
  border: 1px solid var(--tone-line);
  border-bottom: 0;
  border-radius: 9px 14px 0 0;
  background: var(--tone-soft);
  color: var(--tone-ink);
  font-size: 0.75rem;
  font-weight: 600;
  line-height: 17px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.folder-body {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 8px;
  width: 100%;
  min-width: 0;
  padding: 12px 14px 10px;
  border: 1px solid var(--tone-line);
  border-top: 4px solid var(--tone-line);
  border-radius: 0 12px 12px 12px;
  background: var(--surface);
  /* Two sheets peeking out below the cover: the folder, not a card. */
  box-shadow:
    0 4px 0 -1px var(--surface),
    0 4px 0 0 var(--border),
    0 8px 0 -2px var(--surface),
    0 8px 0 -1px var(--border);
  transition: transform 0.15s;
}
.folder.overdue .folder-body {
  border-left: 3px solid var(--red-ink);
}
.folder:hover .folder-body,
.folder:focus-within .folder-body,
.folder:hover .folder-tab,
.folder:focus-within .folder-tab {
  transform: translateY(-2px);
  transition: transform 0.15s;
}
.folder-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  min-height: 18px;
}
.folder-form {
  min-width: 0;
  overflow: hidden;
  color: var(--tone-ink);
  font-size: 12.5px;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.folder-flag {
  display: inline-flex;
  flex-shrink: 0;
  align-items: center;
  gap: 3px;
  padding: 0 7px;
  border-radius: 999px;
  background: var(--amber-soft);
  color: var(--amber-ink);
  font-size: 12px;
  font-weight: 600;
}
.folder-flag.urgent {
  background: var(--red-soft);
  color: var(--red-ink);
}
.folder-title {
  display: -webkit-box;
  min-height: 2.6em;
  overflow: hidden;
  color: var(--navy);
  font-size: 15px;
  font-weight: 650;
  line-height: 1.3;
  text-decoration: none;
  overflow-wrap: anywhere;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
}
/* The whole folder opens the dossier; its own buttons sit above this. */
.folder-title::after {
  content: '';
  position: absolute;
  inset: 0;
  border-radius: inherit;
}
.folder-title:focus-visible {
  outline: none;
}
.folder:has(.folder-title:focus-visible) .folder-body {
  box-shadow: var(--focus-ring);
}
.folder-progress {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 8px;
  min-height: 22px;
}
.steps {
  display: inline-flex;
  gap: 3px;
}
.step {
  width: 16px;
  height: 6px;
  border-radius: 3px;
  background: var(--surface-3);
  box-shadow: inset 0 0 0 1px var(--border);
}
.step.done {
  background: var(--green-ink);
  box-shadow: none;
}
.step.now {
  background: var(--teal-ink);
  box-shadow: none;
}
.step.returned {
  background: var(--amber-ink);
  box-shadow: none;
}
.step-text {
  color: var(--muted);
  font-size: 12.5px;
}
.folder-badge {
  margin-left: auto;
}
.folder-holder {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 4px 8px;
  min-height: 26px;
  font-size: 13px;
}
.folder-holder:empty {
  display: none;
}
.holder-who {
  min-width: 0;
  overflow: hidden;
  color: var(--muted);
  text-overflow: ellipsis;
  white-space: nowrap;
}
.holder-who strong {
  color: var(--text);
  font-weight: 600;
}
.holder-due {
  display: inline-flex;
  flex-shrink: 0;
  align-items: center;
  gap: 3px;
  color: var(--muted);
  font-size: 12.5px;
}
.holder-due.late {
  color: var(--red-ink);
  font-weight: 600;
}
.folder-holder .inline-actions {
  position: relative;
  z-index: 1;
}
.folder-foot {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: auto;
  padding-top: 8px;
  border-top: 1px dashed var(--border);
  color: var(--muted);
  font-size: 12px;
}
.folder-owner {
  display: inline-flex;
  flex: 1;
  align-items: center;
  gap: 6px;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.folder-avatar {
  display: grid;
  flex-shrink: 0;
  place-items: center;
  width: 20px;
  height: 20px;
  border-radius: 6px;
  background: var(--surface-3);
  color: var(--navy);
  font-size: 0.625rem;
  font-weight: 700;
}
.folder-meta {
  display: inline-flex;
  flex-shrink: 0;
  align-items: center;
  gap: 3px;
  white-space: nowrap;
}
@media (max-width: 640px) {
  .folders {
    grid-template-columns: 1fr;
  }
  .cabinet {
    padding-inline: var(--space-4);
  }
  .toolbar-end {
    width: 100%;
  }
  .folder-title {
    min-height: 0;
  }
  .toolbar-end .search-box {
    flex: 1;
  }
}
@media (prefers-reduced-motion: reduce) {
  .folder-body,
  .folder-tab {
    transition: none !important;
  }
  .folder:hover .folder-body,
  .folder:hover .folder-tab {
    transform: none;
  }
}
.case-title {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  overflow-wrap: anywhere;
}
.nowrap {
  white-space: nowrap;
}
.case-divider {
  margin: 0;
}
</style>
