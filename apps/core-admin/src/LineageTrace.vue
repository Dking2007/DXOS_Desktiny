<!-- SPDX-License-Identifier: Apache-2.0 -->
<!-- SPDX-FileCopyrightText: 2026 Desktiny contributors -->
<script setup lang="ts">
/**
 * One report figure traced back to its source (principle iii): "threshold incidents handled".
 * Click the figure, pick an incident, and read the chain: device and reading → twin version → incident run →
 * Parquet file in the lake (read back, checksum compared) → that export's quality checks. Below, the lineage graph
 * of the datasets and jobs that carried it.
 */
import { computed, ref } from 'vue'
import { useQuery } from '@tanstack/vue-query'
import { AlertTriangle, CheckCircle2, CircleHelp, Database, FileCheck2, Gauge, RadioTower, Workflow, XCircle } from 'lucide-vue-next'
import { formatDate } from '@dx/web-shared/api.ts'
import StatePanel from '@dx/web-shared/components/StatePanel.vue'

type Api = { request: <T>(path: string) => Promise<T> }
const props = defineProps<{ api: Api }>()

interface Quality {
  rows: number | null
  missing: Record<string, number>
  duplicate_ids: number | null
  assertions: { assertion: string; column: string; success: boolean }[]
  freshness?: { oldest: string | null; newest: string | null } | null
}
interface LakePlace {
  export_run_id: string
  exported_at: string
  file: string
  key: string
  found_in_file: boolean | null
  sha256_recorded: string | null
  sha256_matches: boolean | null
  quality: Quality
}
interface Incident {
  run_id: string
  state: string
  handled: boolean
  opened_at: string
  closed_at: string | null
  device: string
  breaches: string[]
  readings: Record<string, number>
  limits: Record<string, number>
  source: {
    record_id: string
    revision: number
    version_id: string
    observed_at: string | null
    readings: Record<string, number>
    written_by: string
    via: 'mqtt' | 'http' | 'direct'
    topic: string | null
    lake: LakePlace | null
  } | null
  lake: LakePlace | null
}
interface Trace {
  metric: {
    name: string
    value: number
    open: number
    not_handled: number
    period_days: number
    workflow: string | null
    definition: string
  }
  traced: { with_source: number; in_lake: number }
  items: Incident[]
  as_of: string
}
interface Graph {
  nodes: { id: string; kind: 'job' | 'dataset'; name: string; namespace?: string }[]
  edges: { from: string; to: string }[]
}

const days = ref(90)
const onlyHandled = ref(true)
const trace = useQuery({
  queryKey: computed(() => ['core', 'trace', 'incidents', days.value]),
  queryFn: () => props.api.request<Trace>(`/lineage/incidents?days=${days.value}`),
})
const graph = useQuery({
  queryKey: ['core', 'lineage'],
  queryFn: () => props.api.request<Graph>('/lineage?limit=500'),
})
const items = computed(() => (trace.data.value?.items ?? []).filter((item) => !onlyHandled.value || item.handled))
const picked = ref<string | null>(null)
const incident = computed(() => items.value.find((item) => item.run_id === picked.value) ?? null)

const STATE: Record<string, string> = {
  succeeded: 'Đã xử lý',
  failed: 'Thất bại',
  cancelled: 'Đã hủy',
  running: 'Đang xử lý',
  waiting: 'Đang chờ người',
  queued: 'Chờ chạy',
}
const VIA = {
  mqtt: 'qua broker MQTT, topic',
  http: 'qua API HTTP của dịch vụ',
  direct: 'giả lập, gọi thẳng (không qua broker)',
}
const short = (value: string | null | undefined, n = 12) => (value ? `${value.slice(0, n)}…` : '—')
function missingTotal(quality: Quality) {
  return Object.values(quality.missing).reduce((sum, value) => sum + value, 0)
}
function qualityOk(quality: Quality) {
  return missingTotal(quality) === 0 && quality.duplicate_ids === 0 && quality.assertions.every((a) => a.success)
}
/** The lineage graph as three columns: what was read, the job, what was written. */
const flows = computed(() => {
  const nodes = new Map((graph.data.value?.nodes ?? []).map((node) => [node.id, node]))
  const jobs = (graph.data.value?.nodes ?? []).filter((node) => node.kind === 'job')
  return jobs
    .map((job) => ({
      job: job.name,
      inputs: (graph.data.value?.edges ?? []).filter((e) => e.to === job.id).map((e) => nodes.get(e.from)!),
      outputs: (graph.data.value?.edges ?? []).filter((e) => e.from === job.id).map((e) => nodes.get(e.to)!),
    }))
    .sort((a, b) => a.job.localeCompare(b.job))
})
const label = (node: { namespace?: string; name: string }) => `${node.namespace ?? ''}/${node.name}`
</script>

