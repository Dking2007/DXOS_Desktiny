<!-- SPDX-License-Identifier: Apache-2.0 -->
<!-- SPDX-FileCopyrightText: 2026 Desktiny contributors -->
<!-- Plugin pages (routes with meta.plugin) stay mounted, hidden, after you leave them, so going back
     shows the plugin as you left it instead of loading it again. Not <KeepAlive>: it moves the DOM,
     and an iframe that is moved reloads. -->
<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import PluginFrames, { type PluginPlace } from './PluginFrames.vue'

const KEEP = 5
const route = useRoute()
const current = computed(() => {
  const place = route.meta.plugin as PluginPlace | undefined
  if (!place) return null
  const only = { plugin_id: String(route.params.pluginId), index: Number(route.params.index) }
  return { key: `${place}:${only.plugin_id}:${only.index}`, place, only }
})
const open = ref<NonNullable<(typeof current)['value']>[]>([])
watch(
  current,
  (page) => {
    // Oldest opened goes first; never reorder, since moving a frame would reload it.
    if (page && !open.value.some((entry) => entry.key === page.key)) open.value = [...open.value, page].slice(-KEEP)
  },
  { immediate: true },
)
</script>
<template>
  <div v-for="page in open" v-show="page.key === current?.key" :key="page.key">
    <PluginFrames :place="page.place" :only="page.only" :active="page.key === current?.key" bare />
  </div>
</template>
