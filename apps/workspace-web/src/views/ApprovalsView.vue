<!-- SPDX-License-Identifier: Apache-2.0 -->
<!-- SPDX-FileCopyrightText: 2026 Desktiny contributors -->
<script setup lang="ts">
import StepAnswerDialog from '../components/StepAnswerDialog.vue'
import { computed, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import { useQuery, useQueryClient } from '@tanstack/vue-query'
import {
  Check,
  ChevronRight,
  ExternalLink,
  Paperclip,
  RefreshCw,
  RotateCcw,
  Search,
  UserRoundCheck,
} from 'lucide-vue-next'
import { api } from '../api'
import { toast } from '../ui/toast'
import { useSession } from '../stores/session'
import { confirmDiscard } from '../ui/unsaved'
import { delegationProblem } from '../components/workForms'
import { errorText, formatDate, queryString } from '@dx/web-shared/api.ts'
import type { Page } from '@dx/web-shared/api.ts'
import type { ApprovalTask, CaseDetail, User } from '@dx/web-shared/types.ts'
import SchemaForm from '@dx/web-shared/components/SchemaForm.vue'
import StatePanel from '@dx/web-shared/components/StatePanel.vue'
import StatusBadge from '@dx/web-shared/components/StatusBadge.vue'
import ModalDialog from '@dx/web-shared/components/ModalDialog.vue'
import { confirmDialog } from '@dx/web-shared/confirm.ts'
const queryClient = useQueryClient()
const session = useSession()
interface Delegation {
  id: string
  delegator_id: string
  delegator_name: string
  delegate_id: string
  delegate_name: string
  starts_at: string
  ends_at: string
  reason: string
  state: string
}
const delegations = useQuery({
  queryKey: ['delegations'],
  queryFn: () => api.request<Page<Delegation>>('/delegations'),
})
const users = useQuery({ queryKey: ['users'], queryFn: () => api.request<Page<User>>('/users') })
/** In force now or starting later: who acts for whom is what people need to see at a glance. */
const LIVE = ['active', 'scheduled']
const delegationGroups = computed(() => {
  const items = delegations.data.value?.items ?? []
  const me = session.user?.id
  return [
    {
      key: 'given',
      title: 'Bạn đang ủy quyền cho',
      empty: 'Bạn chưa ủy quyền cho ai. Hồ sơ giao cho bạn chỉ bạn xử lý.',
      items: items.filter((item) => item.delegator_id === me && LIVE.includes(item.state)),
    },
    {
      key: 'received',
      title: 'Bạn đang được ủy quyền',
      empty: 'Không ai đang nhờ bạn duyệt thay.',
      items: items.filter((item) => item.delegate_id === me && LIVE.includes(item.state)),
    },
  ]
})
const pastDelegations = computed(() =>
  (delegations.data.value?.items ?? []).filter((item) => !LIVE.includes(item.state)),
)
const showDelegate = ref(false)
const delegateId = ref('')
const startsAt = ref('')
const endsAt = ref('')
const delegateReason = ref('')
const delegationError = ref<unknown>(null)
const delegating = ref(false)
function openDelegate() {
  delegateId.value = ''
  startsAt.value = ''
  endsAt.value = ''
  delegateReason.value = ''
  delegationError.value = null
  showDelegate.value = true
}
const delegateDirty = computed(
  () => !!delegateId.value || !!startsAt.value || !!endsAt.value || !!delegateReason.value.trim(),
)
async function closeDelegate() {
  if (!delegating.value && await confirmDiscard(delegateDirty.value)) showDelegate.value = false
}
/** The period is checked as it is typed; the same rules the server applies. */
const periodProblem = computed(() => (endsAt.value ? delegationProblem(startsAt.value, endsAt.value) : ''))
const delegateBlocked = computed(() =>
  !delegateId.value
    ? 'Chọn người duyệt thay.'
    : !endsAt.value
      ? 'Chọn thời điểm kết thúc.'
      : periodProblem.value || (!delegateReason.value.trim() ? 'Nêu lý do ủy quyền.' : ''),
)
async function createDelegation() {
  if (delegating.value || delegateBlocked.value) return
  delegating.value = true
  delegationError.value = null
  try {
    await api.request('/delegations', {
      method: 'POST',
      body: JSON.stringify({
        delegate_id: delegateId.value,
        starts_at: new Date(startsAt.value || Date.now()).toISOString(),
        ends_at: new Date(endsAt.value).toISOString(),
        reason: delegateReason.value,
      }),
    })
    showDelegate.value = false
    delegateReason.value = ''
    toast.success('Đã ủy quyền duyệt. Người nhận sẽ thấy hồ sơ trong hộp duyệt của họ.')
    await queryClient.invalidateQueries({ queryKey: ['delegations'] })
  } catch (cause) {
    delegationError.value = cause
  } finally {
    delegating.value = false
  }
}
const revoking = ref('')
async function revoke(item: Delegation) {
  if (revoking.value) return
  if (!(await confirmDialog({ message: `Thu hồi ủy quyền cho ${item.delegate_name}? Từ lúc này ${item.delegate_name} không duyệt thay bạn nữa.`, confirmLabel: 'Thu hồi', danger: true })))
    return
  revoking.value = item.id
  try {
    await api.request(`/delegations/${item.id}/revoke`, { method: 'POST' })
    toast.success('Đã thu hồi ủy quyền')
  } catch (cause) {
    toast.error(cause)
  } finally {
    revoking.value = ''
  }
  await queryClient.invalidateQueries({ queryKey: ['delegations'] })
}
const cursor = ref<string | null>(null)
const tasks = useQuery({
  queryKey: computed(() => ['approvals', cursor.value]),
  queryFn: () =>
    api.request<Page<ApprovalTask>>(
      `/approval-tasks${queryString({ cursor: cursor.value })}`,
    ),
  // Same cadence as chat: a case just submitted shows up within seconds, and coming back to the tab refreshes at once.
  refetchInterval: 8_000,
  refetchOnWindowFocus: 'always',
})
/** The deadline the process set for this step has passed. */
function stepLate(task: { due_at?: string | null; state?: string; status?: string }) {
  return !!task.due_at && new Date(task.due_at).getTime() < Date.now() && (task.state || task.status) === 'pending'
}
// Inbox and reading pane side by side: pick a row on the left, read the dossier on the right, decide, move on.
const search = ref('')
const lateOnly = ref(false)
const pending = computed(() => tasks.data.value?.items ?? [])
const lateCount = computed(() => pending.value.filter(stepLate).length)
const shown = computed(() => {
  const words = search.value.trim().toLowerCase()
  return pending.value.filter(
    (task) =>
      (!lateOnly.value || stepLate(task)) &&
      (!words ||
        `${task.case_title ?? ''} ${codeOf(task)} ${task.label ?? ''}`
          .toLowerCase()
          .includes(words)),
  )
})
const selectedId = ref<string | null>(null)
const selected = computed(
  () =>
    shown.value.find((task) => task.id === selectedId.value) ??
    shown.value[0] ??
    null,
)
watch(shown, (list) => {
  if (!list.some((task) => task.id === selectedId.value))
    selectedId.value = list[0]?.id ?? null
})
function codeOf(task: ApprovalTask) {
  if (task.case_id)
    return task.case_number
      ? `HS-${String(task.case_number).padStart(6, '0')}`
      : ''
  return task.subject?.type === 'post' ? 'Bài viết' : 'Công việc'
}
/** Arrow keys walk the list the way a mail inbox does. */
function move(step: number) {
  const list = shown.value
  const index = list.findIndex((task) => task.id === selected.value?.id)
  const next = list[Math.min(list.length - 1, Math.max(0, index + step))]
  if (!next) return
  selectedId.value = next.id
  document.getElementById(`approval-${next.id}`)?.focus()
}
const preview = useQuery({
  queryKey: computed(() => ['cases', 'detail', selected.value?.case_id]),
  queryFn: () => api.request<CaseDetail>(`/cases/${selected.value!.case_id}`),
  enabled: computed(() => !!selected.value?.case_id),
  staleTime: 30_000,
})
const offers = computed(
  () => new Set(selected.value?.options ?? ['approve', 'return', 'reject']),
)
const fillingIn = computed(() =>
  ['input', 'acknowledge'].includes(String(selected.value?.kind)),
)
const answering = ref<ApprovalTask | null>(null)
async function answered() {
  answering.value = null
  await tasks.refetch()
}
</script>
<template>
  <StepAnswerDialog v-if="answering" :task="answering" mode="answer" @close="answering = null" @done="answered" />
  <header class="page-head compact">
    <h1 class="sr-only">Cần phê duyệt</h1>
  </header>
  <section class="card">
    <header class="card-header">
      <h2>Hồ sơ được phân công</h2>
      <button
        class="button secondary small"
        :disabled="tasks.isFetching.value"
        @click="tasks.refetch()"
      >
        <RefreshCw :size="15" :class="{ spin: tasks.isFetching.value }" aria-hidden="true" />{{
          tasks.isFetching.value ? 'Đang tải…' : 'Làm mới'
        }}
      </button>
    </header>
    <StatePanel
      :loading="tasks.isPending.value"
      :error="tasks.error.value"
      :empty="tasks.data.value?.items.length === 0"
      title="Bạn đã duyệt hết hồ sơ"
      description="Khi có hồ sơ cần bạn quyết định, nó sẽ hiện ở đây và trong mục Việc hôm nay. Sắp nghỉ phép? Bấm “Ủy quyền duyệt” để người khác duyệt thay."
      @retry="tasks.refetch()"
      ><RouterLink to="/cases" class="button small secondary">Xem tất cả hồ sơ</RouterLink></StatePanel
    >
    <div v-if="pending.length" class="inbox">
      <div class="inbox-list">
        <div class="inbox-tools">
          <label class="search-box"
            ><Search :size="16" /><input
              v-model="search"
              type="search"
              placeholder="Tìm trong hộp duyệt…"
              aria-label="Tìm hồ sơ cần duyệt"
          /></label>
          <label class="late-toggle" :class="{ on: lateOnly }"
            ><input v-model="lateOnly" type="checkbox" />Quá hạn
            <span class="count">{{ lateCount }}</span></label
          >
        </div>
        <p v-if="!shown.length" class="muted inbox-empty">
          Không có hồ sơ khớp bộ lọc.
        </p>
        <ul
          role="listbox"
          aria-label="Hồ sơ chờ bạn quyết định"
          @keydown.down.prevent="move(1)"
          @keydown.up.prevent="move(-1)"
        >
          <li v-for="task in shown" :key="task.id">
            <button
              :id="`approval-${task.id}`"
              type="button"
              role="option"
              class="inbox-row"
              :class="{
                active: selected?.id === task.id,
                late: stepLate(task),
              }"
              :aria-selected="selected?.id === task.id"
              @click="selectedId = task.id"
            >
              <span class="row-top"
                ><span class="mono">{{ codeOf(task) }}</span
                ><span
                  class="row-due"
                  :class="{ 'overdue-text': stepLate(task) }"
                  >{{
                    task.due_at
                      ? (stepLate(task) ? 'Quá hạn ' : 'Hạn ') +
                        formatDate(task.due_at)
                      : formatDate(task.created_at)
                  }}</span
                ></span
              >
              <strong class="row-title">{{
                task.case_title || 'Hồ sơ cần phê duyệt'
              }}</strong>
              <span class="row-step"
                >{{ task.label || task.step_label || 'Phê duyệt'
                }}<template v-if="task.on_behalf_of">
                  · thay {{ task.on_behalf_of }}</template
                ></span
              >
            </button>
          </li>
        </ul>
      </div>
      <article v-if="selected" class="inbox-pane" aria-live="polite">
        <header class="pane-head">
          <div>
            <small class="mono"
              >{{ codeOf(selected)
              }}<template v-if="preview.data.value">
                · {{ preview.data.value.form.name }}</template
              ></small
            >
            <h2>{{ selected.case_title || 'Hồ sơ cần phê duyệt' }}</h2>
            <p class="muted">
              {{ selected.label || selected.step_label || 'Phê duyệt'
              }}<template v-if="preview.data.value?.owner_name">
                · lập bởi {{ preview.data.value.owner_name }}</template
              ><template v-if="selected.due_at">
                ·
                <span :class="{ 'overdue-text': stepLate(selected) }"
                  >hạn {{ formatDate(selected.due_at, true) }}</span
                ></template
              >
            </p>
            <p v-if="selected.on_behalf_of" class="delegated-note">
              <UserRoundCheck :size="13" /> Bạn duyệt thay
              {{ selected.on_behalf_of }}
            </p>
          </div>
        </header>
        <div class="pane-actions">
          <template v-if="selected.case_id">
            <template v-if="fillingIn">
              <RouterLink
                :to="`/cases/${selected.case_id}?action=approve`"
                class="button small"
                ><Check :size="15" />{{
                  selected.kind === 'acknowledge'
                    ? 'Xác nhận đã đọc'
                    : 'Nhập thông tin'
                }}</RouterLink
              >
            </template>
            <template v-else>
              <RouterLink
                v-if="offers.has('approve')"
                :to="`/cases/${selected.case_id}?action=approve`"
                class="button small"
                ><Check :size="15" />{{
                  selected.kind === 'opinion' ? 'Đồng ý' : 'Duyệt'
                }}</RouterLink
              ><RouterLink
                v-if="offers.has('return')"
                :to="`/cases/${selected.case_id}?action=return`"
                class="button secondary small"
                ><RotateCcw :size="14" />Trả lại</RouterLink
              ><RouterLink
                v-if="offers.has('reject')"
                :to="`/cases/${selected.case_id}?action=reject`"
                class="button secondary small danger-text"
                >{{
                  selected.kind === 'opinion' ? 'Không đồng ý' : 'Từ chối'
                }}</RouterLink
              >
            </template>
            <RouterLink
              :to="`/cases/${selected.case_id}`"
              class="button ghost small pane-open"
              ><ExternalLink :size="14" />Mở đầy đủ</RouterLink
            >
          </template>
          <button v-else class="button small" @click="answering = selected">
            Xử lý
          </button>
        </div>
        <p v-if="selected.instructions" class="pane-note">
          {{ selected.instructions }}
        </p>
        <template v-if="selected.case_id">
          <StatePanel
            :loading="preview.isPending.value"
            :error="preview.error.value"
            :rows="5"
            compact
            @retry="preview.refetch()"
          />
          <template v-if="preview.data.value">
            <SchemaForm
              class="pane-form"
              :model-value="preview.data.value.payload"
              :fields="preview.data.value.form.fields"
              readonly
            />
            <div v-if="preview.data.value.files?.length" class="pane-files">
              <h3>Tài liệu kèm ({{ preview.data.value.files.length }})</h3>
              <RouterLink
                v-for="file in preview.data.value.files"
                :key="file.id"
                :to="`/cases/${selected.case_id}?tab=files`"
                class="pane-file"
                ><Paperclip :size="14" />{{ file.name }}</RouterLink
              >
            </div>
          </template>
        </template>
        <p v-else class="muted">
          Yêu cầu này gắn với một
          {{ selected.subject?.type === 'post' ? 'bài viết' : 'công việc' }}.
          <RouterLink v-if="selected.subject?.link" :to="selected.subject.link"
            >Mở để xem</RouterLink
          >
        </p>
      </article>
    </div>
    <div v-if="tasks.data.value?.has_more || cursor" class="pagination">
      <button
        class="button secondary small"
        :disabled="!cursor"
        @click="cursor = null"
      >
        Về đầu</button
      ><button
        class="button secondary small"
        :disabled="!tasks.data.value?.has_more"
        @click="cursor = tasks.data.value?.next_cursor ?? null"
      >
        Trang tiếp <ChevronRight :size="15" />
      </button>
    </div>
  </section>
  <section class="card delegation-card">
    <header class="card-header">
      <div class="card-title-block">
        <h2>Ủy quyền phê duyệt</h2>
        <small class="muted">Nhờ đồng nghiệp duyệt thay khi bạn vắng mặt.</small>
      </div>
      <button class="button secondary small" @click="openDelegate">
        <UserRoundCheck :size="15" />Ủy quyền
      </button>
    </header>
    <StatePanel
      v-if="delegations.isPending.value || delegations.error.value"
      :loading="delegations.isPending.value"
      :error="delegations.error.value"
      compact
      :rows="2"
      @retry="delegations.refetch()"
    />
    <div v-else class="card-body delegation-groups">
      <div v-for="group in delegationGroups" :key="group.key" class="delegation-group">
        <span class="section-label">{{ group.title }}</span>
        <p v-if="!group.items.length" class="muted">{{ group.empty }}</p>
        <div v-for="item in group.items" :key="item.id" class="list-row">
          <div class="grow">
            <p>
              <strong>{{ group.key === 'given' ? item.delegate_name : item.delegator_name }}</strong>
              <template v-if="group.key === 'given'"> duyệt thay bạn</template
              ><template v-else> nhờ bạn duyệt thay</template>
            </p>
            <small
              >{{ item.state === 'scheduled' ? 'Bắt đầu' : 'Từ' }} {{ formatDate(item.starts_at, true) }} đến
              {{ formatDate(item.ends_at, true) }}<template v-if="item.reason"> · {{ item.reason }}</template></small
            >
          </div>
          <StatusBadge :status="item.state" />
          <button
            v-if="item.delegator_id === session.user?.id && ['active', 'scheduled'].includes(item.state)"
            class="button secondary small"
            :disabled="!!revoking"
            @click="revoke(item)"
          >
            {{ revoking === item.id ? 'Đang thu hồi…' : 'Thu hồi' }}
          </button>
        </div>
      </div>
      <details v-if="pastDelegations.length" class="delegation-past">
        <summary>Đã hết hạn hoặc đã thu hồi ({{ pastDelegations.length }})</summary>
        <div v-for="item in pastDelegations" :key="item.id" class="list-row">
          <div class="grow">
            <p>{{ item.delegator_name }} → {{ item.delegate_name }}</p>
            <small
              >{{ formatDate(item.starts_at, true) }} – {{ formatDate(item.ends_at, true) }}<template v-if="item.reason">
                · {{ item.reason }}</template
              ></small
            >
          </div>
          <StatusBadge :status="item.state" />
        </div>
      </details>
    </div>
  </section>
  <ModalDialog v-if="showDelegate" title="Ủy quyền phê duyệt" @close="closeDelegate">
    <div v-if="delegationError" class="notice error error-inline" role="alert">
      {{ errorText(delegationError) }}
    </div>
    <form class="stack" @submit.prevent="createDelegation">
      <div class="field">
        <label for="delegate">Người duyệt thay</label
        ><select id="delegate" v-model="delegateId" required :disabled="delegating">
          <option value="">Chọn đồng nghiệp</option>
          <option
            v-for="user in users.data.value?.items.filter((u) => u.id !== session.user?.id)"
            :key="user.id"
            :value="user.id"
          >
            {{ user.display_name }}
          </option>
        </select>
      </div>
      <div class="form-grid">
        <div class="field">
          <label for="delegate-start">Từ</label
          ><input id="delegate-start" v-model="startsAt" type="datetime-local" :disabled="delegating" />
          <small>Để trống = ngay bây giờ.</small>
        </div>
        <div class="field">
          <label for="delegate-end">Đến<span class="required"> *</span></label
          ><input
            id="delegate-end"
            v-model="endsAt"
            type="datetime-local"
            required
            :disabled="delegating"
            :aria-invalid="!!periodProblem"
            aria-describedby="delegate-end-hint"
          />
          <small v-if="periodProblem" id="delegate-end-hint" class="field-error">{{ periodProblem }}</small>
          <small v-else id="delegate-end-hint">Tối đa 90 ngày.</small>
        </div>
      </div>
      <div class="field">
        <label for="delegate-reason">Lý do<span class="required"> *</span></label
        ><input
          id="delegate-reason"
          v-model="delegateReason"
          required
          maxlength="1000"
          placeholder="Ví dụ: Nghỉ phép từ 25 đến 29/11"
          :disabled="delegating"
        />
      </div>
      <div class="form-actions">
        <button type="button" class="button secondary" :disabled="delegating" @click="closeDelegate">
          Hủy</button
        ><button class="button" :disabled="delegating || !!delegateBlocked" :title="delegateBlocked">
          {{ delegating ? 'Đang ủy quyền…' : 'Ủy quyền' }}
        </button>
      </div>
    </form>
  </ModalDialog>
