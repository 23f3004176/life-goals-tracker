<script setup>
import { ref, computed, onMounted } from 'vue'
import { extractError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useAppStore } from '@/stores/app'
import { useGoalsStore } from '@/stores/goals'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'

const auth = useAuthStore()
const app = useAppStore()
const goalsStore = useGoalsStore()

const defaultFocusOptions = [
  '04:30 AM (Early Brahma Muhurta)',
  '05:00 AM (Brahma Muhurta)',
  '05:30 AM (Brahma Muhurta)',
  '05:45 AM (Sunrise)',
  '06:30 AM (Sunrise)',
  '09:00 AM (Morning Focus)',
  '07:00 PM (Evening Quiet)'
]

const focusOptions = computed(() => {
  const curr = profile.value.dailyFocusTime
  if (curr && !defaultFocusOptions.includes(curr)) {
    return [curr, ...defaultFocusOptions]
  }
  return defaultFocusOptions
})

const profile = ref({
  name: '',
  title: '',
  motto: '',
  dailyFocusTime: '05:30 AM (Brahma Muhurta)'
})

const pwForm = ref({ currentPassword: '', newPassword: '' })
const saving = ref(false)
const savingPw = ref(false)

async function saveProfile() {
  saving.value = true
  try {
    await auth.updateProfile({ ...profile.value, preferredTheme: app.theme })
    app.toast('Profile preferences saved.', 'success')
  } catch (err) {
    app.toast(extractError(err, 'Could not update profile.'), 'error')
  } finally {
    saving.value = false
  }
}

async function selectTheme(mode) {
  app.applyTheme(mode)
  try {
    await auth.updateProfile({ preferredTheme: app.theme })
  } catch {
    // local preference already applied
  }
}

async function updatePassword() {
  savingPw.value = true
  try {
    await auth.changePassword(pwForm.value.currentPassword, pwForm.value.newPassword)
    pwForm.value = { currentPassword: '', newPassword: '' }
    app.toast('Password updated securely.', 'success')
  } catch (err) {
    app.toast(extractError(err, 'Could not change password.'), 'error')
  } finally {
    savingPw.value = false
  }
}

async function exportFile(fmt) {
  try {
    await goalsStore.downloadBlob(`/goals/export/${fmt}`, `sankalp_goals.${fmt}`)
    app.toast(`Downloaded sankalp_goals.${fmt}`, 'success')
  } catch (err) {
    app.toast(extractError(err, 'Export failed.'), 'error')
  }
}

onMounted(async () => {
  try {
    const u = await auth.refreshMe()
    profile.value = {
      name: u.name || '',
      title: u.title || '',
      motto: u.motto || '',
      dailyFocusTime: u.dailyFocusTime || '05:30 AM (Brahma Muhurta)'
    }
  } catch (err) {
    app.toast(extractError(err, 'Could not load profile details.'), 'error')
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
          <label for="set-name">Full Name</label>
          <input id="set-name" v-model="profile.name" class="input" required minlength="2" />
        </div>
        <div class="field">
          <label for="set-title">Calling / Title</label>
          <input id="set-title" v-model="profile.title" class="input" placeholder="e.g., Engineer & Learner" />
        </div>
        <div class="field">
          <label for="set-motto">Guiding Motto</label>
          <textarea id="set-motto" v-model="profile.motto" class="textarea" rows="2"></textarea>
        </div>
        <div class="field">
          <label for="set-focus">Preferred Daily Focus Hour</label>
          <select id="set-focus" v-model="profile.dailyFocusTime" class="select">
            <option v-for="opt in focusOptions" :key="opt" :value="opt">{{ opt }}</option>
          </select>
        </div>
        <button type="submit" class="btn btn-primary" :disabled="saving">
          {{ saving ? 'Saving...' : 'Save Profile' }}
        </button>
      </form>

      <div class="set-col">
        <div class="surface-card card-pad set-card">
          <h3>Appearance Theme</h3>
          <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px">
            <button
              type="button"
              class="btn"
              :class="app.theme === 'light' ? 'btn-primary' : 'btn-outline'"
              @click="selectTheme('light')"
            >
              <HeritageIcon name="sun" :size="16" /> Royal Parchment
            </button>
            <button
              type="button"
              class="btn"
              :class="app.theme === 'dark' ? 'btn-primary' : 'btn-outline'"
              @click="selectTheme('dark')"
            >
              <HeritageIcon name="moon" :size="16" /> Night Darbar
            </button>
          </div>
        </div>

        <form @submit.prevent="updatePassword" class="surface-card card-pad set-card">
          <h3>Security &amp; Password</h3>
          <div class="field">
            <label for="set-curpw">Current Password</label>
            <input id="set-curpw" v-model="pwForm.currentPassword" type="password" class="input" required autocomplete="current-password" />
          </div>
          <div class="field">
            <label for="set-newpw">New Password</label>
            <input id="set-newpw" v-model="pwForm.newPassword" type="password" class="input" minlength="6" required autocomplete="new-password" />
          </div>
          <button type="submit" class="btn btn-outline" :disabled="savingPw">
            {{ savingPw ? 'Updating...' : 'Update Password' }}
          </button>
        </form>

        <div class="surface-card card-pad set-card">
          <h3>Data Portability &amp; Stack Health</h3>
          <div style="display: flex; gap: 8px; flex-wrap: wrap">
            <button type="button" class="btn btn-outline btn-sm" @click="exportFile('csv')">
              <HeritageIcon name="download" :size="14" /> Export CSV
            </button>
            <button type="button" class="btn btn-outline btn-sm" @click="exportFile('json')">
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
