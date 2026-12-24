import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import './styles/theme.css'
import './styles/app.css'

const app = createApp(App)

app.config.errorHandler = (err, _instance, info) => {
  console.error('[Sankalp UI Error]', info, err)
  const reportUrl = import.meta.env.VITE_ERROR_REPORT_URL
  if (reportUrl && typeof navigator?.sendBeacon === 'function') {
    try {
      navigator.sendBeacon(
        reportUrl,
        JSON.stringify({ message: err?.message || String(err), info, path: window.location.pathname })
      )
    } catch {
      // ignore reporting failures
    }
  }
}

app.use(createPinia())
app.use(router)
app.mount('#app')

if ('serviceWorker' in navigator && import.meta.env.PROD) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/sw.js').catch(() => {})
  })
}
