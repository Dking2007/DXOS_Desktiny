<!-- SPDX-License-Identifier: Apache-2.0 -->
<!-- SPDX-FileCopyrightText: 2026 Desktiny contributors -->
<script setup lang="ts">
import { computed, ref } from 'vue'
import { useQuery } from '@tanstack/vue-query'
import {
  ChevronRight,
  FileText,
  Folder as FolderIcon,
  Search,
} from 'lucide-vue-next'
import type { Page } from '@dx/web-shared/api.ts'
import { formatDate, formatSize, queryString } from '@dx/web-shared/api.ts'
import type { DriveFile, Folder } from '@dx/web-shared/types.ts'
import ModalDialog from '@dx/web-shared/components/ModalDialog.vue'
import StatePanel from '@dx/web-shared/components/StatePanel.vue'
import { api } from '../api'

/** Choose files already in the drive: browse one's own or shared folders, or find a file by name anywhere. */
const props = defineProps<{ exclude?: string[] }>()
const emit = defineEmits<{ close: []; picked: [files: DriveFile[]] }>()
const search = ref('')
const query = ref('')
const place = ref<'mine' | 'shared'>('mine')
// The folders opened from the top of the chosen place; the last one is where we are.
const trail = ref<Folder[]>([])
const here = computed(() => trail.value.at(-1)?.id)
const atSharedTop = computed(() => place.value === 'shared' && !here.value)
const files = useQuery({
  queryKey: computed(() => [
    'drive',
    'picker',
    query.value,
    place.value,
    here.value,
  ]),
  queryFn: () =>
    api.request<Page<DriveFile>>(
      `/drive/files${queryString(
        query.value
          ? { limit: 100, q: query.value }
          : {
              limit: 100,
              folder_id: here.value,
              shared: atSharedTop.value || undefined,
            },
      )}`,
    ),
})
const folders = useQuery({
  queryKey: computed(() => ['folders', 'picker', place.value, here.value]),
  enabled: computed(() => !query.value),
  queryFn: () =>
    api.request<Page<Folder>>(
      `/drive/folders${queryString({ limit: 200, parent_id: here.value, shared: atSharedTop.value || undefined })}`,
    ),
})
// Whole files, not ids: a file ticked in one folder or search stays chosen when the next one no longer lists it.
const chosen = ref<DriveFile[]>([])
const isChosen = (id: string) => chosen.value.some((file) => file.id === id)
const items = computed(() =>
  (files.data.value?.items ?? []).filter((f) => !props.exclude?.includes(f.id)),
)
const subfolders = computed(() =>
  query.value ? [] : (folders.data.value?.items ?? []),
)
function toggle(file: DriveFile) {
  chosen.value = isChosen(file.id)
    ? chosen.value.filter((x) => x.id !== file.id)
    : [...chosen.value, file]
}
function go(to: 'mine' | 'shared') {
  place.value = to
  trail.value = []
  clearSearch()
}
function open(folder: Folder) {
  trail.value = [...trail.value, folder]
}
function back(depth: number) {
  trail.value = trail.value.slice(0, depth)
}
function clearSearch() {
  search.value = ''
  query.value = ''
}
const emptyTitle = computed(() =>
  query.value
    ? 'Không có tệp nào khớp'
    : here.value
      ? 'Thư mục này chưa có tệp'
      : place.value === 'shared'
        ? 'Chưa ai chia sẻ tệp với bạn'
        : 'Chưa có tệp ở thư mục gốc',
)
</script>
<template>
  <ModalDialog title="Chọn từ kho tài liệu" @close="emit('close')">
    <form
      class="search-box picker-search"
      role="search"
      @submit.prevent="query = search.trim()"
    >
      <Search :size="16" /><input
        v-model="search"
        type="search"
        placeholder="Tìm theo tên tệp ở mọi thư mục…"
        aria-label="Tìm tệp"
      /><button class="button small">Tìm</button>
    </form>
    <div v-if="query" class="picker-nav">
      <span class="muted">Kết quả tìm “{{ query }}” ở mọi thư mục</span>
      <button type="button" class="button small secondary" @click="clearSearch">
        Xem theo thư mục
      </button>
    </div>
    <div v-else class="picker-nav">
      <div class="segmented" role="group" aria-label="Nơi chọn tệp">
        <button
          type="button"
          :class="{ active: place === 'mine' }"
          :aria-pressed="place === 'mine'"
          @click="go('mine')"
        >
          Của tôi
        </button>
        <button
          type="button"
          :class="{ active: place === 'shared' }"
          :aria-pressed="place === 'shared'"
          @click="go('shared')"
        >
          Được chia sẻ
        </button>
      </div>
      <nav class="picker-trail" aria-label="Đường dẫn thư mục">
        <button
          type="button"
          class="link-button"
          :disabled="!trail.length"
          @click="back(0)"
        >
          {{ place === 'shared' ? 'Được chia sẻ' : 'Tài liệu của tôi' }}
        </button>
        <template v-for="(folder, index) in trail" :key="folder.id">
          <ChevronRight :size="14" aria-hidden="true" />
          <button
            type="button"
            class="link-button"
            :disabled="index === trail.length - 1"
            @click="back(index + 1)"
          >
            {{ folder.name }}
          </button>
        </template>
      </nav>
    </div>
    <StatePanel
      :loading="files.isPending.value || (!query && folders.isPending.value)"
      :error="files.error.value || folders.error.value"
      :empty="!!files.data.value && !items.length && !subfolders.length"
      compact
      :title="emptyTitle"
      :description="
        query
          ? ''
          : 'Mở một thư mục, hoặc gõ tên để tìm trong mọi thư mục bạn được xem.'
      "
      @retry="(files.refetch(), folders.refetch())"
    />
    <div v-if="subfolders.length || items.length" class="picker-list">
      <button
        v-for="folder in subfolders"
        :key="folder.id"
        type="button"
        class="list-row picker-row picker-folder"
        @click="open(folder)"
      >
        <FolderIcon :size="16" aria-hidden="true" class="picker-icon" />
        <span class="grow picker-name" :title="folder.name">{{
          folder.name
        }}</span>
        <ChevronRight :size="16" aria-hidden="true" class="picker-icon" />
      </button>
      <label v-for="file in items" :key="file.id" class="list-row picker-row">
        <input
          type="checkbox"
          :checked="isChosen(file.id)"
          @change="toggle(file)"
        />
        <FileText :size="16" aria-hidden="true" class="picker-icon" />
        <span class="grow"
          ><span class="picker-name" :title="file.name">{{ file.name }}</span
          ><small class="muted"
            >{{ formatSize(file.size ?? 0) }} ·
            {{ formatDate(file.created_at) }}</small
          ></span
        >
      </label>
    </div>
    <div class="form-actions">
      <button type="button" class="button secondary" @click="emit('close')">
        Hủy
      </button>
      <button
        type="button"
        class="button"
        :disabled="!chosen.length"
        :title="chosen.length ? '' : 'Chọn ít nhất một tệp.'"
        @click="emit('picked', chosen)"
      >
        {{ chosen.length ? `Đính kèm ${chosen.length} tệp` : 'Đính kèm tệp' }}
      </button>
    </div>
  </ModalDialog>
</template>
<style scoped>
.picker-search {
  margin-bottom: 12px;
}
.picker-nav {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px 16px;
  margin-bottom: 12px;
}
.picker-trail {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px;
  min-width: 0;
  color: var(--muted);
}
.picker-trail .link-button:disabled {
  color: var(--navy);
  font-weight: 600;
  opacity: 1;
  cursor: default;
}
.picker-folder {
  width: 100%;
  border: 0;
  border-bottom: 1px solid var(--border);
  background: none;
  text-align: left;
  font: inherit;
  color: inherit;
}
.picker-folder:hover {
  background: var(--canvas);
}
.picker-list {
  max-height: min(50dvh, 420px);
  overflow-y: auto;
  border: 1px solid var(--border);
  border-radius: var(--radius);
}
.picker-row {
  cursor: pointer;
  padding: 12px 16px;
  gap: 12px;
}
.picker-icon {
  flex-shrink: 0;
  color: var(--muted);
}
.picker-name {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-weight: 600;
}
</style>
