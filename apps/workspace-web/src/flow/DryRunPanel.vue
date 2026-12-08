<!-- SPDX-License-Identifier: Apache-2.0 -->
<!-- SPDX-FileCopyrightText: 2026 Desktiny contributors -->
<script setup lang="ts">
/**
 * "Chạy thử với dữ liệu mẫu": a sample record typed into ordinary inputs, and for each step that
 * can leave more than one way, the exit it takes. The JSON view shows the same sample for people
 * who prefer it; switching back reads it into the inputs.
 */
import { computed, ref, watch } from 'vue'
import { Braces, Crosshair, Info, ListChecks, Play } from 'lucide-vue-next'
import { OUTCOMES } from './nodes'
import type { FlowNodeData, RunStep, TriggerInfo } from './nodes'
import {
  PRIORITIES,
  blankAnswers,
  buildSample,
  decisionSteps,
  sampleFields,
  splitSample,
} from './dryRun'
import type { FormInput, SampleParts } from './dryRun'

interface Result {
  valid: boolean
  matched?: boolean
  steps: RunStep[]
  outcome?: string | null
}
const props = defineProps<{
  nodes: { id: string; data?: FlowNodeData }[]
  edges: { source: string; target: string }[]
  trigger: TriggerInfo | undefined
  isProcess: boolean
  /** The process form's fields, typed; empty for event flows. */
  inputs: FormInput[]
  busy: boolean
  testing: boolean
  result: Result | null
}>()
const emit = defineEmits<{
  run: [data: Record<string, unknown>]
  focus: [id: string]
  invalid: [message: string]
}>()

const steps = computed(() => decisionSteps(props.nodes, props.edges))
// A process sample's status is always "being processed"; asking for it would only confuse.
const fields = computed(() =>
  sampleFields(
    props.trigger?.sample ?? {},
    props.trigger?.fields ?? {},
    props.isProcess ? ['status'] : [],
  ),
)

const parts = ref<SampleParts>({ values: {}, answers: {}, decisions: {} })
function reset() {
  parts.value = {
    values: { ...(props.trigger?.sample ?? {}) },
    answers: blankAnswers(props.inputs),
    decisions: { ...parts.value.decisions },
  }
  delete parts.value.values.form
  delete parts.value.values.decisions
}
// A new trigger or form brings a new sample; picks made on steps that still exist are kept.
watch(() => [props.trigger?.key, props.trigger?.sample, props.inputs], reset, {
  immediate: true,
})

const sample = computed(() =>
  buildSample(parts.value, steps.value, props.isProcess),
)

const asJson = ref(false)
const jsonText = ref('')
const jsonError = ref('')
function readJson(): boolean {
  try {
    const data = JSON.parse(jsonText.value || '{}')
    if (!data || typeof data !== 'object' || Array.isArray(data))
      throw new Error()
    parts.value = splitSample(data)
    jsonError.value = ''
    return true
  } catch {
    jsonError.value = 'Dữ liệu mẫu chưa đúng định dạng JSON.'
    return false
  }
}
function toggleJson() {
  if (asJson.value) {
    if (readJson()) asJson.value = false
    return
  }
  jsonText.value = JSON.stringify(sample.value, null, 2)
  asJson.value = true
}

function run() {
  if (asJson.value && !readJson()) {
    emit('invalid', jsonError.value)
    return
  }
  emit('run', asJson.value ? JSON.parse(jsonText.value || '{}') : sample.value)
}

function pick(stepId: string) {
  const step = steps.value.find((item) => item.id === stepId)
  return parts.value.decisions[stepId] ?? step?.choices[0]?.value
}
function choose(stepId: string, value: string) {
  parts.value.decisions = { ...parts.value.decisions, [stepId]: value }
}
function setValue(key: string, value: unknown) {
  parts.value.values = { ...parts.value.values, [key]: value }
}
function setAnswer(key: string, value: unknown) {
  parts.value.answers = { ...parts.value.answers, [key]: value }
}
const numberOrNull = (raw: string) =>
  raw.trim() === '' || Number.isNaN(Number(raw)) ? null : Number(raw)
const listText = (value: unknown) =>
  Array.isArray(value) ? value.join(', ') : ''
