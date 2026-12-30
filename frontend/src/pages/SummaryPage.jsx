import { useState, useEffect } from 'react'
import { Download, AlertCircle, FileText } from 'lucide-react'
import { Link } from 'react-router-dom'
import { listBills, getBill } from '../lib/api'
import { formatPaise } from '../lib/utils'
import { useLang } from '../context/LangContext'
import PageHeader from '../components/PageHeader'
import Spinner from '../components/Spinner'
import EmptyState from '../components/EmptyState'

function StatCard({ label, value, sub }) {
  return (
    <div className="card px-5 py-5">
      <p className="text-xs text-gray-500 uppercase tracking-wide mb-1">{label}</p>
      <p className="text-2xl font-semibold text-gray-900">{value}</p>
      {sub && <p className="text-xs text-gray-400 mt-0.5">{sub}</p>}
    </div>
  )
}

function buildSummary(fullBills) {
  const months = {}
  for (const b of fullBills) {
    const inv = b.invoices?.[0]
    if (!inv) continue                          // bill has no invoice yet — skip
    // Use uploaded_at month as grouping key
    const key = (b.uploaded_at ?? '').slice(0, 7) || 'Unknown'
    if (!months[key]) months[key] = { bills: 0, total: 0, cgst: 0, sgst: 0, igst: 0 }
    months[key].bills += 1
    months[key].total += inv.total_paise  ?? 0
    months[key].cgst  += inv.cgst_paise   ?? 0
    months[key].sgst  += inv.sgst_paise   ?? 0
    months[key].igst  += inv.igst_paise   ?? 0
  }
  return Object.entries(months)
    .sort(([a], [b]) => b.localeCompare(a))   // newest first
    .map(([month, data]) => ({ month, ...data }))
}

function exportCSV(rows) {
  const header = 'Month,Bills,Total (Rs),CGST (Rs),SGST (Rs),IGST (Rs),Tax Total (Rs)\n'
  const body = rows.map(r =>
    [
      r.month, r.bills,
      (r.total / 100).toFixed(2),
      (r.cgst  / 100).toFixed(2),
      (r.sgst  / 100).toFixed(2),
      (r.igst  / 100).toFixed(2),
      ((r.cgst + r.sgst + r.igst) / 100).toFixed(2),
    ].join(',')
  ).join('\n')
  const blob = new Blob([header + body], { type: 'text/csv' })
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = 'invoice_summary.csv'
  a.click()
}

