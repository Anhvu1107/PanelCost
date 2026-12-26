<script setup lang="ts">
import { ref } from 'vue'
import { num } from './api'
const model = defineModel<string>({ required: true })
defineProps<{ name: string; label: string; unit: string; compact?: boolean }>()
const editing = ref(false)
const entry = ref('')
function focus(event: Event) {
  const el = event.target as HTMLInputElement
  editing.value = true
  entry.value = model.value.replace('.', ',')
  el.value = entry.value
  el.select()
}
function change(event: Event) {
  const raw = (event.target as HTMLInputElement).value.trim()
  entry.value = raw
  model.value = (/^\d{1,3}(\.\d{3})+(,\d+)?$/.test(raw) ? raw.replaceAll('.', '') : raw).replace(
    ',',
    '.',
  )
}
</script>
<template>
  <label :class="{ compact }">
    <span v-if="!compact">{{ label }}</span>
    <span class="control">
      <input
        :name="name"
        :aria-label="label"
        inputmode="decimal"
        :value="editing ? entry : !model || isNaN(Number(model)) ? model : num(model)"
        @focus="focus"
        @blur="editing = false"
        @input="change"
      />
      <span>{{ unit }}</span>
    </span>
  </label>
</template>
