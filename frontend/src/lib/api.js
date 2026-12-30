import axios from 'axios'

const BASE = 'http://localhost:8000'

const api = axios.create({ baseURL: BASE })

// ── Bills ────────────────────────────────────────────────────
export const listBills = (skip = 0, limit = 50) =>
  api.get('/bills', { params: { skip, limit } }).then(r => r.data)

export const getBill = (id) =>
  api.get(`/bills/${id}`).then(r => r.data)

export const deleteBill = (id) =>
  api.delete(`/bills/${id}`).then(r => r.data)

export const patchBill = (id, data) =>
  api.patch(`/bills/${id}`, data).then(r => r.data)

export const previewUrl = (id) => `${BASE}/bills/${id}/preview`
export const downloadUrl = (id) => `${BASE}/bills/${id}/download`

// ── Upload ───────────────────────────────────────────────────
export const uploadBill = (file, onProgress) => {
  const form = new FormData()
  form.append('file', file)
  return api.post('/bills/upload', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: e => onProgress && onProgress(Math.round((e.loaded * 100) / e.total)),
  }).then(r => r.data)
}

// ── OCR ──────────────────────────────────────────────────────
export const runOCR = (id) =>
  api.post(`/bills/${id}/ocr`).then(r => r.data)

// ── Extraction ───────────────────────────────────────────────
export const runExtraction = (id) =>
  api.post(`/bills/${id}/extract`).then(r => r.data)

// ── Corrections ──────────────────────────────────────────────
export const saveCorrection = (billId, field_name, original_value, corrected_value) =>
  api.post(`/bills/${billId}/corrections`, { field_name, original_value, corrected_value }).then(r => r.data)

// ── Health ───────────────────────────────────────────────────
export const getHealth = () =>
  api.get('/health').then(r => r.data)
