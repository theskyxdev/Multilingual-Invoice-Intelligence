import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft, Download, Scan, Cpu, AlertCircle, CheckCircle } from 'lucide-react'
import { getBill, runOCR, runExtraction, saveCorrection, downloadUrl, previewUrl } from '../lib/api'
import { formatPaise, paiseToRupees, rupeesToPaise, confColor, fmtDate } from '../lib/utils'
import { useLang } from '../context/LangContext'
import StatusBadge from '../components/StatusBadge'
import Spinner from '../components/Spinner'
import PageHeader from '../components/PageHeader'

/* Editable field row */
function FieldRow({ label, value, original, confidence, onSave, type = 'text' }) {
  const [editing, setEditing] = useState(false)
  const [draft, setDraft]     = useState(value ?? '')
  const [saving, setSaving]   = useState(false)
  const [saved, setSaved]     = useState(false)

  async function commit() {
    if (draft === (value ?? '')) { setEditing(false); return }
    setSaving(true)
    await onSave(draft)
    setSaving(false); setSaved(true); setEditing(false)
    setTimeout(() => setSaved(false), 2000)
  }

  const isLow = confidence != null && confidence < 0.75

  return (
    <div className={`py-3 border-b border-border last:border-0 ${isLow ? 'bg-yellow-50 -mx-5 px-5' : ''}`}>
      <div className="flex items-start justify-between gap-3">
        <div className="flex-1 min-w-0">
          <p className="label">{label}</p>
          {editing ? (
            <div className="flex gap-2 mt-1">
              <input
                className="input flex-1"
                value={draft}
                onChange={e => setDraft(e.target.value)}
                onKeyDown={e => e.key === 'Enter' && commit()}
                autoFocus
              />
              <button onClick={commit} disabled={saving} className="btn-primary py-1 px-3 text-xs">
                {saving ? <Spinner size={12} /> : 'Save'}
              </button>
              <button onClick={() => { setDraft(value ?? ''); setEditing(false) }} className="btn-secondary py-1 px-3 text-xs">
                Cancel
              </button>
            </div>
          ) : (
            <p
              className="text-sm text-gray-800 cursor-pointer hover:text-accent-600 mt-0.5"
              onClick={() => setEditing(true)}
              title="Click to edit"
            >
              {value || <span className="text-gray-400 italic">—</span>}
            </p>
          )}
          {original && original !== value && (
            <p className="text-xs text-gray-400 mt-0.5">OCR: {original}</p>
          )}
        </div>
        <div className="flex items-center gap-1.5 shrink-0 mt-5">
          {saved && <CheckCircle size={14} className="text-green-500" />}
          {isLow && <AlertCircle size={14} className="text-yellow-500" title="Low confidence" />}
          {confidence != null && (
            <span className={`text-xs font-mono ${confColor(confidence)}`}>
              {(confidence * 100).toFixed(0)}%
            </span>
          )}
        </div>
      </div>
    </div>
  )
}

