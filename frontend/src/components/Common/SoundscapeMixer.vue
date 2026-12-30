<script setup>
import { reactive, ref, watch, onUnmounted } from 'vue'
import { applySoundscape, getPreset, playTempleBell, stopSoundscape } from '@/utils/soundscape'

const props = defineProps({
  compact: { type: Boolean, default: false },
  initialPreset: { type: String, default: 'off' }
})

const activePreset = ref(props.initialPreset || 'off')
const levels = reactive(getPreset(activePreset.value))

function selectPreset(name) {
  activePreset.value = name
  const p = getPreset(name)
  Object.assign(levels, p)
  applySoundscape(levels)
}

watch(
  levels,
  () => {
    applySoundscape(levels)
  },
  { deep: true }
)

onUnmounted(() => {
  if (activePreset.value !== 'off') stopSoundscape()
})
</script>

<template>
  <div class="nada-box" :class="{ compact }">
    <div class="nada-head">
      <strong>Nada Ambient Soundscape</strong>
      <button type="button" class="bell-btn" @click="playTempleBell" title="Ring temple singing bowl">
        Bell
      </button>
    </div>
    <div class="preset-row">
      <button
        v-for="p in [
          { id: 'off', label: 'Silence' },
          { id: 'dawn', label: 'Dawn Calm' },
          { id: 'deep', label: 'Deep Code' },
          { id: 'dusk', label: 'Sandhya Dusk' },
          { id: 'om', label: 'Om Resonance' },
          { id: 'night', label: 'Night Rain' }
        ]"
        :key="p.id"
        type="button"
        class="preset-pill"
        :class="{ active: activePreset === p.id }"
        @click="selectPreset(p.id)"
      >
        {{ p.label }}
      </button>
    </div>
    <div class="slider-grid">
      <label>
        <span>Tanpura</span>
        <input v-model.number="levels.tanpura" type="range" min="0" max="1" step="0.05" @input="activePreset = 'custom'" />
      </label>
      <label>
        <span>Brown Noise</span>
        <input v-model.number="levels.brown" type="range" min="0" max="1" step="0.05" @input="activePreset = 'custom'" />
      </label>
      <label>
        <span>Monsoon Rain</span>
        <input v-model.number="levels.rain" type="range" min="0" max="1" step="0.05" @input="activePreset = 'custom'" />
      </label>
      <label>
        <span>Breath Pad</span>
        <input v-model.number="levels.pad" type="range" min="0" max="1" step="0.05" @input="activePreset = 'custom'" />
      </label>
    </div>
    <div class="bell-row">
      <span>Interval Bowl:</span>
      <button
        v-for="m in [0, 5, 10, 15]"
        :key="m"
        type="button"
        class="preset-pill"
        :class="{ active: Number(levels.bellMinutes) === m }"
        @click="levels.bellMinutes = m"
      >
        {{ m === 0 ? 'Off' : `${m}m` }}
      </button>
    </div>
  </div>
</template>

<style scoped>
.nada-box {
  padding: 14px;
  border-radius: 12px;
  background: var(--bg-surface-muted);
  border: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.nada-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 0.84rem;
  color: var(--text-primary);
}
.bell-btn {
  border: 1px solid color-mix(in srgb, var(--gold) 55%, var(--border));
  background: var(--bg-surface);
  color: var(--sindoor);
  border-radius: 99px;
  padding: 3px 10px;
  font-size: 0.74rem;
  font-weight: 700;
  cursor: pointer;
}
.preset-row {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.preset-pill {
  border: 1px solid var(--border);
  background: var(--bg-surface);
  color: var(--text-secondary);
  border-radius: 99px;
  padding: 4px 10px;
  font-size: 0.75rem;
  font-weight: 600;
  cursor: pointer;
}
.preset-pill.active {
  background: var(--peacock);
  border-color: var(--peacock);
  color: #fff;
}
.slider-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px 14px;
}
.compact .slider-grid {
  gap: 6px 10px;
}
.slider-grid label {
  display: flex;
  flex-direction: column;
  gap: 3px;
  font-size: 0.74rem;
  color: var(--text-secondary);
}
.slider-grid input[type='range'] {
  accent-color: var(--gold);
  width: 100%;
}
.bell-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  font-size: 0.74rem;
  color: var(--text-secondary);
}
</style>
