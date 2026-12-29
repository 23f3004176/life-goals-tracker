/**
 * Native Web Share API Level 2 (with PNG file share on mobile), WhatsApp deep links & clipboard fallback.
 */
export function buildWhatsAppUrl(text) {
  return `https://wa.me/?text=${encodeURIComponent(text || '')}`
}

export function openWhatsAppShare(text) {
  if (typeof window === 'undefined') return
  window.open(buildWhatsAppUrl(text), '_blank', 'noopener,noreferrer')
}

export async function shareOrDownloadCanvas(canvas, filename, title = 'Sankalp', text = '') {
  if (!canvas) return 'failed'
  const blob = await new Promise((resolve) => canvas.toBlob(resolve, 'image/png'))
  if (blob && typeof navigator !== 'undefined' && typeof navigator.share === 'function' && typeof File !== 'undefined') {
    const file = new File([blob], filename, { type: 'image/png' })
    try {
      if (!navigator.canShare || navigator.canShare({ files: [file] })) {
        await navigator.share({ title, text, files: [file] })
        return 'shared'
      }
    } catch (err) {
      if (err?.name === 'AbortError') return 'cancelled'
      // fall through to direct PNG download
    }
  }
  const link = document.createElement('a')
  link.download = filename
  link.href = canvas.toDataURL('image/png')
  link.click()
  return 'downloaded'
}

export async function copyShareText(text) {
  try {
    await navigator.clipboard.writeText(text)
    return true
  } catch {
    return false
  }
}
