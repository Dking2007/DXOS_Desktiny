<!-- SPDX-License-Identifier: Apache-2.0 -->
<!-- SPDX-FileCopyrightText: 2026 Desktiny contributors -->
<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter, RouterLink } from 'vue-router'
import { useQuery, useQueryClient } from '@tanstack/vue-query'
import {
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  ChevronLeft,
  ChevronRight,
  CalendarClock,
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
import type { CaseItem, DriveFile, FormTemplate } from '@dx/web-shared/types.ts'
import type { components } from '@dx/web-shared/generated/workspace-api.ts'
import { initialPayload, validatePayload } from '@dx/web-shared/forms.ts'
import StatePanel from '@dx/web-shared/components/StatePanel.vue'
import ModalDialog from '@dx/web-shared/components/ModalDialog.vue'
import { toast } from '../ui/toast'
import { useSession } from '../stores/session'
import { confirmDiscard } from '../ui/unsaved'
import StatusBadge from '@dx/web-shared/components/StatusBadge.vue'
import SchemaForm from '@dx/web-shared/components/SchemaForm.vue'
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
// A table by default: a long list is read and compared row by row. Folders stay one click away and are remembered.
function storedView(): 'folders' | 'table' {
  // On a phone a table scrolls sideways; folders read better there unless the person chose the table.
  const narrow = window.matchMedia?.('(max-width: 760px)').matches ?? false
  try {
    const chosen = window.localStorage.getItem('dx-cases-view')
    return chosen === 'folders' || chosen === 'table'
      ? chosen
      : narrow
        ? 'folders'
        : 'table'
  } catch {
    return narrow ? 'folders' : 'table'
  }
}
const view = ref<'folders' | 'table'>(storedView())
watch(view, (mode) => {
  try {
    window.localStorage.setItem('dx-cases-view', mode)
  } catch {
    // Storage blocked: the choice lasts for this visit only.
  }
})
const isPast = (value: string | null | undefined) =>
  !!value && new Date(value) < new Date()
const search = ref(pick('q'))
const formFilter = ref(pick('form'))
const ownerFilter = ref(pick('owner')) // '' everyone I may see, 'me', or a person's id
const departmentFilter = ref(pick('dept'))
const priorityFilter = ref(pick('priority'))
const overdueOnly = ref(pick('overdue') === '1')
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
const cases = useQuery({
  queryKey: computed(() => [
    'cases',
    status.value,
    scope.value,
    overdueOnly.value,
    sort.value,
    pageSize.value,
    cursor.value,
  ]),
  queryFn: () =>
    api.request<CasePage>(
      `/cases${queryString({
        ...(status.value === ARCHIVED
          ? { archived: true }
          : { status: status.value }),
        ...scope.value,
        overdue: overdueOnly.value || undefined,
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
  { value: 'cancelled', label: 'Đã hủy', count: () => counts.value.cancelled },
  { value: ARCHIVED, label: 'Lưu trữ', count: () => counts.value.archived },
]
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
      overdueOnly.value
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
    sort,
    pageSize,
    pageNo,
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
    put('sort', sort.value, '-updated')
    put('size', pageSize.value, 25)
    put('page', pageNo.value, 1)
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
const files = useQuery({
  queryKey: ['drive', 'case-picker'],
  queryFn: () => api.request<Page<DriveFile>>('/drive/files'),
})
const showCreate = ref(false)
const title = ref('')
const formId = ref('')
const processId = ref('')
const payload = ref<Record<string, unknown>>({})
const fileIds = ref<string[]>([])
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
  search.value = ''
  formFilter.value = ''
  ownerFilter.value = ''
  departmentFilter.value = ''
  priorityFilter.value = ''
  overdueOnly.value = false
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
function openCreate() {
  if (!canCreate.value) return
  // A dialog closed with "discard" starts empty next time.
  title.value = ''
  processId.value = ''
  formId.value = ''
  fileIds.value = []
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
    fileIds.value.length > 0 ||
    JSON.stringify(payload.value) !==
      JSON.stringify(initialPayload(selectedForm.value?.fields ?? [])),
)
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
        file_ids: fileIds.value,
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
      <div class="tabs" role="tablist" aria-label="Trạng thái hồ sơ">
        <button
          v-for="tab in TABS"
          :key="tab.value"
          class="tab"
          role="tab"
          :aria-selected="status === tab.value"
          :class="{ active: status === tab.value }"
          @click="status = tab.value"
        >
          {{ tab.label
          }}<span v-if="tab.count() !== undefined" class="tab-count">{{
            tab.count()
          }}</span>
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
          v-model.lazy="search"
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
          @click="view = 'folders'"
        >
          <Grid2X2 :size="17" /></button
        ><button
          type="button"
          :class="{ active: view === 'table' }"
          :aria-pressed="view === 'table'"
          aria-label="Xem dạng bảng"
          title="Xem dạng bảng"
          @click="view = 'table'"
        >
          <List :size="17" />
        </button>
      </div>
    </div>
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
    <ul
      v-if="view === 'folders' && cases.data.value?.items.length"
      class="folders"
    >
      <li
        v-for="item in cases.data.value.items"
        :key="item.id"
        class="folder"
        :class="[
          `tone-${caseTone(item.status, item.archived_at)}`,
          { overdue: item.overdue },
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
              ><Flame :size="13" />{{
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
          <div class="folder-status">
            <StatusBadge :status="item.status" /><span
              v-if="item.overdue"
              class="folder-overdue"
              >Quá hạn</span
            >
          </div>
          <div class="folder-waiting">
            <template v-if="item.waiting_on?.length">
              <small class="muted">Đang chờ</small>
              <span class="folder-who"
                ><strong>{{
                  item.waiting_on[0]!.name || 'Chưa có người nhận'
                }}</strong>
                <small
                  >{{ item.waiting_on[0]!.label
                  }}<template v-if="item.waiting_on[0]!.due_at">
                    ·
                    <span
                      :class="{
                        'overdue-text': isPast(item.waiting_on[0]!.due_at),
                      }"
                      >hạn {{ formatDate(item.waiting_on[0]!.due_at) }}</span
                    ></template
                  ><template v-if="item.waiting_on.length > 1">
                    · +{{ item.waiting_on.length - 1 }}</template
                  ></small
                ></span
              >
            </template>
            <div v-else-if="isMyDraft(item)" class="row-actions folder-actions">
              <RouterLink
                :to="`/cases/${item.id}?action=edit`"
                class="button secondary small"
                ><Pencil :size="14" />Tiếp tục soạn</RouterLink
              ><RouterLink
                :to="`/cases/${item.id}?action=submit`"
                class="button small"
                ><Send :size="14" />Trình</RouterLink
              >
            </div>
            <small
              v-else-if="item.status === 'pending_workflow_start'"
              class="muted"
              >Đang chuyển duyệt…</small
            >
            <small v-else-if="item.due_at" class="muted folder-due"
              ><CalendarClock :size="13" />Hạn
              {{ formatDate(item.due_at) }}</small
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
              ><Paperclip :size="13" />{{ item.file_ids.length }}</span
            >
            <span class="folder-meta">{{
              formatDate(item.updated_at || item.created_at)
            }}</span>
          </footer>
        </div>
      </li>
    </ul>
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
      v-if="forms.isPending.value || forms.error.value"
      :loading="forms.isPending.value"
      :error="forms.error.value"
      @retry="forms.refetch()"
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
            <p v-if="!files.data.value?.items.length" class="muted">
              Chưa có tài liệu. Bạn có thể bổ sung sau từ kho Tài liệu.
            </p>
            <div class="case-document-list">
              <label
                v-for="file in files.data.value?.items"
                :key="file.id"
                class="case-selection"
                ><input
                  v-model="fileIds"
                  type="checkbox"
                  :value="file.id"
                  :disabled="busy"
                /><span class="case-file-name" :title="file.name">{{
                  file.name
                }}</span></label
              >
            </div>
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
          :disabled="busy || !!createBlocked"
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
.toolbar-create {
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
  color: #fff;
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
.folders {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(270px, 1fr));
  gap: 30px 20px;
  margin: 0;
  padding: 30px var(--space-5) var(--space-6);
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
  background: var(--tone-line);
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
  gap: 10px;
  width: 100%;
  min-width: 0;
  padding: 16px 16px 12px;
  border: 1px solid var(--tone-line);
  border-top: 4px solid var(--tone-line);
  border-radius: 0 14px 14px 14px;
  background: linear-gradient(180deg, var(--tone-soft), var(--surface) 64px);
  /* Two sheets peeking out below the cover. */
  box-shadow:
    0 4px 0 -1px var(--surface),
    0 4px 0 0 var(--border),
    0 8px 0 -2px var(--surface),
    0 8px 0 -1px var(--border);
  transition:
    transform 0.16s,
    box-shadow 0.16s;
}
.folder:hover .folder-body,
.folder:focus-within .folder-body {
  transform: translateY(-3px);
  box-shadow:
    0 4px 0 -1px var(--surface),
    0 4px 0 0 var(--border),
    0 8px 0 -2px var(--surface),
    0 8px 0 -1px var(--border),
    0 16px 30px -12px rgb(15 23 42 / 28%);
}
.folder:hover .folder-tab,
.folder:focus-within .folder-tab {
  transform: translateY(-3px);
  transition: transform 0.16s;
}
.folder-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  min-height: 20px;
}
.folder-form {
  min-width: 0;
  overflow: hidden;
  color: var(--tone-ink);
  font-size: 0.75rem;
  font-weight: 600;
  letter-spacing: 0.02em;
  text-overflow: ellipsis;
  text-transform: uppercase;
  white-space: nowrap;
}
.folder-flag {
  display: inline-flex;
  flex-shrink: 0;
  align-items: center;
  gap: 3px;
  padding: 1px 8px;
  border-radius: 999px;
  background: var(--amber-soft);
  color: var(--amber-ink);
  font-size: 0.75rem;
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
  font-size: 1rem;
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
.folder-status {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
}
.folder-overdue {
  padding: 1px 8px;
  border-radius: 999px;
  background: var(--red-soft);
  color: var(--red-ink);
  font-size: 0.75rem;
  font-weight: 600;
}
.folder-waiting {
  display: grid;
  gap: 2px;
  min-height: 40px;
  align-content: start;
}
.folder-who {
  display: grid;
  min-width: 0;
}
.folder-who strong {
  overflow: hidden;
  font-size: 0.875rem;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.folder-who small {
  color: var(--muted);
  font-size: 0.75rem;
}
.folder-actions {
  position: relative;
  z-index: 1;
}
.folder-due {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}
.folder-foot {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: auto;
  padding-top: 10px;
  border-top: 1px dashed var(--border);
  color: var(--muted);
  font-size: 0.75rem;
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
  width: 22px;
  height: 22px;
  border-radius: 7px;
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
    padding-inline: var(--space-4);
  }
  .toolbar-end {
    width: 100%;
  }
  .folder-waiting {
    min-height: 0;
  }
  .folder-waiting:empty {
    display: none;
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
.case-file-name {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
