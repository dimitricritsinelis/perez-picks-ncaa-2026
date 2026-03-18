import { useState, useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import { useData, REGION_COLORS, fmt } from '../hooks/useData'

const COLUMNS = [
  { key: 'seed', label: 'Seed', w: 'w-14' },
  { key: 'name', label: 'Team', w: 'w-40' },
  { key: 'region', label: 'Region', w: 'w-20' },
  { key: 'conf', label: 'Conf', w: 'w-20' },
  { key: 'record', label: 'Record', w: 'w-16' },
  { key: 'consensus_pct', label: 'Consensus', w: 'w-24', fmt: v => fmt(v) + '%' },
  { key: 'adj_margin', label: 'Eff Margin', w: 'w-22', fmt: v => (v > 0 ? '+' : '') + fmt(v) },
  { key: 'balance', label: 'Balance', w: 'w-20', fmt: v => fmt(v, 3) },
  { key: 'r1_win_prob', label: 'R1 Win%', w: 'w-20', fmt: v => v != null ? (v * 100).toFixed(1) + '%' : '—' },
  { key: 'title_score', label: 'Title', w: 'w-16', fmt: v => v != null ? fmt(v, 3) : '—' },
  { key: 'volatility', label: 'Volatility', w: 'w-20', fmt: v => fmt(v, 3) },
]

export default function Teams() {
  const { data } = useData()
  const navigate = useNavigate()
  const [sortKey, setSortKey] = useState('consensus_pct')
  const [sortDir, setSortDir] = useState('desc')
  const [regionFilter, setRegionFilter] = useState('all')
  const [search, setSearch] = useState('')

  const teams = useMemo(() => {
    if (!data) return []
    let list = [...data.teams]

    if (regionFilter !== 'all') {
      list = list.filter(t => t.region === regionFilter)
    }
    if (search) {
      const q = search.toLowerCase()
      list = list.filter(t =>
        t.name.toLowerCase().includes(q) ||
        t.conf.toLowerCase().includes(q) ||
        t.team_id.includes(q)
      )
    }

    list.sort((a, b) => {
      const av = a[sortKey], bv = b[sortKey]
      if (av == null && bv == null) return 0
      if (av == null) return 1
      if (bv == null) return -1
      if (typeof av === 'string') return sortDir === 'asc' ? av.localeCompare(bv) : bv.localeCompare(av)
      return sortDir === 'asc' ? av - bv : bv - av
    })

    return list
  }, [data, sortKey, sortDir, regionFilter, search])

  if (!data) return null

  function toggleSort(key) {
    if (sortKey === key) {
      setSortDir(d => d === 'asc' ? 'desc' : 'asc')
    } else {
      setSortKey(key)
      setSortDir(key === 'name' || key === 'seed' ? 'asc' : 'desc')
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex items-baseline justify-between">
        <h2 className="text-xl font-semibold">All Teams</h2>
        <p className="text-xs text-text-muted">{teams.length} teams</p>
      </div>

      {/* Filters */}
      <div className="flex gap-3 items-center">
        <input
          type="text"
          placeholder="Search teams..."
          value={search}
          onChange={e => setSearch(e.target.value)}
          className="bg-surface-raised border border-border rounded-md px-3 py-1.5 text-sm text-text-primary placeholder-text-muted outline-none focus:border-accent w-56"
        />
        <div className="flex gap-1">
          {['all', 'East', 'West', 'South', 'Midwest'].map(r => (
            <button
              key={r}
              onClick={() => setRegionFilter(r)}
              className={`px-3 py-1 text-xs rounded-md transition-colors ${
                regionFilter === r
                  ? 'bg-accent/20 text-accent border border-accent/30'
                  : 'text-text-muted hover:text-text-secondary border border-transparent'
              }`}
            >
              {r === 'all' ? 'All' : r}
            </button>
          ))}
        </div>
      </div>

      {/* Table */}
      <div className="bg-surface-raised border border-border rounded-lg overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-border">
              {COLUMNS.map(col => (
                <th
                  key={col.key}
                  onClick={() => toggleSort(col.key)}
                  className={`px-3 py-2.5 text-left text-xs font-medium text-text-muted uppercase tracking-wider cursor-pointer hover:text-text-secondary select-none ${col.w}`}
                >
                  <span className="flex items-center gap-1">
                    {col.label}
                    {sortKey === col.key && (
                      <span className="text-accent">{sortDir === 'asc' ? '↑' : '↓'}</span>
                    )}
                  </span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {teams.map(team => (
              <tr
                key={team.team_id}
                onClick={() => navigate(`/teams/${team.team_id}`)}
                className="border-b border-border-subtle hover:bg-surface-hover cursor-pointer transition-colors"
              >
                {COLUMNS.map(col => {
                  const val = team[col.key]
                  let display = col.fmt ? col.fmt(val) : (val ?? '—')

                  return (
                    <td key={col.key} className={`px-3 py-2 ${col.key === 'name' ? 'font-medium text-text-primary' : 'text-text-secondary font-mono text-xs'}`}>
                      {col.key === 'region' ? (
                        <span className="flex items-center gap-1.5">
                          <span className="w-2 h-2 rounded-full" style={{ backgroundColor: REGION_COLORS[val] }} />
                          {val}
                        </span>
                      ) : display}
                    </td>
                  )
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
