<script setup>
defineProps({
  modelValue: { type: Boolean, default: false },
  label: { type: String, required: true },
  description: { type: String, default: '' },
  disabled: { type: Boolean, default: false },
  id: { type: String, default: '' }
})

const emit = defineEmits(['update:modelValue', 'change'])

function toggle(e, disabled, modelValue) {
  if (disabled) return
  e?.preventDefault?.()
  const next = !modelValue
  emit('update:modelValue', next)
  emit('change', next)
}
</script>

<template>
  <div class="toggle-row" :class="{ disabled }">
    <div class="toggle-copy" @click="toggle($event, disabled, modelValue)">
      <span class="toggle-label">{{ label }}</span>
      <span v-if="description" class="toggle-desc">{{ description }}</span>
    </div>
    <button
      :id="id || undefined"
      type="button"
      role="switch"
      class="toggle-track"
      :class="{ checked: modelValue }"
      :aria-checked="modelValue ? 'true' : 'false'"
      :aria-label="label"
      :disabled="disabled"
      @click="toggle($event, disabled, modelValue)"
      @keydown.space.prevent="toggle($event, disabled, modelValue)"
      @keydown.enter.prevent="toggle($event, disabled, modelValue)"
    >
      <span class="toggle-thumb"></span>
    </button>
  </div>
</template>

<style scoped>
.toggle-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 10px 0;
}
.toggle-row.disabled {
  opacity: 0.55;
  pointer-events: none;
}
.toggle-copy {
  display: flex;
  flex-direction: column;
  gap: 2px;
  cursor: pointer;
  min-width: 0;
}
.toggle-label {
  font-size: 0.92rem;
  font-weight: 600;
  color: var(--text-primary);
}
.toggle-desc {
  font-size: 0.8rem;
  color: var(--text-muted);
  line-height: 1.4;
}
.toggle-track {
  position: relative;
  flex-shrink: 0;
  width: 46px;
  height: 26px;
  padding: 3px;
  border-radius: 999px;
  border: 1px solid var(--border-strong);
  background: var(--bg-inset);
  cursor: pointer;
  transition: background-color var(--t-fast), border-color var(--t-fast);
}
.toggle-track:focus-visible {
  outline: 2px solid var(--gold);
  outline-offset: 2px;
}
.toggle-track.checked {
  background: var(--sindoor);
  border-color: var(--sindoor);
}
.toggle-thumb {
  display: block;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: #fffdf8;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.22);
  transform: translateX(0);
  transition: transform var(--t-fast);
}
.toggle-track.checked .toggle-thumb {
  transform: translateX(20px);
}
@media (prefers-reduced-motion: reduce) {
  .toggle-track,
  .toggle-thumb {
    transition: none;
  }
}
</style>
