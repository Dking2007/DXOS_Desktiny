<!-- SPDX-License-Identifier: Apache-2.0 -->
<!-- SPDX-FileCopyrightText: 2026 Desktiny contributors -->
<script setup lang="ts">
/**
 * "Dựng bằng AI": describe a process in words and the AI drafts it on the canvas. Without a form the
 * AI first proposes one (the person reviews it in the form dialog); with steps already on the canvas
 * the description is a change to make. The result is only loaded as unsaved changes.
 */
import { computed, ref, watch } from 'vue'
import { CircleHelp, ListChecks, Sparkles } from 'lucide-vue-next'
import { api } from '../api'
import { errorText } from '@dx/web-shared/api.ts'
import type { ApiGraph } from './nodes'
import type { FormField } from '@dx/web-shared/types.ts'

export interface ProcessDraft {
  name: string
  graph: ApiGraph
  understood: string[]
  questions: string[]
  errors: { node_id?: string | null; message: string }[]
}
export interface FormProposal {
  name: string
  description: string
  fields: FormField[]
  understood: string[]
}

const props = defineProps<{
  forms: { id: string; name: string }[]
  /** The form on the trigger, if one is chosen. */
  formId: string
  graph: ApiGraph
}>()
const emit = defineEmits<{
  apply: [draft: ProcessDraft]
  pickForm: [formId: string]
  proposeForm: [proposal: FormProposal]
}>()

const description = ref('')
const source = ref<'existing' | 'new'>(props.forms.length ? 'existing' : 'new')
// The form list often arrives after the panel opens: default to an existing form once there is one.
watch(
  () => props.forms.length,
  (count, before) => {
    if (count && !before && !chosenForm.value) source.value = 'existing'
  },
)
const chosenForm = ref('')
const steps = computed(
  () => props.graph.nodes.filter((node) => node.type !== 'trigger').length,
)
/** With steps on the canvas the words change them, unless the person asks for a fresh draft. */
const redraw = ref(false)
const changing = computed(
  () => !!props.formId && steps.value > 0 && !redraw.value,
)
const busy = ref(false)
const error = ref('')
const result = ref<ProcessDraft | null>(null)
const formNotes = ref<string[]>([])
// Set while the person reviews the proposed form; once it is on the trigger, drafting goes on.
const waitingForForm = ref(false)

const action = computed(() =>
  changing.value
    ? 'Sửa theo mô tả'
    : !props.formId && source.value === 'new'
      ? 'Đề xuất biểu mẫu'
      : 'Dựng quy trình',
)
const placeholder = computed(() =>
  changing.value
    ? 'Ví dụ: thêm bước phòng Hành chính cho ý kiến sau kế toán; quá 3 ngày chưa duyệt thì báo giám đốc.'
    : 'Ví dụ: Nhân viên đề nghị mua sắm, kèm báo giá. Trưởng phòng duyệt trước. Từ 5 triệu trở lên thì kế toán cho ý kiến rồi giám đốc duyệt. Duyệt xong báo lại người đề nghị.',
)
const ready = computed(
  () =>
    description.value.trim().length >= 3 &&
    (!!props.formId || source.value === 'new' || !!chosenForm.value),
)

async function draft(formId: string) {
  result.value = await api.request<ProcessDraft>('/ai/processes/draft', {
    method: 'POST',
    body: JSON.stringify({
      description: description.value.trim(),
      form_id: formId,
      ...(changing.value ? { graph: props.graph } : {}),
    }),
  })
  emit('apply', result.value)
}

async function run() {
  if (!ready.value || busy.value) return
  busy.value = true
  error.value = ''
  result.value = null
  try {
    if (props.formId) {
      await draft(props.formId)
    } else if (source.value === 'existing') {
      emit('pickForm', chosenForm.value)
      await draft(chosenForm.value)
    } else {
      const proposal = await api.request<FormProposal>(
        '/ai/processes/form-draft',
        {
          method: 'POST',
          body: JSON.stringify({ description: description.value.trim() }),
        },
      )
      formNotes.value = proposal.understood
      waitingForForm.value = true
      emit('proposeForm', proposal)
    }
  } catch (cause) {
    error.value = errorText(cause)
  } finally {
    busy.value = false
  }
}

