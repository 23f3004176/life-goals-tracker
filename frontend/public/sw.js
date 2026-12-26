const CACHE_NAME = 'sankalp-shell-v2'
const APP_SHELL = ['/', '/index.html', '/manifest.webmanifest', '/favicon.svg', '/icons/icon-192.png']

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(APP_SHELL)).catch(() => {})
  )
  self.skipWaiting()
})

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  )
  self.clients.claim()
})

// Notify open app windows to replay queued offline mutations with live JWT refresh support
self.addEventListener('sync', (event) => {
  if (event.tag === 'sankalp-offline-sync') {
    event.waitUntil(
      self.clients.matchAll({ type: 'window', includeUncontrolled: false }).then((clients) => {
        clients.forEach((client) => client.postMessage({ type: 'sankalp:flush-offline-queue' }))
      })
    )
  }
})

self.addEventListener('fetch', (event) => {
  const { request } = event
  if (request.method !== 'GET') return

  const url = new URL(request.url)
  // Always hit the network for API traffic (never serve stale authenticated responses)
  if (url.pathname.startsWith('/api/') || url.origin !== self.location.origin) return

  // Network-first for HTML navigations so deployments roll out immediately
  if (request.mode === 'navigate') {
    event.respondWith(
      fetch(request)
        .then((res) => {
          const clone = res.clone()
          caches.open(CACHE_NAME).then((cache) => cache.put('/index.html', clone)).catch(() => {})
          return res
        })
        .catch(() => caches.match('/index.html'))
    )
    return
  }

  // Cache-first for static assets & images
  event.respondWith(
    caches.match(request).then(
      (cached) =>
        cached ||
        fetch(request)
          .then((res) => {
            if (res.ok && res.type === 'basic') {
              const clone = res.clone()
              caches.open(CACHE_NAME).then((cache) => cache.put(request, clone)).catch(() => {})
            }
            return res
          })
          .catch(() => new Response('', { status: 504 }))
    )
  )
})
