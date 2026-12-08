<!-- SPDX-License-Identifier: Apache-2.0 -->
<!-- SPDX-FileCopyrightText: 2026 Desktiny contributors -->
<script setup lang="ts">
import { ref } from 'vue'
import { FolderOpen, Upload } from 'lucide-vue-next'
import { errorText } from '@dx/web-shared/api.ts'
import { api } from '../api'
import { toast } from '../ui/toast'
import DrivePicker from './DrivePicker.vue'
import { uploadToDrive } from './attachments'

/**
 * Add files to a dossier that is already on its way: upload or choose from the drive. Files are only
 * added here, never taken off, so what the approvers decided on stays; each keeps its own time.
 */
const props = defineProps<{ caseId: string; exclude: string[] }>()
const emit = defineEmits<{ added: [] }>()
const picking = ref(false)
const busy = ref(false)
const input = ref<HTMLInputElement>()

async function add(fileIds: string[]) {
  if (!fileIds.length) return
  await api.request(`/cases/${props.caseId}/files`, {
    method: 'POST',
    body: JSON.stringify({ file_ids: fileIds }),
  })
  toast.success(
    fileIds.length === 1
      ? 'Đã gắn thêm 1 tài liệu'
      : `Đã gắn thêm ${fileIds.length} tài liệu`,
  )
  emit('added')
}
async function upload() {
  const chosen = [...(input.value?.files ?? [])]
  if (input.value) input.value.value = ''
  if (!chosen.length) return
  busy.value = true
  const ids: string[] = []
  for (const file of chosen) {
    try {
      ids.push((await uploadToDrive(file)).id)
    } catch (cause) {
      toast.error(
        `Chưa tải được “${file.name}”: ${cause instanceof Error ? cause.message : 'lỗi không rõ'}`,
      )
    }
  }
  try {
    await add(ids)
  } catch (cause) {
    toast.error(errorText(cause))
  } finally {
    busy.value = false
  }
}
async function picked(files: { id: string }[]) {
  picking.value = false
  busy.value = true
  try {
    await add(files.map((file) => file.id))
  } catch (cause) {
    toast.error(errorText(cause))
  } finally {
    busy.value = false
  }
}
</script>
<template>
  <div class="inline-actions">
    <button
      type="button"
      class="button secondary small"
      :disabled="busy"
      @click="input?.click()"
    >
      <Upload :size="14" />{{ busy ? 'Đang gắn…' : 'Tải tệp lên' }}</button
    ><button
      type="button"
      class="button secondary small"
      :disabled="busy"
      @click="picking = true"
    >
      <FolderOpen :size="14" />Chọn từ kho
    </button>
    <input ref="input" type="file" multiple hidden @change="upload" />
    <Teleport to="body">
      <DrivePicker
        v-if="picking"
        :exclude="exclude"
        @close="picking = false"
        @picked="picked"
      />
    </Teleport>
  </div>
</template>
