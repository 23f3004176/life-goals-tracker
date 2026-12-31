/**
 * Client-side AES-256-GCM + PBKDF2 zero-knowledge encryption for Swadhyaya journals.
 * Uses only the standard browser Web Crypto API (crypto.subtle) — zero dependencies.
 */

const PREFIX = 'ENCv1:'
const ITERATIONS = 100000

function toBase64(bytes) {
  let binary = ''
  const view = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes)
  for (let i = 0; i < view.byteLength; i += 1) {
    binary += String.fromCharCode(view[i])
  }
  return btoa(binary)
}

function fromBase64(b64) {
  const binary = atob(b64)
  const out = new Uint8Array(binary.length)
  for (let i = 0; i < binary.length; i += 1) {
    out[i] = binary.charCodeAt(i)
  }
  return out
}

export function isCryptoSupported() {
  return Boolean(globalThis?.crypto?.subtle && globalThis?.crypto?.getRandomValues)
}

export function isEncryptedPayload(text) {
  return typeof text === 'string' && text.startsWith(PREFIX)
}

async function deriveKey(passphrase, saltBytes) {
  const enc = new TextEncoder()
  const baseKey = await globalThis.crypto.subtle.importKey(
    'raw',
    enc.encode(passphrase),
    'PBKDF2',
    false,
    ['deriveKey']
  )
  return globalThis.crypto.subtle.deriveKey(
    { name: 'PBKDF2', salt: saltBytes, iterations: ITERATIONS, hash: 'SHA-256' },
    baseKey,
    { name: 'AES-GCM', length: 256 },
    false,
    ['encrypt', 'decrypt']
  )
}

export async function encryptText(plainText, passphrase) {
  if (!plainText) return ''
  if (!passphrase) throw new Error('Passphrase is required to encrypt.')
  if (!isCryptoSupported()) throw new Error('Browser Web Crypto API is unavailable.')
  const salt = globalThis.crypto.getRandomValues(new Uint8Array(16))
  const iv = globalThis.crypto.getRandomValues(new Uint8Array(12))
  const key = await deriveKey(passphrase, salt)
  const encoded = new TextEncoder().encode(plainText)
  const cipher = await globalThis.crypto.subtle.encrypt({ name: 'AES-GCM', iv }, key, encoded)
  return `${PREFIX}${toBase64(salt)}:${toBase64(iv)}:${toBase64(cipher)}`
}

export async function decryptText(payload, passphrase) {
  if (!payload || !isEncryptedPayload(payload)) return payload || ''
  if (!passphrase) throw new Error('Passphrase is required to decrypt.')
  if (!isCryptoSupported()) throw new Error('Browser Web Crypto API is unavailable.')
  const parts = payload.slice(PREFIX.length).split(':')
  if (parts.length !== 3) throw new Error('Malformed encrypted payload.')
  const [saltB64, ivB64, cipherB64] = parts
  const key = await deriveKey(passphrase, fromBase64(saltB64))
  const plainBuf = await globalThis.crypto.subtle.decrypt(
    { name: 'AES-GCM', iv: fromBase64(ivB64) },
    key,
    fromBase64(cipherB64)
  )
  return new TextDecoder().decode(plainBuf)
}