// The proposed form was saved and put on the trigger: draw the process on it.
watch(
  () => props.formId,
  async (formId) => {
    if (!formId || !waitingForForm.value) return
    waitingForForm.value = false
    busy.value = true
    error.value = ''
    try {
      await draft(formId)
    } catch (cause) {
      error.value = errorText(cause)
    } finally {
      busy.value = false
    }
  },
)
/** Called when the person closes the form dialog without saving. */
function formDismissed() {
  waitingForForm.value = false
}
defineExpose({ formDismissed })
</script>

<template>
  <div class="drawer-ai">
    <div class="ai-draft-input">
      <div
        v-if="!formId"
        class="ai-draft-source"
        role="radiogroup"
        aria-label="Biểu mẫu cho quy trình"
      >
        <label
          ><input
            v-model="source"
            type="radio"
            value="existing"
            :disabled="!forms.length"
          />
          Dùng biểu mẫu có sẵn</label
        >
        <select
          v-if="source === 'existing'"
          v-model="chosenForm"
          aria-label="Chọn biểu mẫu"
        >
          <option value="" disabled>Chọn biểu mẫu…</option>
          <option v-for="form in forms" :key="form.id" :value="form.id">
            {{ form.name }}
          </option>
        </select>
        <label
          ><input v-model="source" type="radio" value="new" /> Để AI đề xuất
          biểu mẫu mới</label
        >
      </div>
      <label v-else-if="steps" class="ai-draft-mode">
        <input v-model="redraw" type="checkbox" /> Dựng lại từ đầu thay vì sửa
        các bước đang có
      </label>
      <label for="ai-draft-text" class="sr-only">Mô tả quy trình</label>
      <textarea
        id="ai-draft-text"
        v-model="description"
        rows="4"
        maxlength="4000"
        :placeholder="placeholder"
        @keydown.ctrl.enter="run"
        @keydown.meta.enter="run"
      />
      <div class="ai-draft-actions">
        <button
          class="button"
          :disabled="!ready || busy"
          :aria-busy="busy"
          @click="run"
        >
          <Sparkles :size="15" />{{ busy ? 'AI đang dựng…' : action }}
        </button>
        <small class="muted"
          >Kết quả chỉ nạp lên canvas, chưa lưu. Xem lại, chạy thử rồi mới phát
          hành; Ctrl+Z để quay lại.</small
        >
      </div>
      <p v-if="waitingForForm" class="muted">
        Xem và sửa biểu mẫu AI đề xuất trong hộp vừa mở, bấm Tạo biểu mẫu; AI sẽ
        dựng quy trình ngay sau đó.
      </p>
      <div v-if="error" class="notice error" role="alert">{{ error }}</div>
    </div>
    <div class="ai-draft-result" aria-live="polite">
      <template v-if="result">
        <h3 class="dry-heading"><ListChecks :size="15" /> AI đã hiểu</h3>
        <ul v-if="result.understood.length">
          <li v-for="line in result.understood" :key="line">{{ line }}</li>
        </ul>
        <p v-else class="muted">Xem các bước trên canvas.</p>
        <template v-if="result.questions.length">
          <h3 class="dry-heading">
            <CircleHelp :size="15" /> Cần bạn xác nhận
          </h3>
          <ul class="ai-draft-questions">
            <li v-for="line in result.questions" :key="line">{{ line }}</li>
          </ul>
        </template>
        <p v-if="result.errors.length" class="overdue-text">
          Còn {{ result.errors.length }} chỗ cần sửa, đã đánh dấu đỏ trên
          canvas.
        </p>
      </template>
      <template v-else-if="formNotes.length">
        <h3 class="dry-heading">
          <ListChecks :size="15" /> Biểu mẫu AI đề xuất
        </h3>
        <ul>
          <li v-for="line in formNotes" :key="line">{{ line }}</li>
        </ul>
      </template>
      <p v-else class="muted">
        Mô tả ai làm gì, theo thứ tự nào, khi nào rẽ nhánh (ví dụ theo số tiền),
        cần nộp tài liệu gì. AI chỉ dùng người, đơn vị và trường biểu mẫu có
        thật; chỗ chưa rõ sẽ được liệt kê ở đây.
      </p>
    </div>
  </div>
</template>
