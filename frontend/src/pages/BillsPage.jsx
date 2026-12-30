import { useState, useEffect } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { FileText, Trash2, Plus, Search } from 'lucide-react'
import { listBills, deleteBill } from '../lib/api'
import { fmtDate, truncate, langLabel } from '../lib/utils'
import { useLang } from '../context/LangContext'
import PageHeader from '../components/PageHeader'
import StatusBadge from '../components/StatusBadge'
import EmptyState from '../components/EmptyState'
import Spinner from '../components/Spinner'

export default function BillsPage() {
  const { t } = useLang()
  const navigate = useNavigate()
  const [bills, setBills]   = useState([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [deleting, setDeleting] = useState(null)

  useEffect(() => {
    setLoading(true)
    listBills().then(setBills).finally(() => setLoading(false))
  }, [])

  async function handleDelete(e, id) {
    e.stopPropagation()
    if (!confirm('Delete this bill?')) return
    setDeleting(id)
    await deleteBill(id)
    setBills(b => b.filter(x => x.id !== id))
    setDeleting(null)
  }

  const filtered = bills.filter(b =>
    b.filename?.toLowerCase().includes(search.toLowerCase())
  )

  return (
    <div>
      <PageHeader
        title={t('bills')}
        subtitle={`${bills.length} bill${bills.length !== 1 ? 's' : ''}`}
        actions={
          <Link to="/upload" className="btn-primary">
            <Plus size={15} /> {t('upload')}
          </Link>
        }
      />

      <div className="px-8 py-6">
        {/* Search */}
        <div className="relative mb-4 max-w-xs">
          <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
          <input
            className="input pl-8"
            placeholder={t('search')}
            value={search}
            onChange={e => setSearch(e.target.value)}
          />
        </div>

        {loading ? (
          <div className="flex justify-center py-16"><Spinner /></div>
        ) : filtered.length === 0 ? (
          <EmptyState
            icon={FileText}
            message={search ? 'No matching bills.' : t('noData')}
            action={!search && <Link to="/upload" className="btn-primary"><Plus size={14} /> {t('upload')}</Link>}
          />
        ) : (
          <div className="card overflow-hidden">
            <table className="w-full">
              <thead className="bg-gray-50 border-b border-border">
                <tr>
                  <th className="table-head">{t('bills')}</th>
                  <th className="table-head">{t('status')}</th>
                  <th className="table-head">{t('language')}</th>
                  <th className="table-head">Uploaded</th>
                  <th className="table-head w-10" />
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {filtered.map(bill => (
                  <tr
                    key={bill.id}
                    onClick={() => navigate(`/bills/${bill.id}`)}
                    className="hover:bg-gray-50 cursor-pointer transition-colors"
                  >
                    <td className="table-cell">
                      <div className="flex items-center gap-2.5">
                        <FileText size={15} className="text-gray-400 shrink-0" />
                        <div>
                          <p className="font-medium text-gray-800">{truncate(bill.filename)}</p>
                          <p className="text-xs text-gray-400">{bill.file_type?.toUpperCase()} · {bill.invoice_count} invoice{bill.invoice_count !== 1 ? 's' : ''}</p>
                        </div>
                      </div>
                    </td>
                    <td className="table-cell"><StatusBadge status={bill.status} /></td>
                    <td className="table-cell">{langLabel(bill.ocr_language)}</td>
                    <td className="table-cell text-gray-500">{fmtDate(bill.uploaded_at)}</td>
                    <td className="table-cell">
                      <button
                        onClick={e => handleDelete(e, bill.id)}
                        className="btn-ghost p-1.5 text-gray-400 hover:text-red-500"
                        disabled={deleting === bill.id}
                      >
                        {deleting === bill.id
                          ? <Spinner size={14} />
                          : <Trash2 size={14} />}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