/* Amount row — displays in ₹, saves as paise */
function AmountRow({ label, paise, onSave }) {
  const [editing, setEditing] = useState(false)
  const [draft, setDraft]     = useState(paiseToRupees(paise))
  const [saving, setSaving]   = useState(false)

  async function commit() {
    const p = rupeesToPaise(draft)
    if (p === paise) { setEditing(false); return }
    setSaving(true)
    await onSave(p)
    setSaving(false); setEditing(false)
  }

  return (
    <div className="flex items-center justify-between py-2.5 border-b border-border last:border-0">
      <span className="text-sm text-gray-600">{label}</span>
      {editing ? (
        <div className="flex items-center gap-2">
          <span className="text-gray-400 text-sm">₹</span>
          <input
            className="input w-28 text-right"
            value={draft}
            onChange={e => setDraft(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && commit()}
            autoFocus
          />
          <button onClick={commit} disabled={saving} className="btn-primary py-1 px-2 text-xs">
            {saving ? <Spinner size={12} /> : 'OK'}
          </button>
        </div>
      ) : (
        <span
          className="text-sm font-medium text-gray-800 cursor-pointer hover:text-accent-600"
          onClick={() => setEditing(true)}
        >
          {formatPaise(paise)}
        </span>
      )}
    </div>
  )
}

export default function BillDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { t }   = useLang()

  const [bill, setBill]     = useState(null)
  const [loading, setLoading] = useState(true)
  const [ocrBusy, setOcrBusy] = useState(false)
  const [extBusy, setExtBusy] = useState(false)
  const [error, setError]   = useState(null)
  const [imgError, setImgError] = useState(false)

  async function reload() {
    const b = await getBill(id)
    setBill(b)
  }

  useEffect(() => {
    setLoading(true)
    getBill(id)
      .then(setBill)
      .catch(() => setError('Bill not found.'))
      .finally(() => setLoading(false))
  }, [id])

  async function handleOCR() {
    setOcrBusy(true); setError(null)
    try { await runOCR(id); await reload() }
    catch (e) { setError(e.response?.data?.detail ?? 'OCR failed') }
    finally { setOcrBusy(false) }
  }

  async function handleExtract() {
    setExtBusy(true); setError(null)
    try { await runExtraction(id); await reload() }
    catch (e) { setError(e.response?.data?.detail ?? 'Extraction failed') }
    finally { setExtBusy(false) }
  }

  async function handleCorrection(fieldName, originalValue, correctedValue) {
    await saveCorrection(id, fieldName, String(originalValue ?? ''), String(correctedValue ?? ''))
    await reload()
  }

  if (loading) return <div className="flex justify-center py-24"><Spinner /></div>
  if (error && !bill) return (
    <div className="px-8 py-16 text-center">
      <p className="text-red-600">{error}</p>
      <button onClick={() => navigate('/bills')} className="btn-secondary mt-4">← Back</button>
    </div>
  )

  const invoice = bill?.invoices?.[0]
  const scores  = invoice?.confidence_scores ? JSON.parse(invoice.confidence_scores) : {}
  const flags   = invoice?.validation_flags  ? JSON.parse(invoice.validation_flags)  : []

  return (
    <div>
      <PageHeader
        title={bill.filename}
        subtitle={<StatusBadge status={bill.status} />}
        actions={
          <div className="flex gap-2">
            <button onClick={() => navigate('/bills')} className="btn-ghost">
              <ArrowLeft size={15} /> Back
            </button>
            <a href={downloadUrl(id)} className="btn-secondary" download>
              <Download size={15} /> {t('download')}
            </a>
            {bill.status === 'pending' && (
              <button onClick={handleOCR} disabled={ocrBusy} className="btn-secondary">
                {ocrBusy ? <Spinner size={14} /> : <Scan size={15} />} {t('runOCR')}
              </button>
            )}
            {(bill.status === 'processed' || bill.status === 'ocr_processing') && (
              <button onClick={handleExtract} disabled={extBusy} className="btn-primary">
                {extBusy ? <Spinner size={14} /> : <Cpu size={15} />} {t('runExtract')}
              </button>
            )}
          </div>
        }
      />

      {error && (
        <div className="mx-8 mt-4 flex items-center gap-2 text-red-700 bg-red-50 border border-red-200 rounded px-3 py-2 text-sm">
          <AlertCircle size={15} /> {error}
        </div>
      )}

      {/* Validation flags */}
      {flags.length > 0 && (
        <div className="mx-8 mt-4 bg-yellow-50 border border-yellow-200 rounded px-4 py-3">
          <p className="text-xs font-medium text-yellow-800 mb-1">Flags</p>
          {flags.map((f, i) => (
            <p key={i} className="text-xs text-yellow-700">• {f}</p>
          ))}
        </div>
      )}

      <div className="px-8 py-6 grid grid-cols-1 xl:grid-cols-2 gap-6">
        {/* ── Left: Bill image ── */}
        <div className="card overflow-hidden">
          <div className="px-4 py-3 border-b border-border flex items-center justify-between">
            <h2>Original Bill</h2>
          </div>
          <div className="p-3 bg-gray-50 min-h-64 flex items-center justify-center">
            {imgError ? (
              <p className="text-gray-400 text-sm">Image not available</p>
            ) : (
              <img
                src={previewUrl(id)}
                alt="Bill preview"
                className="max-w-full max-h-[600px] object-contain rounded shadow-sm"
                onError={() => setImgError(true)}
              />
            )}
          </div>
          {/* Raw OCR text */}
          {bill.raw_ocr_text && (
            <div className="border-t border-border">
              <details className="group">
                <summary className="px-4 py-2 text-xs text-gray-500 cursor-pointer hover:text-gray-700 select-none">
                  Raw OCR text ▸
                </summary>
                <pre className="px-4 pb-4 text-xs text-gray-600 whitespace-pre-wrap font-mono leading-5 max-h-48 overflow-y-auto">
                  {bill.raw_ocr_text}
                </pre>
              </details>
            </div>
          )}
        </div>

        {/* ── Right: Extracted fields ── */}
        <div className="space-y-5">
          {/* Invoice header fields */}
          <div className="card px-5 py-4">
            <h2 className="mb-3">Invoice Details</h2>
            {!invoice ? (
              <p className="text-sm text-gray-400 py-4 text-center">
                {bill.status === 'pending'
                  ? 'Run OCR first, then extract fields.'
                  : bill.status === 'processed'
                  ? 'Click "Extract Fields" to read invoice data.'
                  : 'No invoice data yet.'}
              </p>
            ) : (
              <div>
                <FieldRow
                  label={t('shopName')}
                  value={invoice.shop_name}
                  original={invoice.shop_name_original}
                  confidence={scores.shop_name}
                  onSave={v => handleCorrection('shop_name', invoice.shop_name_original, v)}
                />
                <FieldRow
                  label={t('gstin')}
                  value={invoice.gstin}
                  original={invoice.gstin_original}
                  confidence={scores.gstin}
                  onSave={v => handleCorrection('gstin', invoice.gstin_original, v)}
                />
                <FieldRow
                  label={t('invoiceNo')}
                  value={invoice.invoice_number}
                  original={invoice.invoice_number_original}
                  confidence={scores.invoice_number}
                  onSave={v => handleCorrection('invoice_number', invoice.invoice_number_original, v)}
                />
                <FieldRow
                  label={t('date')}
                  value={invoice.invoice_date}
                  original={invoice.invoice_date_original}
                  confidence={scores.invoice_date}
                  onSave={v => handleCorrection('invoice_date', invoice.invoice_date_original, v)}
                />
                {invoice.is_duplicate && (
                  <div className="mt-3 flex items-center gap-2 text-yellow-700 bg-yellow-50 border border-yellow-200 rounded px-3 py-2 text-xs">
                    <AlertCircle size={13} /> {t('duplicate')}
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Amounts */}
          {invoice && (
            <div className="card px-5 py-4">
              <h2 className="mb-3">Amounts</h2>
              <AmountRow label={t('subtotal')} paise={invoice.subtotal_paise}
                onSave={p => handleCorrection('subtotal_paise', invoice.subtotal_paise, p)} />
              <AmountRow label={t('cgst')} paise={invoice.cgst_paise}
                onSave={p => handleCorrection('cgst_paise', invoice.cgst_paise, p)} />
              <AmountRow label={t('sgst')} paise={invoice.sgst_paise}
                onSave={p => handleCorrection('sgst_paise', invoice.sgst_paise, p)} />
              {invoice.igst_paise > 0 && (
                <AmountRow label={t('igst')} paise={invoice.igst_paise}
                  onSave={p => handleCorrection('igst_paise', invoice.igst_paise, p)} />
              )}
              <div className="flex items-center justify-between pt-3 mt-1 border-t border-border">
                <span className="text-sm font-semibold text-gray-800">{t('total')}</span>
                <span className="text-base font-semibold text-gray-900">{formatPaise(invoice.total_paise)}</span>
              </div>
            </div>
          )}

          {/* Line items */}
          {invoice?.line_items?.length > 0 && (
            <div className="card overflow-hidden">
              <div className="px-5 py-3 border-b border-border">
                <h2>{t('items')} ({invoice.line_items.length})</h2>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead className="bg-gray-50 border-b border-border">
                    <tr>
                      <th className="table-head">{t('description')}</th>
                      <th className="table-head text-right">{t('qty')}</th>
                      <th className="table-head">{t('unit')}</th>
                      <th className="table-head text-right">{t('rate')}</th>
                      <th className="table-head text-right">{t('amount')}</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border">
                    {invoice.line_items.map(item => (
                      <tr key={item.id} className="hover:bg-gray-50">
                        <td className="table-cell">{item.description || '—'}</td>
                        <td className="table-cell text-right">{item.quantity ?? '—'}</td>
                        <td className="table-cell">{item.unit || '—'}</td>
                        <td className="table-cell text-right font-mono">{formatPaise(item.rate_paise)}</td>
                        <td className="table-cell text-right font-mono font-medium">{formatPaise(item.amount_paise)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
