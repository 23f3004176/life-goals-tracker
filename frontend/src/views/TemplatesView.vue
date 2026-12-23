<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAppStore, PILLARS } from '@/stores/app'
import { useGoalsStore } from '@/stores/goals'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'

const router = useRouter()
const app = useAppStore()
const goalsStore = useGoalsStore()

const pillarFilter = ref('')
const adoptingId = ref(null)

const filtered = computed(() =>
  pillarFilter.value
    ? app.templates.filter((t) => t.pillar === pillarFilter.value)
    : app.templates
)

async function adopt(tpl) {
  adoptingId.value = tpl.id
  try {
    await goalsStore.adoptTemplate(tpl.id)
    app.toast(`Adopted "${tpl.title}" into your Sankalp Patra!`, 'success')
    router.push('/app/goals')
  } catch {
    app.toast('Could not adopt blueprint.', 'error')
  } finally {
    adoptingId.value = null
  }
}

onMounted(() => app.fetchTemplates())
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <h1>Sankalp Blueprints</h1>
        <p>Adopt timeless, pre-structured roadmaps with milestones in a single click.</p>
      </div>
      <div class="tabs-bar">
        <button class="tab-btn" :class="{ active: pillarFilter === '' }" @click="pillarFilter = ''">All</button>
        <button
          v-for="p in PILLARS"
          :key="p.key"
          class="tab-btn"
          :class="{ active: pillarFilter === p.key }"
          @click="pillarFilter = p.key"
        >
          {{ p.label }}
        </button>
      </div>
    </div>

    <div class="tpl-grid">
      <article v-for="t in filtered" :key="t.id" class="surface-card interactive tpl-card">
        <div class="tpl-head">
          <span class="badge" :class="`badge-${t.pillar}`">{{ t.pillar }}</span>
          <span class="badge badge-neutral">{{ t.durationDays }} days</span>
        </div>
        <h3>{{ t.title }}</h3>
        <p class="tpl-sub">{{ t.subtitle }}</p>
        <p v-if="t.intention" class="tpl-why editorial-serif">“{{ t.intention }}”</p>
        <ul class="tpl-ms">
          <li v-for="(m, idx) in t.milestones.slice(0, 4)" :key="idx">
            <HeritageIcon name="check" :size="13" /> {{ m }}
          </li>
          <li v-if="t.milestones.length > 4" style="color: var(--text-muted); font-style: italic">
            +{{ t.milestones.length - 4 }} more milestones
          </li>
        </ul>
        <button
          class="btn btn-primary"
          :disabled="adoptingId === t.id"
          @click="adopt(t)"
          style="margin-top: auto; width: 100%"
        >
          <HeritageIcon name="plus" :size="15" />
          {{ adoptingId === t.id ? 'Adopting...' : 'Adopt This Sankalp' }}
        </button>
      </article>
    </div>
  </div>
</template>

<style scoped>
.tpl-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px;
}
.tpl-card {
  padding: 22px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.tpl-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.tpl-card h3 {
  font-size: 1.08rem;
}
.tpl-sub {
  font-size: 0.88rem;
  color: var(--text-secondary);
}
.tpl-why {
  font-style: italic;
  font-size: 0.96rem;
  color: var(--sindoor);
}
.tpl-ms {
  list-style: none;
  margin: 4px 0 12px;
  padding: 12px;
  border-radius: 10px;
  background: var(--bg-inset);
  border: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 0.82rem;
  color: var(--text-secondary);
}
.tpl-ms li {
  display: flex;
  align-items: flex-start;
  gap: 7px;
}
@media (max-width: 1120px) {
  .tpl-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
@media (max-width: 680px) {
  .tpl-grid {
    grid-template-columns: 1fr;
  }
}
</style>
