const DB_NAME = 'sankalp-offline'
const STORE_NAME = 'mutations'
const MAX_QUEUE_SIZE = 50

// Strictly limit offline replay to safe progress/update endpoints (never auth, delete, or admin writes)
const SAFE_RULES = [
  { method: 'post', pattern: /^\/habits\/\d+\/toggle$/ },
  { method: 'patch', pattern: /^\/goals\/\d+\/milestones\/\d+$/ },
  { method: 'put', pattern: /^\/goals\/\d+$/ }
]

const memoryFallback = []

export function isQueueableMutation(method, url) {
  const m = (method || '').toLowerCase()
  const path = (url || '').split('?')[0]
  return SAFE_RULES.some((rule) => rule.method === m && rule.pattern.test(path))
}

function openDb() {
  return new Promise((resolve, reject) => {
    if (typeof indexedDB === 'undefined') {
      reject(new Error('IndexedDB unavailable'))
      return
    }
    const req = indexedDB.open(DB_NAME, 1)
    req.onupgradeneeded = () => {
      const db = req.result
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        db.createObjectStore(STORE_NAME, { keyPath: 'id', autoIncrement: true })
      }
    }
    req.onsuccess = () => resolve(req.result)
    req.onerror = () => reject(req.error)
  })
}

export async function enqueueMutation({ method, url, data }) {
  const entry = {
    method: (method || 'post').toLowerCase(),
    url,
    data: data ? JSON.parse(JSON.stringify(data)) : undefined,
    createdAt: Date.now()
  }
  try {
    const db = await openDb()
    await new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readwrite')
      const store = tx.objectStore(STORE_NAME)
      store.add(entry)
      tx.oncomplete = () => resolve()
      tx.onerror = () => reject(tx.error)
    })
    db.close()
    if (typeof navigator !== 'undefined' && 'serviceWorker' in navigator) {
      navigator.serviceWorker.ready
        .then((reg) => {
          if (reg.sync) return reg.sync.register('sankalp-offline-sync').catch(() => {})
        })
        .catch(() => {})
    }
  } catch {
    if (memoryFallback.length >= MAX_QUEUE_SIZE) memoryFallback.shift()
    memoryFallback.push({ ...entry, id: Date.now() + Math.random() })
  }
  return entry
}

export async function getQueuedMutations() {
  try {
    const db = await openDb()
    const items = await new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readonly')
      const req = tx.objectStore(STORE_NAME).getAll()
      req.onsuccess = () => resolve(req.result || [])
      req.onerror = () => reject(req.error)
    })
    db.close()
    return items
  } catch {
    return [...memoryFallback]
  }
}

export async function removeQueuedMutation(id) {
  try {
    const db = await openDb()
    await new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readwrite')
      tx.objectStore(STORE_NAME).delete(id)
      tx.oncomplete = () => resolve()
      tx.onerror = () => reject(tx.error)
    })
    db.close()
  } catch {
    const idx = memoryFallback.findIndex((item) => item.id === id)
    if (idx !== -1) memoryFallback.splice(idx, 1)
  }
}

export async function flushOfflineQueue(apiClient) {
  if (typeof navigator !== 'undefined' && navigator.onLine === false) {
    return { flushed: 0, remaining: (await getQueuedMutations()).length }
  }
  const items = await getQueuedMutations()
  let flushed = 0
  let failed = 0
  for (const item of items) {
    try {
      await apiClient.request({
        method: item.method,
        url: item.url,
        data: item.data,
        _skipOfflineQueue: true
      })
      await removeQueuedMutation(item.id)
      flushed += 1
    } catch (err) {
      // Drop permanent 4xx errors so bad payloads don't block the queue forever
      if (err?.response && err.response.status >= 400 && err.response.status < 500 && err.response.status !== 401) {
        await removeQueuedMutation(item.id)
      } else {
        failed += 1
      }
    }
  }
  return { flushed, remaining: failed }
}
