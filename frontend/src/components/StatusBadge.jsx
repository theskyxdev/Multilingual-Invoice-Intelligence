import { statusBadge } from '../lib/utils'

const labels = {
  pending:        'Pending',
  ocr_processing: 'Reading',
  processed:      'OCR Done',
  extracted:      'Extracted',
  reviewed:       'Reviewed',
}

export default function StatusBadge({ status }) {
  return (
    <span className={statusBadge(status)}>
      {labels[status] ?? status}
    </span>
  )
}
