import { NavLink } from 'react-router-dom'
import { useData } from '../hooks/useData'
import logo from '../assets/logo.png'

const NAV_ITEMS = [
  { to: '/', label: 'Overview', icon: '◉' },
  { to: '/teams', label: 'Teams', icon: '▤' },
  { to: '/bracket', label: 'Bracket', icon: '⟐' },
  { to: '/analytics', label: 'Analytics', icon: '◫' },
  { to: '/advanced', label: 'Advanced', icon: '⚡' },
  { to: '/quality', label: 'Quality', icon: '✓' },
]

export default function Layout({ children }) {
  const { data, loading, error } = useData()

  return (
    <div className="flex h-screen overflow-hidden">
      {/* Sidebar */}
      <nav className="w-56 shrink-0 border-r border-border bg-surface flex flex-col">
        <div className="px-5 py-5 border-b border-border flex items-center gap-3">
          <img src={logo} alt="Perez Picks" className="w-10 h-10 rounded-lg object-cover" />
          <div>
            <h1 className="text-sm font-semibold tracking-wide text-text-primary">Perez Picks</h1>
            <p className="text-xs text-text-muted mt-0.5">2026 NCAA Tournament</p>
          </div>
        </div>

        <div className="flex-1 py-3">
          {NAV_ITEMS.map(item => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === '/'}
              className={({ isActive }) =>
                `flex items-center gap-3 px-5 py-2.5 text-sm transition-colors ${
                  isActive
                    ? 'text-text-primary bg-surface-hover border-r-2 border-accent'
                    : 'text-text-secondary hover:text-text-primary hover:bg-surface-hover'
                }`
              }
            >
              <span className="text-base w-5 text-center opacity-60">{item.icon}</span>
              {item.label}
            </NavLink>
          ))}
        </div>

        {data && (
          <div className="px-5 py-4 border-t border-border">
            <div className="flex items-center gap-2">
              <span className={`w-2 h-2 rounded-full ${
                data.meta.readiness_status === 'READY' ? 'bg-pass' :
                data.meta.readiness_status === 'READY_WITH_WARNINGS' ? 'bg-warn' : 'bg-fail'
              }`} />
              <span className="text-xs text-text-muted">
                {data.meta.readiness_status?.replace(/_/g, ' ')}
              </span>
            </div>
            <p className="text-xs text-text-muted mt-1">
              {data.teams.length} teams loaded
            </p>
          </div>
        )}
      </nav>

      {/* Main content */}
      <main className="flex-1 overflow-y-auto bg-surface">
        {loading ? (
          <div className="flex items-center justify-center h-full">
            <p className="text-text-muted text-sm">Loading tournament data...</p>
          </div>
        ) : error ? (
          <div className="flex items-center justify-center h-full">
            <div className="text-center">
              <p className="text-fail text-sm font-medium">Data Load Error</p>
              <p className="text-text-muted text-xs mt-1">{error}</p>
            </div>
          </div>
        ) : (
          <div className="p-8">
            {children}
          </div>
        )}
      </main>
    </div>
  )
}
