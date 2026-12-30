import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { LangProvider } from './context/LangContext'
import Layout       from './components/Layout'
import UploadPage   from './pages/UploadPage'
import BillsPage    from './pages/BillsPage'
import BillDetailPage from './pages/BillDetailPage'
import SummaryPage  from './pages/SummaryPage'

export default function App() {
  return (
    <LangProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Layout />}>
            <Route index element={<Navigate to="/upload" replace />} />
            <Route path="upload"      element={<UploadPage />} />
            <Route path="bills"       element={<BillsPage />} />
            <Route path="bills/:id"   element={<BillDetailPage />} />
            <Route path="summary"     element={<SummaryPage />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </LangProvider>
  )
}
