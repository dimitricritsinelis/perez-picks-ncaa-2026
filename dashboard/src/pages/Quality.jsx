import { useData, fmt } from '../hooks/useData'

function CheckRow({ check }) {
  const statusColors = {
    pass: { bg: 'bg-pass/10', text: 'text-pass', label: 'PASS' },
    warn: { bg: 'bg-warn/10', text: 'text-warn', label: 'WARN' },
    fail: { bg: 'bg-fail/10', text: 'text-fail', label: 'FAIL' },
  }
  const s = statusColors[check.status] || statusColors.fail

  const details = typeof check.details === 'string' ? check.details :
    Array.isArray(check.details) ? check.details.join('; ') :
    JSON.stringify(check.details)

  return (
    <div className="flex items-start gap-3 py-3 border-b border-border-subtle last:border-0">
      <span className={`px-2 py-0.5 text-xs font-medium rounded ${s.bg} ${s.text}`}>{s.label}</span>
      <div className="flex-1 min-w-0">
        <p className="text-sm text-text-primary font-medium">{check.check.replace(/_/g, ' ')}</p>
        <p className="text-xs text-text-muted mt-0.5 truncate" title={details}>{details}</p>
      </div>
    </div>
  )
}

function FieldCoverage({ teams }) {
  const fields = [
    'adj_oe', 'adj_de', 'efg_o', 'efg_d', 'ball_sec', 'force_to',
    'consensus_pct', 'balance', 'r1_win_prob', 'title_score',
    'deep_run', 'volatility', 'exp_idx', 's_diff',
    'fragility', 'record', 'mkt_power', 'dk_title_prob', 'dk_ff_prob',
    'barthag', 'sos', 'injured'
  ]

  const coverage = fields.map(f => {
    const present = teams.filter(t => t[f] != null).length
    return { field: f, present, total: teams.length, pct: present / teams.length }
  })

  return (
    <div className="bg-surface-raised border border-border rounded-lg p-5">
      <h3 className="text-sm font-medium text-text-primary mb-3">Field Coverage</h3>
      <div className="space-y-1.5">
        {coverage.map(c => (
          <div key={c.field} className="flex items-center gap-3">
            <span className="text-xs text-text-secondary w-48 font-mono">{c.field}</span>
            <div className="flex-1 h-2 bg-border rounded-full overflow-hidden">
              <div
                className={`h-full rounded-full transition-all ${c.pct >= 0.95 ? 'bg-pass' : c.pct >= 0.5 ? 'bg-warn' : 'bg-fail'}`}
                style={{ width: `${c.pct * 100}%` }}
              />
            </div>
            <span className="font-mono text-xs text-text-muted w-16 text-right">{c.present}/{c.total}</span>
          </div>
        ))}
      </div>
    </div>
  )
}

function DataSourceSummary({ meta }) {
  return (
    <div className="bg-surface-raised border border-border rounded-lg p-5">
      <h3 className="text-sm font-medium text-text-primary mb-3">Data Sources</h3>
      <div className="space-y-2">
        <div>
          <p className="text-xs text-text-muted">Sources</p>
          <p className="text-sm text-text-primary">{meta.sources || '—'}</p>
        </div>
        <div>
          <p className="text-xs text-text-muted">Market Scope</p>
          <p className="text-sm text-text-primary">{meta.market_scope || '—'}</p>
        </div>
        <div>
          <p className="text-xs text-text-muted">Fields per Team</p>
          <p className="font-mono text-sm">{meta.fields || '—'}</p>
        </div>
        <div>
          <p className="text-xs text-text-muted">Format</p>
          <p className="text-sm text-text-secondary">{meta.format || '—'}</p>
        </div>
      </div>
    </div>
  )
}

