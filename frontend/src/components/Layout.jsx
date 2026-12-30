import { NavLink, Outlet } from 'react-router-dom'
import { Upload, FileText, BarChart2, Settings } from 'lucide-react'
import { useLang } from '../context/LangContext'

const nav = [
  { to: '/upload',  icon: Upload,    key: 'upload'  },
  { to: '/bills',   icon: FileText,  key: 'bills'   },
  { to: '/summary', icon: BarChart2, key: 'summary' },
]

export default function Layout() {
  const { t, lang, setLang } = useLang()

  return (
    <div className="flex h-screen overflow-hidden bg-surface">
      {/* Sidebar */}
      <aside className="w-56 shrink-0 bg-white border-r border-border flex flex-col">
        {/* Brand */}
        <div className="px-5 py-5 border-b border-border">
          <span className="font-semibold text-accent-600 tracking-tight text-base">
            {t('appName')}
          </span>
        </div>

        {/* Nav links */}
        <nav className="flex-1 px-3 py-4 space-y-0.5">
          {nav.map(({ to, icon: Icon, key }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2 rounded text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-accent-50 text-accent-600'
                    : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900'
                }`
              }
            >
              <Icon size={16} strokeWidth={1.8} />
              {t(key)}
            </NavLink>
          ))}
        </nav>

        {/* Language picker */}
        <div className="px-4 py-4 border-t border-border">
          <label className="label">{t('language')}</label>
          <select
            value={lang}
            onChange={e => setLang(e.target.value)}
            className="input text-xs py-1.5"
          >
            <option value="en">English</option>
            <option value="hi">हिंदी</option>
            <option value="mr">मराठी</option>
          </select>
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 overflow-y-auto">
        <Outlet />
      </main>
    </div>
  )
}
