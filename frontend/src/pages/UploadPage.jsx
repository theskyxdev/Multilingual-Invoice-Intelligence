import { useState, useCallback } from 'react'
import { useDropzone } from 'react-dropzone'
import { useNavigate } from 'react-router-dom'
import { Upload, FileText, Image, AlertCircle, CheckCircle } from 'lucide-react'
import { uploadBill, runOCR, runExtraction } from '../lib/api'
import { useLang } from '../context/LangContext'
import PageHeader from '../components/PageHeader'
import Spinner from '../components/Spinner'

const STEPS = ['upload', 'ocr', 'extract', 'done']

function Step({ label, state }) {
  return (
    <div className="flex items-center gap-2 text-sm">
      {state === 'done'    && <CheckCircle size={16} className="text-green-500" />}
      {state === 'active'  && <Spinner size={16} />}
      {state === 'pending' && <div className="w-4 h-4 rounded-full border-2 border-gray-300" />}
      {state === 'error'   && <AlertCircle size={16} className="text-red-500" />}
      <span className={
        state === 'active' ? 'text-gray-900 font-medium' :
        state === 'done'   ? 'text-gray-600' :
        state === 'error'  ? 'text-red-600' :
        'text-gray-400'
      }>{label}</span>
    </div>
  )
}

export default function UploadPage() {
  const { t } = useLang()
  const navigate = useNavigate()
  const [file, setFile]       = useState(null)
  const [progress, setProgress] = useState(0)
  const [phase, setPhase]     = useState(null)   // null | upload | ocr | extract | done | error
  const [error, setError]     = useState(null)
  const [billId, setBillId]   = useState(null)
  const [duplicate, setDuplicate] = useState(false)

  const stepState = (s) => {
    if (!phase) return 'pending'
    const idx   = STEPS.indexOf(s)
    const cur   = STEPS.indexOf(phase === 'error' ? (billId ? (phase === 'ocr' ? 'ocr' : 'extract') : 'upload') : phase)
    if (phase === 'error') return idx < cur ? 'done' : idx === cur ? 'error' : 'pending'
    if (idx < STEPS.indexOf(phase)) return 'done'
    if (s === phase) return phase === 'done' ? 'done' : 'active'
    return 'pending'
  }

  const onDrop = useCallback((accepted) => {
    if (accepted[0]) { setFile(accepted[0]); setError(null); setPhase(null) }
  }, [])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'image/jpeg': [], 'image/png': [], 'application/pdf': [] },
    maxSize: 10 * 1024 * 1024,
    multiple: false,
    onDropRejected: (r) => setError(r[0]?.errors[0]?.message ?? 'File rejected'),
  })

  async function handleUpload() {
    if (!file) return
    setError(null); setPhase('upload'); setProgress(0)
    try {
      const up = await uploadBill(file, setProgress)
      setBillId(up.bill_id)
      setDuplicate(up.duplicate_warning)
      setPhase('ocr')
      await runOCR(up.bill_id)
      setPhase('extract')
      await runExtraction(up.bill_id)
      setPhase('done')
      setTimeout(() => navigate(`/bills/${up.bill_id}`), 800)
    } catch (e) {
      setError(e.response?.data?.detail ?? e.message)
      setPhase('error')
    }
  }

  const fileIcon = file?.type === 'application/pdf' ? FileText : Image

  return (
    <div>
      <PageHeader title={t('upload')} subtitle="JPEG, PNG or PDF · Max 10 MB" />

      <div className="px-8 py-8 max-w-xl">
        {/* Drop zone */}
        <div
          {...getRootProps()}
          className={`border-2 border-dashed rounded-lg px-6 py-14 text-center cursor-pointer transition-colors ${
            isDragActive ? 'border-accent-400 bg-accent-50' : 'border-border hover:border-accent-400 hover:bg-accent-50'
          }`}
        >
          <input {...getInputProps()} />
          <Upload size={32} className="mx-auto mb-3 text-gray-300" strokeWidth={1.4} />
          <p className="text-gray-600 text-sm">{t('dragDrop')}</p>
          <p className="text-gray-400 text-xs mt-1">{t('fileTypes')}</p>
        </div>

        {/* Selected file */}
        {file && (
          <div className="mt-4 card px-4 py-3 flex items-center gap-3">
            <FileText size={18} className="text-accent-500 shrink-0" />
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-gray-800 truncate">{file.name}</p>
              <p className="text-xs text-gray-400">{(file.size / 1024).toFixed(0)} KB</p>
            </div>
          </div>
        )}

        {/* Duplicate warning */}
        {duplicate && (
          <div className="mt-3 flex items-center gap-2 text-yellow-700 bg-yellow-50 border border-yellow-200 rounded px-3 py-2 text-sm">
            <AlertCircle size={15} /> {t('duplicate')}
          </div>
        )}

        {/* Error */}
        {error && (
          <div className="mt-3 flex items-center gap-2 text-red-700 bg-red-50 border border-red-200 rounded px-3 py-2 text-sm">
            <AlertCircle size={15} /> {error}
          </div>
        )}

        {/* Progress steps */}
        {phase && (
          <div className="mt-5 card px-5 py-4 space-y-2.5">
            <Step label="Uploading file…"      state={stepState('upload')} />
            <Step label="Reading text (OCR)…"  state={stepState('ocr')}    />
            <Step label="Extracting fields…"   state={stepState('extract')} />
            <Step label="Done"                 state={stepState('done')}   />
            {phase === 'upload' && progress > 0 && progress < 100 && (
              <div className="w-full bg-gray-200 rounded-full h-1 mt-1">
                <div className="bg-accent-500 h-1 rounded-full transition-all" style={{ width: `${progress}%` }} />
              </div>
            )}
          </div>
        )}

        {/* Upload button */}
        {!phase || phase === 'error' ? (
          <button
            onClick={handleUpload}
            disabled={!file}
            className="btn-primary mt-5 w-full justify-center py-2.5"
          >
            <Upload size={15} /> {t('uploadBtn')}
          </button>
        ) : phase === 'done' ? (
          <button onClick={() => navigate(`/bills/${billId}`)} className="btn-primary mt-5 w-full justify-center py-2.5">
            View Bill →
          </button>
        ) : null}
      </div>
    </div>
  )
}