function MarketCoverage({ matchups }) {
  const total = matchups.length
  const withSpread = matchups.filter(m => m.spread != null).length
  const withBothMl = matchups.filter(m => m.ml_fav != null && m.ml_dog != null).length
  const withTotal = matchups.filter(m => m.total != null).length
  const tbd = matchups.filter(m => m.tbd).length

  const missing = matchups.filter(m => !m.tbd && (m.spread == null || m.ml_fav == null))

  return (
    <div className="bg-surface-raised border border-border rounded-lg p-5">
      <h3 className="text-sm font-medium text-text-primary mb-3">Market Data Coverage</h3>
      <div className="grid grid-cols-5 gap-4 mb-4">
        <div>
          <p className="text-xs text-text-muted">Total matchups</p>
          <p className="font-mono text-lg">{total}</p>
        </div>
        <div>
          <p className="text-xs text-text-muted">With spread</p>
          <p className="font-mono text-lg text-pass">{withSpread}</p>
        </div>
        <div>
          <p className="text-xs text-text-muted">With both MLs</p>
          <p className="font-mono text-lg text-pass">{withBothMl}</p>
        </div>
        <div>
          <p className="text-xs text-text-muted">With O/U total</p>
          <p className="font-mono text-lg">{withTotal}</p>
        </div>
        <div>
          <p className="text-xs text-text-muted">TBD (First Four)</p>
          <p className="font-mono text-lg text-warn">{tbd}</p>
        </div>
      </div>
      {missing.length > 0 && (
        <>
          <p className="text-xs text-text-muted mb-1">Matchups missing line data:</p>
          {missing.map((m, i) => (
            <p key={i} className="text-xs text-fail">{m.higher_seed_team} vs {m.lower_seed_team}</p>
          ))}
        </>
      )}
    </div>
  )
}

export default function Quality() {
  const { data } = useData()
  if (!data) return null

  const report = data.validation
  const checks = report?.checks || []

  return (
    <div className="space-y-6">
      <div className="flex items-baseline justify-between">
        <div>
          <h2 className="text-xl font-semibold">Data Quality</h2>
          <p className="text-sm text-text-muted mt-0.5">Pipeline validation and data completeness</p>
        </div>
        <div className="flex items-center gap-2">
          <span className={`w-2.5 h-2.5 rounded-full ${
            report?.readiness_status === 'READY' ? 'bg-pass' :
            report?.readiness_status === 'READY_WITH_WARNINGS' ? 'bg-warn' : 'bg-fail'
          }`} />
          <span className="text-sm font-medium">{report?.readiness_status?.replace(/_/g, ' ')}</span>
        </div>
      </div>

      {/* Validation checks */}
      <div className="grid grid-cols-3 gap-4">
        <div className="bg-surface-raised border border-border rounded-lg p-5 text-center">
          <p className="text-3xl font-mono font-semibold text-pass">{report?.pass_count || 0}</p>
          <p className="text-xs text-text-muted mt-1">Passed</p>
        </div>
        <div className="bg-surface-raised border border-border rounded-lg p-5 text-center">
          <p className="text-3xl font-mono font-semibold text-warn">{report?.warn_count || 0}</p>
          <p className="text-xs text-text-muted mt-1">Warnings</p>
        </div>
        <div className="bg-surface-raised border border-border rounded-lg p-5 text-center">
          <p className="text-3xl font-mono font-semibold text-fail">{report?.fail_count || 0}</p>
          <p className="text-xs text-text-muted mt-1">Failed</p>
        </div>
      </div>

      <div className="bg-surface-raised border border-border rounded-lg p-5">
        <h3 className="text-sm font-medium text-text-primary mb-3">Validation Checks ({checks.length})</h3>
        {checks.map((check, i) => <CheckRow key={i} check={check} />)}
      </div>

      <div className="grid grid-cols-2 gap-6">
        <FieldCoverage teams={data.teams} />
        <DataSourceSummary meta={data.meta} />
      </div>

      <MarketCoverage matchups={data.matchups} />
    </div>
  )
}
