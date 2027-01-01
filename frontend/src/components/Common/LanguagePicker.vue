<script setup>
import { locale, LOCALE_OPTIONS, setLocale } from '@/utils/i18n'

defineProps({
  dark: { type: Boolean, default: false },
  compact: { type: Boolean, default: false }
})
</script>

<template>
  <label class="lang-picker" :class="{ dark, compact }" title="Choose language / भाषा चुनें">
    <span class="lang-glyph" aria-hidden="true">अ</span>
    <select
      :value="locale"
      aria-label="Select app language"
      @change="setLocale($event.target.value)"
    >
      <option v-for="opt in LOCALE_OPTIONS" :key="opt.code" :value="opt.code">
        {{ opt.native }}
      </option>
    </select>
  </label>
</template>

<style scoped>
.lang-picker {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 5px 9px;
  border-radius: 999px;
  border: 1px solid var(--border-strong);
  background: var(--bg-surface);
  color: var(--text-primary);
  cursor: pointer;
  min-height: 34px;
}
.lang-picker.dark {
  background: rgba(255, 246, 229, 0.1);
  border-color: rgba(230, 189, 104, 0.38);
  color: #fff6e5;
}
.lang-picker.compact {
  min-height: 36px;
  height: 36px;
  padding: 0 10px;
  border-radius: 10px;
  border-color: var(--border);
  background: var(--bg-inset);
}
.lang-picker.compact:hover {
  border-color: var(--gold);
}
.lang-glyph {
  font-family: var(--font-sanskrit);
  font-weight: 700;
  color: var(--sindoor);
  font-size: 0.92rem;
  line-height: 1;
}
.lang-picker.dark .lang-glyph {
  color: #f0ca72;
}
.lang-picker select {
  border: 0;
  background: transparent;
  color: inherit;
  font-family: var(--font-body);
  font-size: 0.82rem;
  font-weight: 600;
  outline: none;
  cursor: pointer;
  max-width: 118px;
}
.lang-picker.compact select {
  max-width: 78px;
  font-size: 0.78rem;
}
.lang-picker select option {
  color: #241a14;
  background: #fffdf8;
}
</style>