<template>
  <section class="card trace-card">
    <header class="card-header">
      <h2>Truy ngược một chỉ số về dữ liệu nguồn</h2>
      <select v-model.number="days" aria-label="Khoảng thời gian" class="period">
        <option :value="7">7 ngày</option>
        <option :value="30">30 ngày</option>
        <option :value="90">90 ngày</option>
        <option :value="365">12 tháng</option>
      </select>
    </header>
    <StatePanel :loading="trace.isPending.value" :error="trace.error.value" @retry="trace.refetch()" />
    <div v-if="trace.data.value" class="card-body">
      <button
        type="button"
        class="figure"
        :aria-expanded="!!picked || items.length > 0"
        @click="picked = items[0]?.run_id ?? null"
      >
        <Gauge :size="22" aria-hidden="true" />
        <span class="figure-number">{{ trace.data.value.metric.value }}</span>
        <span class="figure-text">
          <strong>{{ trace.data.value.metric.name }}</strong>
          <small>{{ trace.data.value.metric.definition }}</small>
          <small>
            {{ trace.data.value.metric.period_days }} ngày qua · đang mở {{ trace.data.value.metric.open }} · không
            thành công {{ trace.data.value.metric.not_handled }} · truy được nguồn
            {{ trace.data.value.traced.with_source }}/{{ trace.data.value.metric.value }} · đã có trong hồ dữ liệu
            {{ trace.data.value.traced.in_lake }}/{{ trace.data.value.metric.value }} · số liệu lúc
            {{ formatDate(trace.data.value.as_of, true) }}
          </small>
        </span>
      </button>
      <p v-if="!trace.data.value.metric.workflow" class="notice">
        Chưa đặt quy trình sự cố (biến <code>OT_INCIDENT_WORKFLOW</code>); chỉ số đếm mọi lượt chạy mở từ cảnh báo.
      </p>

      <div class="trace-columns">
        <div class="incident-list">
          <label class="only-handled"><input v-model="onlyHandled" type="checkbox" />Chỉ sự cố đã xử lý</label>
          <p v-if="!items.length" class="muted">Không có sự cố trong kỳ. Chạy <code>make demo-ot</code> để tạo.</p>
          <button
            v-for="item in items"
            :key="item.run_id"
            type="button"
            class="incident-row"
            :class="{ active: item.run_id === incident?.run_id }"
            :aria-pressed="item.run_id === incident?.run_id"
            @click="picked = item.run_id"
          >
            <span class="mono">{{ item.device }}</span>
            <span>{{ item.breaches.join(', ') }} · {{ STATE[item.state] ?? item.state }}</span>
            <small class="muted">{{ formatDate(item.opened_at, true) }}</small>
          </button>
        </div>

        <ol v-if="incident" class="chain" aria-label="Chuỗi nguồn gốc của sự cố">
          <li>
            <span class="chain-icon"><RadioTower :size="18" /></span>
            <div>
              <h3>Thiết bị và số đo</h3>
              <p>
                <span class="mono">{{ incident.device }}</span> gửi
                <template v-if="incident.source">
                  {{ VIA[incident.source.via] }}
                  <span v-if="incident.source.topic" class="mono">{{ incident.source.topic }}</span>
                  lúc {{ incident.source.observed_at ? formatDate(incident.source.observed_at, true) : '—' }}
                </template>
              </p>
              <table class="mini-table">
                <thead>
                  <tr><th>Số đo</th><th class="num">Giá trị</th><th class="num">Ngưỡng</th></tr>
                </thead>
                <tbody>
                  <tr v-for="(value, key) in incident.source?.readings ?? incident.readings" :key="key">
                    <td>{{ key }}</td>
                    <td class="num" :class="{ 'overdue-text': incident.breaches.includes(String(key)) }">{{ value }}</td>
                    <td class="num">{{ incident.limits[key] ?? '—' }}</td>
                  </tr>
                </tbody>
              </table>
              <small class="muted">Ghi bởi <span class="mono">{{ incident.source?.written_by ?? '—' }}</span></small>
            </div>
          </li>
          <li>
            <span class="chain-icon"><Database :size="18" /></span>
            <div>
              <h3>Bản sao số</h3>
              <p v-if="incident.source">
                Bản ghi <span class="mono">{{ short(incident.source.record_id) }}</span>, phiên bản
                <strong>{{ incident.source.revision }}</strong> là phiên bản vượt ngưỡng
                (<span class="mono">{{ short(incident.source.version_id) }}</span>).
              </p>
              <p v-else class="muted">Không tìm thấy phiên bản bản sao số của sự cố này.</p>
            </div>
          </li>
          <li>
            <span class="chain-icon"><Workflow :size="18" /></span>
            <div>
              <h3>Quy trình sự cố</h3>
              <p>
                Lượt chạy <span class="mono">{{ short(incident.run_id) }}</span> ·
                <strong>{{ STATE[incident.state] ?? incident.state }}</strong> · mở
                {{ formatDate(incident.opened_at, true) }}<template v-if="incident.closed_at">
                  · đóng {{ formatDate(incident.closed_at, true) }}</template
                >
              </p>
            </div>
          </li>
          <li v-for="place in [
            { title: 'Hồ dữ liệu: lượt chạy sự cố', lake: incident.lake, dataset: 'workflow_runs' },
            { title: 'Hồ dữ liệu: phiên bản bản sao số', lake: incident.source?.lake ?? null, dataset: 'record_versions' },
          ]" :key="place.dataset">
            <span class="chain-icon"><FileCheck2 :size="18" /></span>
            <div>
              <h3>{{ place.title }}</h3>
              <template v-if="place.lake">
                <p class="mono file-name">{{ place.lake.file }}</p>
                <p>
                  Xuất lúc {{ formatDate(place.lake.exported_at, true) }}, lượt xuất
                  <span class="mono">{{ short(place.lake.export_run_id, 8) }}</span>.
                </p>
                <ul class="checks">
                  <li :class="place.lake.found_in_file ? 'ok' : 'bad'">
                    <component :is="place.lake.found_in_file ? CheckCircle2 : place.lake.found_in_file === null ? CircleHelp : XCircle" :size="15" />
                    {{
                      place.lake.found_in_file
                        ? 'Đọc lại tệp bằng DuckDB: có đúng dòng này'
                        : place.lake.found_in_file === null
                          ? 'Không đọc được tệp'
                          : 'Không thấy dòng này trong tệp'
                    }}
                  </li>
                  <li :class="place.lake.sha256_matches ? 'ok' : 'bad'">
                    <component :is="place.lake.sha256_matches ? CheckCircle2 : XCircle" :size="15" />
                    SHA-256 {{ place.lake.sha256_matches ? 'khớp' : 'KHÔNG khớp' }} với lúc xuất
                    (<span class="mono">{{ short(place.lake.sha256_recorded, 10) }}</span>)
                  </li>
                  <li :class="qualityOk(place.lake.quality) ? 'ok' : 'bad'">
                    <component :is="qualityOk(place.lake.quality) ? CheckCircle2 : AlertTriangle" :size="15" />
                    Lượt xuất này: {{ place.lake.quality.rows }} dòng, thiếu {{ missingTotal(place.lake.quality) }}
                    ô ở cột khóa ({{ Object.keys(place.lake.quality.missing).join(', ') }}), trùng
                    {{ place.lake.quality.duplicate_ids }} id;
                    <template v-for="(a, i) in place.lake.quality.assertions" :key="i"
                      >{{ i ? ', ' : '' }}{{ a.assertion }}({{ a.column }}) {{ a.success ? 'đạt' : 'không đạt' }}</template
                    >
                  </li>
                </ul>
              </template>
              <p v-else class="muted">
                Chưa có trong hồ dữ liệu:
                {{ place.dataset === 'workflow_runs' && !incident.closed_at ? 'lượt chạy còn mở (chỉ lượt đã đóng mới được xuất)' : 'chưa tới lượt xuất kế tiếp (core-worker tự xuất định kỳ)' }}.
              </p>
            </div>
          </li>
        </ol>
        <div v-else class="muted chain-empty">Bấm vào con số hoặc chọn một sự cố để xem nguồn gốc.</div>
      </div>
    </div>
  </section>

  <section class="card trace-card">
    <header class="card-header">
      <h2>Đồ thị phả hệ</h2>
      <span class="muted">Bộ dữ liệu vào → công việc → bộ dữ liệu ra, theo sự kiện OpenLineage</span>
    </header>
    <StatePanel
      :loading="graph.isPending.value"
      :error="graph.error.value"
      :empty="!flows.length"
      compact
      title="Chưa có sự kiện phả hệ"
      @retry="graph.refetch()"
    />
    <div v-if="flows.length" class="card-body flows">
      <div v-for="flow in flows" :key="flow.job" class="flow">
        <div class="flow-side">
          <span v-for="node in flow.inputs" :key="node.id" class="flow-node mono">{{ label(node) }}</span>
        </div>
        <span class="flow-arrow" aria-hidden="true">→</span>
        <span class="flow-job mono">{{ flow.job }}</span>
        <span class="flow-arrow" aria-hidden="true">→</span>
        <div class="flow-side">
          <span v-for="node in flow.outputs" :key="node.id" class="flow-node mono">{{ label(node) }}</span>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.period {
  width: auto;
  min-width: 130px;
}
.trace-card + .trace-card {
  margin-top: 20px;
}
.figure {
  display: grid;
  grid-template-columns: auto auto 1fr;
  gap: 14px;
  align-items: center;
  width: 100%;
  padding: 16px 18px;
  border: 1px solid var(--border);
  border-radius: 10px;
  background: var(--surface);
  color: inherit;
  font: inherit;
  text-align: left;
  cursor: pointer;
}
.figure:hover {
  background: var(--surface-2);
}
.figure-number {
  font-size: 40px;
  font-weight: 700;
  line-height: 1;
  font-variant-numeric: tabular-nums;
}
.figure-text {
  display: grid;
  gap: 3px;
}
.figure-text small {
  color: var(--muted);
}
.trace-columns {
  display: grid;
  grid-template-columns: minmax(220px, 300px) minmax(0, 1fr);
  gap: 20px;
  margin-top: 18px;
}
.incident-list {
  display: grid;
  align-content: start;
  gap: 6px;
}
.only-handled {
  display: inline-flex;
  gap: 8px;
  align-items: center;
  font-size: 14px;
}
.incident-row {
  display: grid;
  gap: 2px;
  padding: 9px 12px;
  border: 1px solid var(--border);
  border-radius: 8px;
  background: var(--surface);
  color: inherit;
  font: inherit;
  font-size: 14px;
  text-align: left;
  cursor: pointer;
}
.incident-row.active {
  border-color: var(--primary, #1e3a5f);
  box-shadow: inset 3px 0 0 var(--primary, #1e3a5f);
}
.chain {
  display: grid;
  gap: 0;
  margin: 0;
  padding: 0;
  list-style: none;
}
.chain > li {
  display: grid;
  grid-template-columns: 34px 1fr;
  gap: 12px;
  padding: 0 0 18px;
  position: relative;
}
.chain > li:not(:last-child)::before {
  content: '';
  position: absolute;
  left: 16px;
  top: 34px;
  bottom: 0;
  width: 1px;
  background: var(--border);
}
.chain-icon {
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  border: 1px solid var(--border);
  border-radius: 50%;
  background: var(--surface);
}
.chain h3 {
  margin: 6px 0 4px;
  font-size: 15px;
}
.chain p {
  margin: 0 0 6px;
}
.file-name {
  overflow-wrap: anywhere;
}
.mini-table {
  width: auto;
  min-width: 280px;
  margin: 4px 0 6px;
  font-size: 14px;
}
.mini-table th,
.mini-table td {
  padding: 4px 10px;
}
.num {
  text-align: right;
  font-variant-numeric: tabular-nums;
}
.checks {
  display: grid;
  gap: 4px;
  margin: 6px 0 0;
  padding: 0;
  list-style: none;
  font-size: 14px;
}
.checks li {
  display: flex;
  gap: 6px;
  align-items: flex-start;
}
.checks li.ok svg {
  color: var(--success, #15803d);
}
.checks li.bad svg {
  color: var(--danger, #b42318);
}
.chain-empty {
  padding: 24px;
}
.flows {
  display: grid;
  gap: 10px;
}
.flow {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto auto auto minmax(0, 1fr);
  gap: 10px;
  align-items: center;
}
.flow-side {
  display: grid;
  gap: 4px;
}
.flow-node,
.flow-job {
  padding: 5px 9px;
  border: 1px solid var(--border);
  border-radius: 6px;
  font-size: 12.5px;
  overflow-wrap: anywhere;
}
.flow-job {
  background: var(--surface-2);
  font-weight: 600;
}
.flow-arrow {
  color: var(--muted);
}
@media (max-width: 900px) {
  .trace-columns,
  .flow {
    grid-template-columns: 1fr;
  }
  .flow-arrow {
    display: none;
  }
}
</style>