export default function SummaryPage() {
  const { t } = useLang()
  const [rows, setRows]       = useState([])
  const [fullBills, setFull]  = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError]     = useState(null)
  const [filterMonth, setFilter] = useState('')
  const [search, setSearch]   = useState('')

  useEffect(() => {
    setLoading(true)
    setError(null)

    listBills(0, 500)
      .then(async (list) => {
        // Fetch full bill details (includes invoices[])
        const settled = await Promise.allSettled(list.map(b => getBill(b.id)))
        const full = settled
          .filter(r => r.status === 'fulfilled')
          .map(r => r.value)
        setFull(full)
        setRows(buildSummary(full))
      })
      .catch(err => setError(err.message ?? 'Failed to load bills'))
      .finally(() => setLoading(false))
  }, [])

  // ── Aggregates ──────────────────────────────────────────────
  const grandTotal = rows.reduce((s, r) => s + r.total, 0)
  const grandTax   = rows.reduce((s, r) => s + r.cgst + r.sgst + r.igst, 0)
  const totalBills = rows.reduce((s, r) => s + r.bills, 0)
  const months     = rows.map(r => r.month)

  // ── Filtered bill list (shown when search or month filter active) ──
  const filtered = fullBills.filter(b => {
    const inv = b.invoices?.[0]
    if (!inv) return false
    const mo = (b.uploaded_at ?? '').slice(0, 7)
    if (filterMonth && mo !== filterMonth) return false
    if (!search) return true
    const q = search.toLowerCase()
    return (
      b.filename?.toLowerCase().includes(q) ||
      inv.shop_name?.toLowerCase().includes(q) ||
      inv.gstin?.toLowerCase().includes(q) ||
      inv.invoice_number?.toLowerCase().includes(q)
    )
  })

  // ── Render ───────────────────────────────────────────────────
  if (loading) return <div className="flex justify-center py-24"><Spinner /></div>

  if (error) return (
    <div>
      <PageHeader title={t('summary')} />
      <div className="mx-8 mt-6 flex items-center gap-2 text-red-700 bg-red-50 border border-red-200 rounded px-4 py-3 text-sm">
        <AlertCircle size={15} /> {error}
      </div>
    </div>
  )

  const hasInvoices = totalBills > 0

  return (
    <div>
      <PageHeader
        title={t('summary')}
        subtitle={hasInvoices ? `${totalBills} bill${totalBills !== 1 ? 's' : ''} with invoice data` : undefined}
        actions={
          hasInvoices && (
            <button onClick={() => exportCSV(rows)} className="btn-secondary">
              <Download size={15} /> {t('exportCSV')}
            </button>
          )
        }
      />

      <div className="px-8 py-6 space-y-6">

        {/* ── KPI cards ── */}
        <div className="grid grid-cols-3 gap-4">
          <StatCard
            label={t('monthlyTotal')}
            value={hasInvoices ? formatPaise(grandTotal) : '—'}
            sub="all time"
          />
          <StatCard
            label={t('monthlyTax')}
            value={hasInvoices ? formatPaise(grandTax) : '—'}
            sub="CGST + SGST + IGST"
          />
          <StatCard
            label={t('billCount')}
            value={totalBills}
            sub="bills with invoice data"
          />
        </div>

        {/* ── Empty state ── */}
        {!hasInvoices ? (
          <EmptyState
            icon={FileText}
            message="No extracted invoices yet. Upload a bill and run OCR + Extract to see your summary."
            action={<Link to="/upload" className="btn-primary">Upload a bill</Link>}
          />
        ) : (
          <>
            {/* ── Monthly breakdown table ── */}
            <div className="card overflow-hidden">
              <div className="px-5 py-3 border-b border-border flex items-center justify-between">
                <h2>By Month</h2>
                <span className="text-xs text-gray-400">{rows.length} month{rows.length !== 1 ? 's' : ''}</span>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead className="bg-gray-50 border-b border-border">
                    <tr>
                      <th className="table-head">Month</th>
                      <th className="table-head text-right">Bills</th>
                      <th className="table-head text-right">Total Purchases</th>
                      <th className="table-head text-right">CGST</th>
                      <th className="table-head text-right">SGST</th>
                      <th className="table-head text-right">IGST</th>
                      <th className="table-head text-right">Tax Total</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border">
                    {rows.map(r => (
                      <tr
                        key={r.month}
                        className={`hover:bg-gray-50 ${filterMonth === r.month ? 'bg-accent-50' : ''}`}
                        onClick={() => setFilter(filterMonth === r.month ? '' : r.month)}
                        style={{ cursor: 'pointer' }}
                        title="Click to filter bills below"
                      >
                        <td className="table-cell font-medium">{r.month}</td>
                        <td className="table-cell text-right">{r.bills}</td>
                        <td className="table-cell text-right font-mono">{formatPaise(r.total)}</td>
                        <td className="table-cell text-right font-mono text-gray-500">{r.cgst  ? formatPaise(r.cgst)  : '—'}</td>
                        <td className="table-cell text-right font-mono text-gray-500">{r.sgst  ? formatPaise(r.sgst)  : '—'}</td>
                        <td className="table-cell text-right font-mono text-gray-500">{r.igst  ? formatPaise(r.igst)  : '—'}</td>
                        <td className="table-cell text-right font-mono font-medium">{formatPaise(r.cgst + r.sgst + r.igst)}</td>
                      </tr>
                    ))}
                    {/* Totals row */}
                    <tr className="bg-gray-50 font-semibold border-t-2 border-border">
                      <td className="table-cell">Total</td>
                      <td className="table-cell text-right">{totalBills}</td>
                      <td className="table-cell text-right font-mono">{formatPaise(grandTotal)}</td>
                      <td className="table-cell text-right font-mono text-gray-600">
                        {formatPaise(rows.reduce((s, r) => s + r.cgst, 0))}
                      </td>
                      <td className="table-cell text-right font-mono text-gray-600">
                        {formatPaise(rows.reduce((s, r) => s + r.sgst, 0))}
                      </td>
                      <td className="table-cell text-right font-mono text-gray-600">
                        {formatPaise(rows.reduce((s, r) => s + r.igst, 0))}
                      </td>
                      <td className="table-cell text-right font-mono">{formatPaise(grandTax)}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>

            {/* ── Search + bill list ── */}
            <div>
              <div className="flex gap-3 mb-3 items-center">
                <input
                  className="input max-w-xs"
                  placeholder={`${t('search')} shop, GSTIN, invoice…`}
                  value={search}
                  onChange={e => setSearch(e.target.value)}
                />
                <select
                  className="input max-w-[160px]"
                  value={filterMonth}
                  onChange={e => setFilter(e.target.value)}
                >
                  <option value="">All months</option>
                  {months.map(m => <option key={m} value={m}>{m}</option>)}
                </select>
                {(search || filterMonth) && (
                  <button
                    className="btn-ghost text-xs"
                    onClick={() => { setSearch(''); setFilter('') }}
                  >
                    Clear
                  </button>
                )}
              </div>

              {(search || filterMonth) && (
                <div className="card overflow-hidden">
                  <div className="px-5 py-3 border-b border-border">
                    <h2>
                      {filtered.length} bill{filtered.length !== 1 ? 's' : ''}
                      {filterMonth && ` · ${filterMonth}`}
                      {search && ` · "${search}"`}
                    </h2>
                  </div>
                  <div className="overflow-x-auto">
                    <table className="w-full">
                      <thead className="bg-gray-50 border-b border-border">
                        <tr>
                          <th className="table-head">File</th>
                          <th className="table-head">Shop</th>
                          <th className="table-head">Invoice No.</th>
                          <th className="table-head">Date</th>
                          <th className="table-head text-right">Total</th>
                          <th className="table-head text-right">CGST</th>
                          <th className="table-head text-right">SGST</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-border">
                        {filtered.length === 0 ? (
                          <tr>
                            <td colSpan={7} className="table-cell text-center text-gray-400 py-8">
                              No results
                            </td>
                          </tr>
                        ) : filtered.map(b => {
                          const inv = b.invoices[0]
                          return (
                            <tr key={b.id} className="hover:bg-gray-50">
                              <td className="table-cell">
                                <Link to={`/bills/${b.id}`} className="hover:text-accent-600 hover:underline">
                                  {b.filename}
                                </Link>
                              </td>
                              <td className="table-cell">{inv.shop_name || '—'}</td>
                              <td className="table-cell">{inv.invoice_number || '—'}</td>
                              <td className="table-cell">{inv.invoice_date || '—'}</td>
                              <td className="table-cell text-right font-mono font-medium">{formatPaise(inv.total_paise)}</td>
                              <td className="table-cell text-right font-mono text-gray-500">{inv.cgst_paise ? formatPaise(inv.cgst_paise) : '—'}</td>
                              <td className="table-cell text-right font-mono text-gray-500">{inv.sgst_paise ? formatPaise(inv.sgst_paise) : '—'}</td>
                            </tr>
                          )
                        })}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  )
}
