<!-- SPDX-License-Identifier: Apache-2.0 -->
<!-- SPDX-FileCopyrightText: 2026 Desktiny contributors -->
<script setup lang="ts">
import { ref } from 'vue'
import { FolderOpen, Paperclip, Upload, X } from 'lucide-vue-next'
import { toast } from '../ui/toast'
import DrivePicker from './DrivePicker.vue'
import { uploadToDrive, type AttachedFile } from './attachments'

/**
 * Files of a dossier being written: upload here or choose from any drive folder, and take back.
 * An upload still running when this is unmounted (the dialog was discarded) attaches to nothing: an
 * unmounted component emits no more, so the file cannot land in the next dossier.
 */
defineProps<{ disabled?: boolean }>()
const files = defineModel<AttachedFile[]>({ required: true })
const uploading = defineModel<boolean>('uploading', { default: false })
const picking = ref(false)
const input = ref<HTMLInputElement>()
function attach(added: AttachedFile[]) {
  const known = new Set(files.value.map((file) => file.id))
  files.value = [...files.value, ...added.filter((file) => !known.has(file.id))]
}
async function upload() {
  const chosen = [...(input.value?.files ?? [])]
  if (input.value) input.value.value = ''
  if (!chosen.length) return
  uploading.value = true
  for (const file of chosen) {
    try {
      attach([await uploadToDrive(file)])
    } catch (cause) {
      toast.error(`Chưa tải được “${file.name}”: ${cause instanceof Error ? cause.message : 'lỗi không rõ'}`)
    }
  }
  uploading.value = false
}
</script>
<template>
  <div>
    <div class="inline-actions case-attach">
      <button type="button" class="button secondary small" :disabled="disabled || uploading" @click="input?.click()">
        <Upload :size="14" />{{ uploading ? 'Đang tải lên…' : 'Tải tệp lên' }}</button
      ><button type="button" class="button secondary small" :disabled="disabled || uploading" @click="picking = true">
        <FolderOpen :size="14" />Chọn từ kho
      </button>
      <input ref="input" type="file" multiple hidden @change="upload" />
    </div>
    <p v-if="!files.length" class="muted">Chưa đính kèm tệp nào. Có thể bổ sung sau, trước khi chuyển duyệt.</p>
    <div class="case-document-list">
      <div v-for="file in files" :key="file.id" class="case-selection">
        <Paperclip :size="15" aria-hidden="true" /><span class="case-file-name grow" :title="file.name ?? ''">{{
          file.name
        }}</span
        ><button
          type="button"
          class="icon-button"
          :aria-label="`Bỏ ${file.name}`"
          title="Bỏ khỏi hồ sơ"
          :disabled="disabled"
          @click="files = files.filter((item) => item.id !== file.id)"
        >
          <X :size="15" />
        </button>
      </div>
    </div>
    <!-- Outside the form around this field: pressing Enter in the picker's search must not submit that form. -->
    <Teleport to="body">
      <DrivePicker
        v-if="picking"
        :exclude="files.map((file) => file.id)"
        @close="picking = false"
        @picked="
          (added) => {
            attach(added)
            picking = false
          }
        "
      />
    </Teleport>
  </div>
</template>
<style scoped>
.case-attach {
  margin: 8px 0 10px;
}
.case-file-name {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
