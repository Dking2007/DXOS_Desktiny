<!-- SPDX-License-Identifier: Apache-2.0 -->
<!-- SPDX-FileCopyrightText: 2026 Desktiny contributors -->
<script setup lang="ts">
// Who published a pack or plugin .zip, as Workspace checked it (dx_workspace/pack_signing.py).
import { ShieldAlert, ShieldCheck } from 'lucide-vue-next'
import { computed } from 'vue'

export interface PublisherCheck {
  state: 'verified' | 'unsigned' | 'untrusted'
  publisher: string | null
  key_id: string | null
  digest: string
}

const props = defineProps<{ signature: PublisherCheck | null | undefined }>()
const text = computed(() => {
  const s = props.signature
  if (!s) return ''
  if (s.state === 'verified')
    return `Đã xác minh nhà phát hành: ${s.publisher}. Nội dung đúng như khi được ký.`
  if (s.state === 'untrusted')
    return `Gói được ký bằng khóa “${s.key_id}”, nhưng tổ chức chưa tin cậy khóa này: chưa xác minh được ai phát hành.`
  return 'Gói chưa được ký: chưa xác minh được ai phát hành và gói có bị sửa hay không. Chỉ cài khi biết rõ nguồn.'
})
</script>
<template>
  <p
    v-if="signature"
    class="publisher-check"
    :class="signature.state"
    role="note"
  >
    <component
      :is="signature.state === 'verified' ? ShieldCheck : ShieldAlert"
      :size="16"
      aria-hidden="true"
    />
    <span>{{ text }}</span>
  </p>
</template>
<style scoped>
.publisher-check {
  display: flex;
  gap: var(--space-2);
  align-items: flex-start;
  margin: 0;
  padding: var(--space-2) var(--space-3);
  border-radius: var(--radius-control);
  font-size: 0.875rem;
  line-height: 1.45;
  background: var(--amber-soft);
  color: var(--amber-ink);
}
.publisher-check.verified {
  background: var(--teal-soft);
  color: var(--teal-ink);
}
.publisher-check svg {
  flex: none;
  margin-top: 2px;
}
</style>
