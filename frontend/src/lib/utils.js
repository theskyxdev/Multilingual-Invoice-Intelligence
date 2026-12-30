/** Format integer paise as ₹X,XXX.XX */
export function formatPaise(paise) {
  if (paise == null) return '—'
  const rupees = paise / 100
  return new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' }).format(rupees)
}

/** Format paise as plain number string for inputs */
export function paiseToRupees(paise) {
  if (paise == null) return ''
  return (paise / 100).toFixed(2)
}

/** Parse rupee string back to integer paise */
export function rupeesToPaise(str) {
  const n = parseFloat(str)
  if (isNaN(n)) return null
  return Math.round(n * 100)
}

/** Status → badge class */
export function statusBadge(status) {
  const map = {
    pending:        'badge-gray',
    ocr_processing: 'badge-blue',
    processed:      'badge-yellow',
    extracted:      'badge-blue',
    reviewed:       'badge-green',
  }
  return map[status] ?? 'badge-gray'
}

/** Language code → readable label */
export function langLabel(code) {
  return { en: 'English', hi: 'Hindi', mr: 'Marathi' }[code] ?? code ?? '—'
}

/** Format ISO date string to DD/MM/YYYY */
export function fmtDate(iso) {
  if (!iso) return '—'
  try {
    return new Date(iso).toLocaleDateString('en-IN')
  } catch {
    return iso
  }
}

/** Truncate filename for display */
export function truncate(str, n = 28) {
  if (!str) return ''
  return str.length > n ? str.slice(0, n) + '…' : str
}

/** Confidence → colour class */
export function confColor(score) {
  if (score == null) return 'text-gray-400'
  if (score >= 0.85) return 'text-green-600'
  if (score >= 0.65) return 'text-yellow-600'
  return 'text-red-500'
}
