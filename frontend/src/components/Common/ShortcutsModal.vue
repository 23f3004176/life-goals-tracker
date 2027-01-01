<script setup>
import { ref, watch } from 'vue'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'
import ToggleSwitch from '@/components/Common/ToggleSwitch.vue'
import { SHORTCUT_GROUPS, areShortcutsEnabled, setShortcutsEnabled } from '@/utils/shortcuts'

const props = defineProps({
  open: { type: Boolean, default: false }
})
const emit = defineEmits(['close'])

const enabled = ref(areShortcutsEnabled())

watch(() => props.open, (isOpen) => {
  if (isOpen) enabled.value = areShortcutsEnabled()
})

function onToggleEnabled(val) {
  enabled.value = setShortcutsEnabled(val)
}
</script>

<template>
  <teleport to="body">
    <div v-if="open" class="sc-backdrop" role="dialog" aria-modal="true" aria-label="Keyboard shortcuts" @click.self="emit('close')">
      <div class="sc-card surface-card">
        <div class="sc-head">
          <div>
            <h2>Keyboard Shortcuts</h2>
            <p class="sc-sub">Navigate Sankalp calmly without lifting your hands.</p>
          </div>
          <button type="button" class="icon-btn" aria-label="Close shortcuts guide" @click="emit('close')">
            <HeritageIcon name="x" :size="18" />
          </button>
        </div>

        <div class="sc-toggle-wrap">
          <ToggleSwitch
            id="shortcuts-modal-toggle"
            :model-value="enabled"
            label="Enable single-key shortcuts"
            description="Turn off if you prefer using mouse/touch or assistive keyboard navigation."
            @update:model-value="onToggleEnabled"
          />
        </div>

        <div class="sc-groups">
          <div v-for="group in SHORTCUT_GROUPS" :key="group.title" class="sc-group">
            <h3>{{ group.title }}</h3>
            <ul class="sc-list">
              <li v-for="item in group.items" :key="item.label" class="sc-item">
                <span class="sc-label">{{ item.label }}</span>
                <span class="sc-keys">
                  <kbd v-for="(k, idx) in item.keys" :key="idx" class="sc-kbd">{{ k }}</kbd>
                </span>
              </li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  </teleport>
</template>

<style scoped>
.sc-backdrop {
  position: fixed;
  inset: 0;
  z-index: 1000;
  background: rgba(14, 24, 26, 0.6);
  -webkit-backdrop-filter: blur(4px);
  backdrop-filter: blur(4px);
  display: grid;
  place-items: center;
  padding: 20px;
}
.sc-card {
  width: 100%;
  max-width: 680px;
  max-height: 86vh;
  overflow-y: auto;
  padding: 24px;
  border-radius: 18px;
  box-shadow: var(--shadow-lg);
}
.sc-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 12px;
}
.sc-head h2 {
  font-size: 1.35rem;
}
.sc-sub {
  font-size: 0.85rem;
  color: var(--text-muted);
  margin-top: 2px;
}
.sc-toggle-wrap {
  padding: 4px 12px;
  margin-bottom: 16px;
  border-radius: 12px;
  background: var(--bg-inset);
  border: 1px solid var(--border);
}
.sc-groups {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 20px;
}
.sc-group h3 {
  font-family: var(--font-body);
  font-size: 0.78rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--gold);
  margin-bottom: 10px;
}
.sc-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.sc-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  font-size: 0.85rem;
  padding-bottom: 6px;
  border-bottom: 1px dashed var(--border);
}
.sc-label {
  color: var(--text-secondary);
}
.sc-keys {
  display: inline-flex;
  gap: 4px;
  flex-shrink: 0;
}
.sc-kbd {
  font-family: ui-monospace, SFMono-Regular, monospace;
  font-size: 0.72rem;
  font-weight: 700;
  padding: 2px 7px;
  border-radius: 6px;
  background: var(--bg-inset);
  border: 1px solid var(--border-strong);
  color: var(--text-primary);
}
@media (max-width: 640px) {
  .sc-groups {
    grid-template-columns: 1fr;
  }
}
</style>
