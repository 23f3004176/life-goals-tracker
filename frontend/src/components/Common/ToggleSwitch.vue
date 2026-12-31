<script setup>
const props = defineProps({
  modelValue: { type: Boolean, default: false },
  label: { type: String, required: true },
  description: { type: String, default: '' },
  disabled: { type: Boolean, default: false },
  id: { type: String, default: '' }
})

const emit = defineEmits(['update:modelValue', 'change'])

function toggle(e) {
  if (props.disabled) return
  e?.preventDefault?.()
  e?.stopPropagation?.()
  const next = !props.modelValue
  emit('update:modelValue', next)
  emit('change', next)
}
</script>

<template>
  <div class="toggle-row" :class="{ disabled: props.disabled }">
    <div class="toggle-copy" @click="toggle">
      <span class="toggle-label">{{ props.label }}</span>
      <span v-if="props.description" class="toggle-desc">{{ props.description }}</span>
    </div>
    <button
      :id="props.id || undefined"
      type="button"
      role="switch"
      class="toggle-track"
      :class="{ checked: props.modelValue }"
      :aria-checked="props.modelValue ? 'true' : 'false'"
      :aria-label="props.label"
      :disabled="props.disabled"
      @click="toggle"
      @keydown.space.prevent="toggle"
      @keydown.enter.prevent="toggle"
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
  user-select: none;
  -webkit-tap-highlight-color: transparent;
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
  box-sizing: border-box;
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: flex-start;
  flex-shrink: 0;
  width: 48px;
  height: 26px;
  padding: 2px;
  border-radius: 999px;
  border: 1.5px solid var(--border-strong);
  background: var(--bg-inset);
  cursor: pointer;
  appearance: none;
  -webkit-appearance: none;
  -webkit-tap-highlight-color: transparent;
  touch-action: manipulation;
  transition: background-color var(--t-fast), border-color var(--t-fast);
}
.toggle-track:hover:not(:disabled) {
  border-color: var(--gold);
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
  width: 19px;
  height: 19px;
  border-radius: 50%;
  background: #fffdf8;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.28);
  transform: translateX(0);
  pointer-events: none;
  transition: transform var(--t-fast);
}
.toggle-track.checked .toggle-thumb {
  transform: translateX(22px);
}
@media (prefers-reduced-motion: reduce) {
  .toggle-track,
  .toggle-thumb {
    transition: none;
  }
}
</style>
