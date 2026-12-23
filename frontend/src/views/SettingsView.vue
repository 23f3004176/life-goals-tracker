<script setup>
import { ref, onMounted } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { useAppStore } from '@/stores/app'
import { useGoalsStore } from '@/stores/goals'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'

const auth = useAuthStore()
const app = useAppStore()
const goalsStore = useGoalsStore()

const profile = ref({
  name: '',
  title: '',
  motto: '',
  dailyFocusTime: ''
})

const pwForm = ref({ currentPassword: '', newPassword: '' })
const saving = ref(false)

async function saveProfile() {
  saving.value = true
  try {
    await auth.updateProfile({ ...profile.value, preferredTheme: app.theme })
    app.toast('Profile preferences saved.', 'success')
  } catch (err) {
    app.toast(err.response?.data?.error || 'Could not update profile.', 'error')
  } finally {
    saving.value = false
  }
}

async function updatePassword() {
  try {
    await auth.changePassword(pwForm.value.currentPassword, pwForm.value.newPassword)
    pwForm.value = { currentPassword: '', newPassword: '' }
    app.toast('Password updated securely.', 'success')
  } catch (err) {
    app.toast(err.response?.data?.error || 'Could not change password.', 'error')
  }
}

onMounted(async () => {
  const u = await auth.refreshMe()
  profile.value = {
    name: u.name || '',
    title: u.title || '',
    motto: u.motto || '',
    dailyFocusTime: u.dailyFocusTime || '05:30 AM (Brahma Muhurta)'
  }
  await app.fetchHealth()
})
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <h1>Profile &amp; Settings</h1>
        <p>Personalize your Sankalp experience, appearance, security, and data portability.</p>
      </div>
    </div>

    <div class="set-grid">
      <form @submit.prevent="saveProfile" class="surface-card card-pad set-card">
        <h3>Personal Identity</h3>
        <div class="field">
          <label>Full Name</label>
          <input v-model="profile.name" class="input" required />
        </div>
        <div class="field">
          <label>Calling / Title</label>
          <input v-model="profile.title" class="input" placeholder="e.g., Engineer & Learner" />
        </div>
        <div class="field">
          <label>Guiding Motto</label>
          <textarea v-model="profile.motto" class="textarea" rows="2"></textarea>
        </div>
        <div class="field">
          <label>Preferred Daily Focus Hour</label>
          <select v-model="profile.dailyFocusTime" class="select">
            <option>04:30 AM (Early Brahma Muhurta)</option>
            <option>05:30 AM (Brahma Muhurta)</option>
            <option>06:30 AM (Sunrise)</option>
            <option>09:00 AM (Morning Focus)</option>
            <option>07:00 PM (Evening Quiet)</option>
          </select>
        </div>
        <button type="submit" class="btn btn-primary" :disabled="saving">Save Profile</button>
      </form>

      <div class="set-col">
        <div class="surface-card card-pad set-card">
          <h3>Appearance Theme</h3>
          <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px">
            <button
              class="btn"
              :class="app.theme === 'light' ? 'btn-primary' : 'btn-outline'"
              @click="app.applyTheme('light')"
            >
              <HeritageIcon name="sun" :size="16" /> Royal Parchment
            </button>
            <button
              class="btn"
              :class="app.theme === 'dark' ? 'btn-primary' : 'btn-outline'"
              @click="app.applyTheme('dark')"
            >
              <HeritageIcon name="moon" :size="16" /> Night Darbar
            </button>
          </div>
        </div>

        <form @submit.prevent="updatePassword" class="surface-card card-pad set-card">
          <h3>Security &amp; Password</h3>
          <div class="field">
            <label>Current Password</label>
            <input v-model="pwForm.currentPassword" type="password" class="input" required />
          </div>
          <div class="field">
            <label>New Password</label>
            <input v-model="pwForm.newPassword" type="password" class="input" minlength="6" required />
          </div>
          <button type="submit" class="btn btn-outline">Update Password</button>
        </form>

        <div class="surface-card card-pad set-card">
          <h3>Data Portability &amp; Stack Health</h3>
          <div style="display: flex; gap: 8px; flex-wrap: wrap">
            <button class="btn btn-outline btn-sm" @click="goalsStore.downloadBlob('/goals/export/csv', 'sankalp_goals.csv')">
              <HeritageIcon name="download" :size="14" /> Export CSV
            </button>
            <button class="btn btn-outline btn-sm" @click="goalsStore.downloadBlob('/goals/export/json', 'sankalp_goals.json')">
              <HeritageIcon name="download" :size="14" /> Export JSON
            </button>
          </div>
          <div v-if="app.health" class="health-grid">
            <div><span>Backend</span><strong>{{ app.health.stack?.backend }}</strong></div>
            <div><span>Database</span><strong>{{ app.health.services?.database }}</strong></div>
            <div><span>Redis</span><strong>{{ app.health.services?.redis }}</strong></div>
            <div><span>Celery</span><strong>{{ app.health.services?.celery }}</strong></div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.set-grid {
  display: grid;
  grid-template-columns: 1.05fr 0.95fr;
  gap: 18px;
  align-items: start;
}
.set-col {
  display: flex;
  flex-direction: column;
  gap: 18px;
}
.set-card {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.health-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 10px;
  margin-top: 6px;
}
.health-grid > div {
  background: var(--bg-inset);
  border: 1px solid var(--border);
  border-radius: 9px;
  padding: 9px 12px;
  font-size: 0.8rem;
}
.health-grid span {
  display: block;
  color: var(--text-muted);
  font-size: 0.72rem;
  text-transform: uppercase;
}
@media (max-width: 900px) {
  .set-grid {
    grid-template-columns: 1fr;
  }
}
</style>