</template>
<style scoped>
.delegation-card {
  margin-top: 24px;
}
.card-title-block {
  display: grid;
  gap: 4px;
}
/* A mail-style inbox: a narrow list and a reading pane, separated by a single line. */
.inbox {
  display: grid;
  grid-template-columns: minmax(300px, 380px) minmax(0, 1fr);
  min-height: 560px;
  border-top: 1px solid var(--border);
}
.inbox-list {
  display: flex;
  flex-direction: column;
  border-right: 1px solid var(--border);
  min-width: 0;
}
.inbox-tools {
  display: flex;
  gap: 8px;
  align-items: center;
  padding: 10px 12px;
  border-bottom: 1px solid var(--border);
  background: var(--surface-2);
}
.inbox-tools .search-box {
  flex: 1;
  min-width: 0;
  height: 34px;
}
.late-toggle {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 34px;
  padding: 0 10px;
  border: 1px solid var(--border);
  border-radius: 8px;
  background: var(--surface);
  font-size: 13.5px;
  white-space: nowrap;
  cursor: pointer;
}
.late-toggle.on {
  border-color: var(--red-line);
  background: var(--red-soft);
  color: var(--red-ink);
}
.late-toggle .count {
  font-weight: 600;
}
.inbox-list ul {
  margin: 0;
  padding: 0;
  list-style: none;
  max-height: 72vh;
  overflow-y: auto;
}
.inbox-empty {
  padding: 16px;
}
.inbox-row {
  display: grid;
  gap: 3px;
  width: 100%;
  padding: 11px 14px 11px 16px;
  border: 0;
  border-bottom: 1px solid var(--border);
  background: none;
  color: inherit;
  font: inherit;
  text-align: left;
  cursor: pointer;
}
.inbox-row:hover {
  background: var(--surface-2);
}
.inbox-row.active {
  background: var(--surface-3);
  box-shadow: inset 3px 0 0 var(--teal-ink);
}
.inbox-row.late:not(.active) {
  box-shadow: inset 3px 0 0 var(--red-ink);
}
.inbox-row:focus-visible {
  outline: none;
  box-shadow: inset var(--focus-ring);
}
.row-top {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  color: var(--muted);
  font-size: 12.5px;
}
.row-title,
.row-step {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.row-title {
  font-size: 14.5px;
}
.row-step {
  color: var(--muted);
  font-size: 13px;
}
.inbox-pane {
  min-width: 0;
  padding: 20px 24px 28px;
}
.pane-head h2 {
  margin: 4px 0;
  font-size: 20px;
  line-height: 1.3;
}
.pane-head p {
  margin: 0;
}
.pane-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
  margin: 14px 0 18px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--border);
}
.pane-open {
  margin-left: auto;
}
.danger-text {
  color: var(--red-ink);
}
.pane-note {
  margin: 0 0 16px;
  padding: 10px 12px;
  border-left: 3px solid var(--amber-ink);
  background: var(--amber-soft);
  font-size: 14px;
}
.pane-files {
  display: grid;
  gap: 6px;
  margin-top: 20px;
}
.pane-files h3 {
  margin: 0 0 2px;
  font-size: 14px;
}
.pane-file {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--teal-ink);
  font-size: 14px;
}
/* On a phone there is no room for two panes: a row opens the dossier itself. */
@media (max-width: 900px) {
  .inbox {
    grid-template-columns: 1fr;
  }
  .inbox-list {
    border-right: 0;
  }
  .inbox-pane {
    border-top: 1px solid var(--border);
  }
}
</style>
