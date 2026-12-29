<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import api, { extractError } from '@/services/api'
import BrandCrest from '@/components/Common/BrandCrest.vue'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'
import LotusDivider from '@/components/Common/LotusDivider.vue'

const route = useRoute()
const goal = ref(null)
const loading = ref(true)
const error = ref('')

onMounted(async () => {
  try {
    const res = await api.get(`/public/goals/${route.params.token}`)
    goal.value = res.data.goal
  } catch (err) {
    error.value = extractError(err, 'Shared Sankalp not found or link was revoked.')
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="sh-page">
    <div class="sh-card surface-card">
      <div class="sh-head">
        <router-link to="/"><BrandCrest :size="40" /></router-link>
        <span class="badge badge-gold">Sangha Shared View</span>
      </div>

      <div v-if="loading" role="status" aria-label="Loading shared goal" style="display: flex; flex-direction: column; gap: 12px; margin-top: 14px">
        <div class="skeleton" style="height: 28px; width: 65%"></div>
        <div class="skeleton" style="height: 18px; width: 45%"></div>
        <div class="skeleton" style="height: 120px"></div>
      </div>

      <div v-else-if="error" class="sh-empty">
        <h2>Link Unavailable</h2>
        <p>{{ error }}</p>
        <router-link to="/" class="btn btn-primary" style="margin-top: 12px">Explore Sankalp</router-link>
      </div>

      <template v-else-if="goal">
        <div style="display: flex; gap: 7px; flex-wrap: wrap; margin: 12px 0 8px">
          <span class="badge" :class="`badge-${goal.pillar}`">{{ goal.pillar }}</span>
          <span class="badge" :class="`badge-${goal.priority}`">{{ goal.priority }}</span>
          <span class="badge badge-neutral" style="text-transform: capitalize">{{ goal.status.replace('_', ' ') }}</span>
        </div>

        <h1>{{ goal.title }}</h1>
        <p class="sh-owner">Shared by <strong>{{ goal.ownerName }}</strong><span v-if="goal.targetDate"> · Target {{ goal.targetDate }}</span></p>
        <p v-if="goal.intention" class="sh-quote editorial-serif">“{{ goal.intention }}”</p>
        <p v-if="goal.description" class="sh-desc">{{ goal.description }}</p>

        <div class="sh-prog">
          <div style="display: flex; justify-content: space-between; font-size: 0.86rem; margin-bottom: 6px">
            <strong>Progress</strong>
            <strong>{{ goal.progress }}%</strong>
          </div>
          <div class="progress-track" style="height: 10px">
            <div class="progress-fill" :class="{ done: goal.status === 'completed' }" :style="{ width: goal.progress + '%' }"></div>
          </div>
        </div>

        <template v-if="goal.milestones?.length">
          <LotusDivider label="Milestones" compact />
          <ul class="sh-ms">
            <li v-for="(m, idx) in goal.milestones" :key="idx" :class="{ done: m.completed }">
              <HeritageIcon :name="m.completed ? 'check' : 'target'" :size="15" />
              <span>{{ m.title }}</span>
            </li>
          </ul>
        </template>

        <LotusDivider compact />
        <div class="sh-cta">
          <span>Inspired by this pledge?</span>
          <router-link to="/register" class="btn btn-primary btn-sm">Start Your Own Sankalp</router-link>
        </div>
      </template>
    </div>
  </div>
</template>

<style scoped>
.sh-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 28px 16px;
  background: var(--bg-page);
}
.sh-card {
  width: 100%;
  max-width: 620px;
  padding: 32px;
}
.sh-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}
.sh-owner {
  color: var(--text-muted);
  font-size: 0.86rem;
  margin-top: 4px;
}
.sh-quote {
  margin: 14px 0;
  padding: 12px 16px;
  border-radius: 10px;
  background: var(--sindoor-soft);
  border-left: 3px solid var(--gold);
  color: var(--sindoor);
  font-style: italic;
  font-size: 1.08rem;
}
.sh-desc {
  color: var(--text-secondary);
  margin-bottom: 16px;
}
.sh-prog {
  margin: 16px 0;
}
.sh-ms {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.sh-ms li {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 12px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: var(--bg-inset);
  font-size: 0.9rem;
}
.sh-ms li.done {
  color: var(--tulsi);
  opacity: 0.85;
}
.sh-ms li.done span {
  text-decoration: line-through;
}
.sh-empty {
  text-align: center;
  padding: 32px 12px;
  color: var(--text-secondary);
}
.sh-cta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  font-size: 0.9rem;
  color: var(--text-secondary);
}
</style>
