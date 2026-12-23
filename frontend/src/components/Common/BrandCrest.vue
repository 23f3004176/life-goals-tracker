<script setup>
defineProps({
  size: { type: Number, default: 36 },
  showSub: { type: Boolean, default: true },
  light: { type: Boolean, default: false }
})
</script>

<template>
  <div class="brand-crest" :class="{ 'brand-light': light }">
    <img src="/logo.svg" alt="Sankalp Crest" :width="size" :height="size" class="crest-img" />
    <div class="crest-text">
      <div class="crest-title-row">
        <span class="crest-name">Sankalp</span>
        <span class="crest-dev sanskrit">संकल्प</span>
      </div>
      <span v-if="showSub" class="crest-sub">Life Goals Tracker</span>
    </div>
  </div>
</template>

<style scoped>
.brand-crest {
  display: inline-flex;
  align-items: center;
  gap: 11px;
  text-decoration: none;
}
.crest-img {
  border-radius: 50%;
  box-shadow: 0 2px 10px rgba(182, 138, 45, 0.25);
  flex-shrink: 0;
}
.crest-text {
  display: flex;
  flex-direction: column;
  line-height: 1.1;
}
.crest-title-row {
  display: flex;
  align-items: baseline;
  gap: 7px;
}
.crest-name {
  font-family: var(--font-display);
  font-size: 1.16rem;
  font-weight: 700;
  letter-spacing: 0.05em;
  color: var(--text-primary);
}
.crest-dev {
  font-size: 0.92rem;
  font-weight: 600;
  color: var(--sindoor);
}
.crest-sub {
  font-size: 0.68rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.14em;
  color: var(--text-muted);
  margin-top: 2px;
}
.brand-light .crest-name {
  color: #f7f0e2;
}
.brand-light .crest-dev {
  color: #e6bd68;
}
.brand-light .crest-sub {
  color: #c9bfa9;
}
</style>
