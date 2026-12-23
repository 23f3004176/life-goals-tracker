<script setup>
defineProps({
  label: { type: String, default: '' },
  compact: { type: Boolean, default: false }
})
</script>

<template>
  <div class="lotus-divider" :class="{ compact }">
    <span class="div-line"></span>
    <span class="div-motif" aria-hidden="true">
      <svg width="26" height="16" viewBox="0 0 26 16" fill="none">
        <path d="M13 1C15 5 15 9 13 13C11 9 11 5 13 1Z" fill="currentColor" opacity="0.9" />
        <path d="M13 13C8 11.5 5 8.5 3.5 5C7 5.5 10.5 8 13 13Z" fill="currentColor" opacity="0.65" />
        <path d="M13 13C18 11.5 21 8.5 22.5 5C19 5.5 15.5 8 13 13Z" fill="currentColor" opacity="0.65" />
        <circle cx="13" cy="14.5" r="1.2" fill="currentColor" />
      </svg>
    </span>
    <span v-if="label" class="div-label">{{ label }}</span>
    <span class="div-line"></span>
  </div>
</template>

<style scoped>
.lotus-divider {
  display: flex;
  align-items: center;
  gap: 12px;
  color: var(--gold);
  margin: 18px 0;
}
.lotus-divider.compact {
  margin: 10px 0;
}
.div-line {
  flex: 1;
  height: 1px;
  background: linear-gradient(90deg, transparent, var(--border-strong), transparent);
}
.div-motif {
  display: inline-flex;
  align-items: center;
}
.div-label {
  font-family: var(--font-display);
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  color: var(--text-muted);
}
</style>