const splitList = (raw: string) =>
  raw
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean)
const target = (event: Event) => event.target as HTMLInputElement

/** After a run: steps the sample never reached, so their pick made no difference. */
const reached = computed(() =>
  props.result?.valid
    ? new Set(props.result.steps.map((step) => step.node_id).filter(Boolean))
    : null,
)
</script>

<template>
  <div class="drawer-test">
    <section class="dry-column" aria-labelledby="dry-sample">
      <h3 id="dry-sample" class="dry-heading">
        {{ isProcess ? 'Hồ sơ mẫu' : 'Dữ liệu sự kiện mẫu' }}
        <small class="muted"
          >· khi
          {{
            trigger
              ? trigger.label.charAt(0).toLowerCase() + trigger.label.slice(1)
              : 'chưa chọn sự kiện'
          }}</small
        >
      </h3>
      <div v-if="asJson" class="field">
        <label for="sample-data" class="sr-only">Dữ liệu mẫu dạng JSON</label>
        <textarea
          id="sample-data"
          v-model="jsonText"
          class="code-editor"
          spellcheck="false"
        />
        <small v-if="jsonError" class="overdue-text">{{ jsonError }}</small>
        <small v-else class="muted">
          <code>form</code>: câu trả lời biểu mẫu; <code>decisions</code>: nhánh
          của từng bước theo mã bước.
        </small>
      </div>
      <div v-else class="dry-fields">
        <p v-if="inputs.length" class="dry-group">Câu trả lời biểu mẫu</p>
        <template v-for="input in inputs" :key="`form.${input.key}`">
          <label v-if="input.type === 'checkbox'" class="dry-check">
            <input
              type="checkbox"
              :checked="parts.answers[input.key] === true"
              @change="setAnswer(input.key, target($event).checked)"
            />{{ input.label }}
          </label>
          <div
            v-else
            class="field"
            :class="{ wide: input.type === 'textarea' }"
          >
            <label :for="`dry-${input.key}`"
              >{{ input.label
              }}<span v-if="input.required" class="muted"> *</span></label
            >
            <select
              v-if="input.type === 'select'"
              :id="`dry-${input.key}`"
              :value="parts.answers[input.key] ?? ''"
              @change="setAnswer(input.key, target($event).value || null)"
            >
              <option value="">(để trống)</option>
              <option
                v-for="option in input.options ?? []"
                :key="option"
                :value="option"
              >
                {{ option }}
              </option>
            </select>
            <input
              v-else-if="input.type === 'number'"
              :id="`dry-${input.key}`"
              type="number"
              inputmode="decimal"
              :value="parts.answers[input.key] ?? ''"
              @input="setAnswer(input.key, numberOrNull(target($event).value))"
            />
            <input
              v-else
              :id="`dry-${input.key}`"
              :type="input.type === 'date' ? 'date' : 'text'"
              :value="parts.answers[input.key] ?? ''"
              @input="setAnswer(input.key, target($event).value || null)"
            />
          </div>
        </template>
        <p v-if="inputs.length && fields.length" class="dry-group">
          Thông tin chung của hồ sơ
        </p>
        <template v-for="field in fields" :key="field.key">
          <label v-if="field.input === 'checkbox'" class="dry-check">
            <input
              type="checkbox"
              :checked="parts.values[field.key] === true"
              @change="setValue(field.key, target($event).checked)"
            />{{ field.label }}
          </label>
          <div v-else class="field">
            <label :for="`dry-v-${field.key}`">{{ field.label }}</label>
            <select
              v-if="field.input === 'priority'"
              :id="`dry-v-${field.key}`"
              :value="parts.values[field.key] ?? 'normal'"
              @change="setValue(field.key, target($event).value)"
            >
              <option v-for="(text, key) in PRIORITIES" :key="key" :value="key">
                {{ text }}
              </option>
            </select>
            <input
              v-else-if="field.input === 'number'"
              :id="`dry-v-${field.key}`"
              type="number"
              min="0"
              :value="parts.values[field.key] ?? ''"
              @input="
                setValue(field.key, numberOrNull(target($event).value) ?? 0)
              "
            />
            <input
              v-else-if="field.input === 'list'"
              :id="`dry-v-${field.key}`"
              :value="listText(parts.values[field.key])"
              placeholder="cách nhau bằng dấu phẩy"
              @change="setValue(field.key, splitList(target($event).value))"
            />
            <input
              v-else
              :id="`dry-v-${field.key}`"
              :value="parts.values[field.key] ?? ''"
              @input="setValue(field.key, target($event).value)"
            />
          </div>
        </template>
        <p v-if="!inputs.length && !fields.length" class="muted">
          Sự kiện này không có dữ liệu cần điền.
        </p>
      </div>
    </section>

    <section class="dry-column" aria-labelledby="dry-steps">
      <h3 id="dry-steps" class="dry-heading">
        <ListChecks :size="15" /> Mỗi bước đi nhánh nào
      </h3>
      <p v-if="!steps.length" class="muted">
        Luồng không có bước nào để chọn nhánh; đường đi chỉ phụ thuộc dữ liệu.
      </p>
      <ol v-else class="dry-steps">
        <li
          v-for="step in steps"
          :key="step.id"
          :class="{ unreached: reached && !reached.has(step.id) }"
          :title="
            reached && !reached.has(step.id)
              ? 'Lần chạy vừa rồi không đi tới bước này'
              : undefined
          "
        >
          <button
            type="button"
            class="dry-step-name"
            :title="`Xem bước “${step.label}” trên sơ đồ`"
            @click="emit('focus', step.id)"
          >
            <Crosshair :size="13" />{{ step.label }}
          </button>
          <div
            class="segmented"
            role="radiogroup"
            :aria-label="`Nhánh của bước ${step.label}`"
          >
            <button
              v-for="choice in step.choices"
              :key="choice.value"
              type="button"
              role="radio"
              :aria-checked="pick(step.id) === choice.value"
              :class="{ active: pick(step.id) === choice.value }"
              @click="choose(step.id, choice.value)"
            >
              {{ choice.label }}
            </button>
          </div>
        </li>
      </ol>
      <small v-if="steps.length" class="muted">
        Điều kiện tự rẽ theo dữ liệu bên trái. Bước được hỏi lại sau khi trả lại
        thì coi như đồng ý. Chọn sẵn câu trả lời cho bước Hỏi AI thì không gọi
        AI.
      </small>
    </section>

    <div class="drawer-result">
      <button
        class="button"
        :disabled="busy"
        :aria-busy="testing"
        :title="busy && !testing ? 'Đợi thao tác đang chạy xong' : ''"
        @click="run"
      >
        <Play :size="15" />{{ testing ? 'Đang chạy thử…' : 'Chạy thử luồng' }}
      </button>
      <button
        type="button"
        class="link-button"
        :aria-pressed="asJson"
        @click="toggleJson"
      >
        <Braces :size="13" />{{
          asJson ? 'Quay lại nhập từng ô' : 'Xem dạng JSON'
        }}
      </button>
      <p class="muted">
        <Info :size="13" /> Chạy thử không gửi thông báo, không tạo việc, không
        gọi ra ngoài{{ isProcess ? ', không giao hồ sơ cho ai duyệt' : '' }}.
      </p>
      <template v-if="result">
        <p v-if="!result.valid" class="overdue-text">
          Luồng còn lỗi cấu hình, sửa các node được đánh dấu.
        </p>
        <p v-else-if="isProcess && result.outcome">
          Hồ sơ mẫu kết thúc:
          <strong>{{ OUTCOMES[result.outcome] ?? result.outcome }}</strong
          >, xem đường sáng trên canvas.
        </p>
        <p v-else-if="isProcess" class="overdue-text">
          Hồ sơ mẫu dừng giữa chừng, chưa có kết quả. Xem node báo lỗi, hoặc nối
          thêm bước Kết thúc.
        </p>
        <p v-else-if="result.matched">
          Dữ liệu này đi qua <strong>{{ result.steps.length }}</strong> bước,
          xem đường sáng trên canvas.
        </p>
        <p v-else>
          Dữ liệu này <strong>không thỏa điều kiện</strong>; không hành động nào
          chạy.
        </p>
      </template>
    </div>
  </div>
</template>
