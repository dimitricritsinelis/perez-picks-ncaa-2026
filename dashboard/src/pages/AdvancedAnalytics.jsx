import { useState, useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import { useData, REGION_COLORS, fmt, pct } from '../hooks/useData'
import {
  ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  Cell, BarChart, Bar, RadarChart, Radar, PolarGrid, PolarAngleAxis, ReferenceLine,
} from 'recharts'

// ─── Shared helpers ──────────────────────────────────────────────

function Section({ title, subtitle, children }) {
  return (
    <div className="space-y-4">
      <div>
        <h3 className="text-base font-semibold text-text-primary">{title}</h3>
        {subtitle && <p className="text-xs text-text-muted mt-0.5">{subtitle}</p>}
      </div>
      {children}
    </div>
  )
}

function Widget({ title, subtitle, children, className = '' }) {
  return (
    <div className={`bg-surface-raised border border-border rounded-lg p-4 ${className}`}>
      <h4 className="text-sm font-medium text-text-primary mb-0.5">{title}</h4>
      {subtitle && <p className="text-xs text-text-muted mb-3">{subtitle}</p>}
      {children}
    </div>
  )
}

function TeamChip({ team, navigate, showSeed = false, showMetric = null }) {
  return (
    <span
      onClick={() => navigate(`/teams/${team.team_id}`)}
      className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs cursor-pointer hover:brightness-125 transition-all"
      style={{ backgroundColor: (REGION_COLORS[team.region] || '#888') + '25', color: REGION_COLORS[team.region] || '#888' }}
    >
      {showSeed && <span className="font-mono opacity-70">{team.seed}</span>}
      <span className="font-medium">{team.name}</span>
      {showMetric != null && <span className="font-mono opacity-70">{showMetric}</span>}
    </span>
  )
}

// ─── W1: Title Contender Tier List ────────────────────────────────

function TierList({ teams, navigate }) {
  const [metric, setMetric] = useState('title_score')
  const labels = { title_score: 'Title Score', deep_run: 'Deep Run', consensus_pct: 'Consensus %' }
  const tiers = useMemo(() => {
    const eligible = [...teams].filter(t => t[metric] != null).sort((a, b) => b[metric] - a[metric])
    const max = eligible[0]?.[metric] || 1
    const norm = metric === 'consensus_pct' ? 100 : 1
    return {
      S: eligible.filter(t => t[metric] / norm >= 0.90),
      A: eligible.filter(t => t[metric] / norm >= 0.75 && t[metric] / norm < 0.90),
      B: eligible.filter(t => t[metric] / norm >= 0.55 && t[metric] / norm < 0.75),
      C: eligible.filter(t => t[metric] / norm >= 0.35 && t[metric] / norm < 0.55),
    }
  }, [teams, metric])

  const tierColors = { S: '#22c55e', A: '#3b82f6', B: '#f59e0b', C: '#a3a3a3' }

  return (
    <Widget title="Title Contender Tiers" subtitle="Teams ranked into tiers by composite score">
      <div className="flex gap-1 mb-3">
        {Object.entries(labels).map(([k, v]) => (
          <button key={k} onClick={() => setMetric(k)}
            className={`px-2 py-0.5 text-xs rounded transition-colors ${metric === k ? 'bg-accent/20 text-accent border border-accent/30' : 'text-text-muted hover:text-text-secondary border border-transparent'}`}>
            {v}
          </button>
        ))}
      </div>
      <div className="space-y-2">
        {Object.entries(tiers).map(([tier, list]) => (
          <div key={tier} className="flex items-start gap-2">
            <span className="text-xs font-bold w-5 shrink-0 mt-1" style={{ color: tierColors[tier] }}>{tier}</span>
            <div className="flex flex-wrap gap-1">
              {list.map(t => <TeamChip key={t.team_id} team={t} navigate={navigate} showSeed />)}
              {list.length === 0 && <span className="text-xs text-text-muted italic">none</span>}
            </div>
          </div>
        ))}
      </div>
    </Widget>
  )
}

// ─── W2: DK Futures Value Map ─────────────────────────────────────

function FuturesValueMap({ teams, navigate }) {
  const data = teams
    .filter(t => t.dk_title_prob != null && t.consensus_pct != null)
    .map(t => ({
      name: t.name, seed: t.seed, region: t.region, team_id: t.team_id,
      x: t.dk_title_prob * 100, y: t.consensus_pct,
    }))

  return (
    <Widget title="DK Futures Value Map" subtitle="Above diagonal = model overvalues vs market. Below = market overvalues.">
      <ResponsiveContainer width="100%" height={280}>
        <ScatterChart margin={{ top: 10, right: 10, bottom: 20, left: 10 }}
          onClick={(e) => e?.activePayload?.[0] && navigate(`/teams/${e.activePayload[0].payload.team_id}`)}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="x" name="DK Title Prob" type="number" domain={[0, 'auto']}
            label={{ value: 'DK Title Prob %', position: 'bottom', offset: 5, style: { fill: '#a3a3a3', fontSize: 10 } }} />
          <YAxis dataKey="y" name="Consensus" type="number" domain={[0, 100]}
            label={{ value: 'Consensus %', angle: -90, position: 'left', offset: -5, style: { fill: '#a3a3a3', fontSize: 10 } }} />
          <ReferenceLine segment={[{ x: 0, y: 0 }, { x: 25, y: 100 }]} stroke="#555" strokeDasharray="5 5" />
          <Tooltip content={({ payload }) => {
            if (!payload?.[0]) return null
            const d = payload[0].payload
            return (
              <div className="bg-surface-raised border border-border rounded-md px-3 py-2 text-xs">
                <p className="font-medium text-text-primary">{d.name} ({d.seed})</p>
                <p className="text-text-secondary">DK Title: {fmt(d.x)}%</p>
                <p className="text-text-secondary">Consensus: {fmt(d.y)}%</p>
              </div>
            )
          }} />
          <Scatter data={data} cursor="pointer">
            {data.map((d, i) => <Cell key={i} fill={REGION_COLORS[d.region] || '#888'} fillOpacity={0.85} r={d.seed <= 4 ? 7 : 4} />)}
          </Scatter>
        </ScatterChart>
      </ResponsiveContainer>
    </Widget>
  )
}

// ─── W3: Injury Impact Panel ──────────────────────────────────────

function InjuryPanel({ teams, navigate }) {
  const injured = teams.filter(t => t.injured && t.injury_detail?.length > 0)
    .sort((a, b) => (a.seed - b.seed) || (b.title_score || 0) - (a.title_score || 0))

  return (
    <Widget title="Injury Impact" subtitle={`${injured.length} teams with injuries`}>
      <div className="space-y-2 max-h-[260px] overflow-y-auto">
        {injured.map(t => (
          <div key={t.team_id} onClick={() => navigate(`/teams/${t.team_id}`)}
            className="flex items-start gap-3 p-2 rounded hover:bg-surface-hover cursor-pointer border border-fail/10">
            <div className="shrink-0">
              <span className="font-mono text-xs px-1.5 py-0.5 rounded" style={{ backgroundColor: (REGION_COLORS[t.region]) + '25', color: REGION_COLORS[t.region] }}>
                {t.seed}
              </span>
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-xs font-medium text-text-primary">{t.name}</p>
              {t.injury_detail.map((inj, i) => {
                const [player, status] = Object.entries(inj)[0]
                return <p key={i} className="text-xs text-fail truncate">{player}: {status.replace(/_/g, ' ')}</p>
              })}
            </div>
            <div className="text-right shrink-0">
              <p className="text-xs text-text-muted">Title: {t.title_score != null ? fmt(t.title_score, 3) : '—'}</p>
              <p className="text-xs text-text-muted">Frag: {t.fragility != null ? fmt(t.fragility, 3) : '—'}</p>
            </div>
          </div>
        ))}
        {injured.length === 0 && <p className="text-xs text-text-muted italic">No injury data available</p>}
      </div>
    </Widget>
  )
}

// ─── W4: Upset Probability Matrix ─────────────────────────────────

function UpsetMatrix({ matchups, teamById, navigate }) {
  const [sortBy, setSortBy] = useState('upset')
  const [expanded, setExpanded] = useState(null)

  const enriched = useMemo(() => {
    return matchups.filter(m => !m.tbd).map(m => {
      const higher = teamById[m.higher_seed_team]
      const lower = teamById[m.lower_seed_team]
      const winProb = higher?.r1_win_prob
      const upsetProb = winProb != null ? 1 - winProb : null
      return { ...m, higher, lower, winProb, upsetProb }
    }).sort((a, b) => {
      if (sortBy === 'upset') return (b.upsetProb || 0) - (a.upsetProb || 0)
      if (sortBy === 'spread') return (Math.abs(a.spread) || 999) - (Math.abs(b.spread) || 999)
      return (a.higher?.seed || 0) - (b.higher?.seed || 0)
    })
  }, [matchups, teamById, sortBy])

  function probColor(p) {
    if (p == null) return '#555'
    if (p >= 0.35) return '#ef4444'
    if (p >= 0.25) return '#f59e0b'
    return '#22c55e'
  }

  return (
    <Widget title="Upset Probability Matrix" subtitle="R1 matchups ranked by upset likelihood. Click to expand." className="col-span-2">
      <div className="flex gap-1 mb-3">
        {[['upset', 'By Upset %'], ['spread', 'By Spread'], ['seed', 'By Seed']].map(([k, v]) => (
          <button key={k} onClick={() => setSortBy(k)}
            className={`px-2 py-0.5 text-xs rounded ${sortBy === k ? 'bg-accent/20 text-accent border border-accent/30' : 'text-text-muted border border-transparent'}`}>
            {v}
          </button>
        ))}
      </div>
      <div className="space-y-1 max-h-[500px] overflow-y-auto">
        {enriched.map((m, i) => (
          <div key={i}>
            <div className="flex items-center gap-2 px-2 py-1.5 rounded hover:bg-surface-hover cursor-pointer text-xs"
              onClick={() => setExpanded(expanded === i ? null : i)}>
              <span className="w-2 h-2 rounded-full shrink-0" style={{ backgroundColor: probColor(m.upsetProb) }} />
              <span className="font-mono w-8 text-text-muted">{m.higher?.seed}v{m.lower?.seed}</span>
              <span className="font-medium text-text-primary w-28 truncate">{m.higher?.name}</span>
              <span className="text-text-muted">vs</span>
              <span className="font-medium text-text-primary w-28 truncate">{m.lower?.name}</span>
              <span className="font-mono text-text-muted w-12 text-right">{m.spread != null ? (m.spread > 0 ? '+' : '') + fmt(m.spread) : '—'}</span>
              <span className="font-mono w-16 text-right" style={{ color: probColor(m.upsetProb) }}>
                {m.upsetProb != null ? (m.upsetProb * 100).toFixed(0) + '% upset' : '—'}
              </span>
              <span className="text-text-muted ml-auto">{expanded === i ? '▾' : '▸'}</span>
            </div>
            {expanded === i && m.higher && m.lower && (
              <div className="ml-6 mr-2 mb-2 p-3 bg-surface rounded border border-border-subtle grid grid-cols-3 gap-x-4 gap-y-1 text-xs">
                <span className="text-text-muted">Metric</span>
                <span className="text-text-muted text-center cursor-pointer hover:text-accent" onClick={() => navigate(`/teams/${m.higher.team_id}`)}>{m.higher.name}</span>
                <span className="text-text-muted text-center cursor-pointer hover:text-accent" onClick={() => navigate(`/teams/${m.lower.team_id}`)}>{m.lower.name}</span>
                {[
                  ['Consensus', 'consensus_pct', '%'],
                  ['Adj Margin', 'adj_margin', ''],
                  ['Balance', 'balance', ''],
                  ['eFG Off', 'efg_o', '%'],
                  ['eFG Def', 'efg_d', '%'],
                  ['Volatility', 'volatility', ''],
                  ['Barthag', 'barthag', ''],
                ].map(([label, key, suffix]) => {
                  const hv = m.higher[key], lv = m.lower[key]
                  const hBetter = key === 'efg_d' || key === 'volatility' ? hv < lv : hv > lv
                  return [
                    <span key={label} className="text-text-secondary">{label}</span>,
                    <span key={`h-${label}`} className={`font-mono text-center ${hBetter ? 'text-pass' : 'text-text-primary'}`}>{hv != null ? fmt(hv, 2) + suffix : '—'}</span>,
                    <span key={`l-${label}`} className={`font-mono text-center ${!hBetter ? 'text-pass' : 'text-text-primary'}`}>{lv != null ? fmt(lv, 2) + suffix : '—'}</span>,
                  ]
                }).flat()}
              </div>
            )}
          </div>
        ))}
      </div>
    </Widget>
  )
}

// ─── W5: Spread Distribution ──────────────────────────────────────

function SpreadDistribution({ matchups }) {
  const spreads = matchups.filter(m => m.spread != null && !m.tbd).map(m => Math.abs(m.spread))
  const bins = [0, 3, 6, 10, 15, 20, 25, 35]
  const histogram = bins.slice(0, -1).map((lo, i) => {
    const hi = bins[i + 1]
    const count = spreads.filter(s => s >= lo && s < hi).length
    return { range: `${lo}-${hi}`, count, lo, hi }
  })

  return (
    <Widget title="Spread Distribution" subtitle="Absolute spreads in R1 matchups">
      <ResponsiveContainer width="100%" height={180}>
        <BarChart data={histogram} margin={{ top: 5, right: 5, bottom: 5, left: 5 }}>
          <XAxis dataKey="range" tick={{ fontSize: 10, fill: '#a3a3a3' }} />
          <YAxis tick={{ fontSize: 10 }} width={20} />
          <Tooltip content={({ payload }) => {
            if (!payload?.[0]) return null
            const d = payload[0].payload
            return <div className="bg-surface-raised border border-border rounded px-2 py-1 text-xs">{d.count} games with spread {d.range}</div>
          }} />
          <Bar dataKey="count" fill="#3b82f6" fillOpacity={0.6} radius={[2, 2, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </Widget>
  )
}

// ─── W6: Market vs Model Disagreements ────────────────────────────

function MarketModelDisagreements({ matchups, teamById, navigate }) {
  function spreadToProb(spread) {
    if (spread == null) return null
    const abs = Math.abs(spread)
    const p = 0.5 + abs * 0.03
    return Math.min(0.99, p)
  }

  const rows = matchups.filter(m => !m.tbd && m.spread != null).map(m => {
    const higher = teamById[m.higher_seed_team]
    const modelProb = higher?.r1_win_prob
    const impliedProb = spreadToProb(m.spread)
    const delta = modelProb != null && impliedProb != null ? modelProb - impliedProb : null
    return { ...m, higher, lower: teamById[m.lower_seed_team], modelProb, impliedProb, delta }
  }).filter(r => r.delta != null).sort((a, b) => Math.abs(b.delta) - Math.abs(a.delta)).slice(0, 10)

  return (
    <Widget title="Market vs Model Disagreements" subtitle="Largest gaps between model win prob and spread-implied prob">
      <div className="space-y-1">
        <div className="flex text-xs text-text-muted px-1 gap-2">
          <span className="w-40">Matchup</span>
          <span className="w-14 text-right">Spread</span>
          <span className="w-16 text-right">Model</span>
          <span className="w-16 text-right">Implied</span>
          <span className="w-14 text-right">Delta</span>
        </div>
        {rows.map((r, i) => (
          <div key={i} className="flex items-center text-xs px-1 py-1 gap-2 rounded hover:bg-surface-hover cursor-pointer"
            onClick={() => navigate(`/teams/${r.higher?.team_id}`)}>
            <span className="w-40 truncate text-text-primary">{r.higher?.name} vs {r.lower?.name}</span>
            <span className="w-14 text-right font-mono text-text-muted">{r.spread > 0 ? '+' : ''}{fmt(r.spread)}</span>
            <span className="w-16 text-right font-mono text-text-primary">{(r.modelProb * 100).toFixed(0)}%</span>
            <span className="w-16 text-right font-mono text-text-muted">{(r.impliedProb * 100).toFixed(0)}%</span>
            <span className={`w-14 text-right font-mono ${r.delta > 0 ? 'text-pass' : 'text-fail'}`}>
              {r.delta > 0 ? '+' : ''}{(r.delta * 100).toFixed(0)}%
            </span>
          </div>
        ))}
      </div>
    </Widget>
  )
}

// ─── W7: Conference Power Rankings ────────────────────────────────

function ConferencePower({ teams, navigate }) {
  const byConf = useMemo(() => {
    const map = {}
    for (const t of teams) {
      if (!map[t.conf]) map[t.conf] = []
      map[t.conf].push(t)
    }
    return Object.entries(map).map(([conf, list]) => ({
      conf,
      count: list.length,
      avgConsensus: list.reduce((s, t) => s + (t.consensus_pct || 0), 0) / list.length,
      avgMargin: list.reduce((s, t) => s + (t.adj_margin || 0), 0) / list.length,
      topTeam: list.sort((a, b) => (b.consensus_pct || 0) - (a.consensus_pct || 0))[0],
    })).sort((a, b) => b.avgConsensus - a.avgConsensus)
  }, [teams])

  return (
    <Widget title="Conference Power Rankings" subtitle="Avg consensus across tournament teams per conference">
      <ResponsiveContainer width="100%" height={Math.max(200, byConf.length * 24)}>
        <BarChart data={byConf} layout="vertical" margin={{ top: 0, right: 10, bottom: 0, left: 60 }}>
          <CartesianGrid strokeDasharray="3 3" horizontal={false} />
          <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 10 }} />
          <YAxis type="category" dataKey="conf" width={55} tick={{ fontSize: 10, fill: '#a3a3a3' }} />
          <Tooltip content={({ payload }) => {
            if (!payload?.[0]) return null
            const d = payload[0].payload
            return (
              <div className="bg-surface-raised border border-border rounded-md px-3 py-2 text-xs">
                <p className="font-medium text-text-primary">{d.conf} ({d.count} teams)</p>
                <p className="text-text-secondary">Avg Consensus: {fmt(d.avgConsensus)}%</p>
                <p className="text-text-secondary">Avg Margin: {fmt(d.avgMargin)}</p>
                <p className="text-text-secondary">Top: {d.topTeam?.name}</p>
              </div>
            )
          }} />
          <Bar dataKey="avgConsensus" fill="#3b82f6" fillOpacity={0.6} radius={[0, 3, 3, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </Widget>
  )
}

// ─── W8: Style Clustering Scatter ─────────────────────────────────

function StyleClustering({ teams, navigate }) {
  const data = teams
    .filter(t => t.tempo != null && t.three_pa_rate != null)
    .map(t => ({ name: t.name, seed: t.seed, region: t.region, team_id: t.team_id, x: t.tempo, y: t.three_pa_rate, paint: t.paint_pct }))

  const avgTempo = data.reduce((s, d) => s + d.x, 0) / data.length
  const avg3PA = data.reduce((s, d) => s + d.y, 0) / data.length

  return (
    <Widget title="Style Clustering" subtitle="Tempo vs 3PA Rate — dot size by paint %">
      <ResponsiveContainer width="100%" height={300}>
        <ScatterChart margin={{ top: 10, right: 10, bottom: 20, left: 10 }}
          onClick={(e) => e?.activePayload?.[0] && navigate(`/teams/${e.activePayload[0].payload.team_id}`)}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="x" name="Tempo" type="number" domain={['auto', 'auto']}
            label={{ value: 'Tempo (Poss/G)', position: 'bottom', offset: 5, style: { fill: '#a3a3a3', fontSize: 10 } }} />
          <YAxis dataKey="y" name="3PA Rate" type="number" domain={['auto', 'auto']}
            label={{ value: '3PA Rate %', angle: -90, position: 'left', offset: -5, style: { fill: '#a3a3a3', fontSize: 10 } }} />
          <ReferenceLine x={avgTempo} stroke="#555" strokeDasharray="3 3" />
          <ReferenceLine y={avg3PA} stroke="#555" strokeDasharray="3 3" />
          <Tooltip content={({ payload }) => {
            if (!payload?.[0]) return null
            const d = payload[0].payload
            return (
              <div className="bg-surface-raised border border-border rounded-md px-3 py-2 text-xs">
                <p className="font-medium text-text-primary">{d.name} ({d.seed})</p>
                <p className="text-text-secondary">Tempo: {fmt(d.x)}</p>
                <p className="text-text-secondary">3PA Rate: {fmt(d.y)}%</p>
                <p className="text-text-secondary">Paint %: {fmt(d.paint)}%</p>
              </div>
            )
          }} />
          <Scatter data={data} cursor="pointer">
            {data.map((d, i) => <Cell key={i} fill={REGION_COLORS[d.region] || '#888'} fillOpacity={0.8} r={Math.max(3, (d.paint || 30) / 8)} />)}
          </Scatter>
        </ScatterChart>
      </ResponsiveContainer>
      <div className="flex justify-between text-xs text-text-muted mt-1 px-2">
        <span>← Paint Bullies</span>
        <span>Pace & Space →</span>
      </div>
    </Widget>
  )
}

// ─── W9: Seed Performance Matrix (Heatmap) ────────────────────────

function SeedMatrix({ teams, navigate }) {
  const regions = ['East', 'West', 'South', 'Midwest']
  const seeds = Array.from({ length: 16 }, (_, i) => i + 1)

  function findTeam(region, seed) {
    return teams.find(t => t.region === region && t.seed === seed && !t.play_in)
      || teams.find(t => t.region === region && t.seed === seed)
  }

  function heatColor(pct) {
    if (pct == null) return 'transparent'
    if (pct >= 90) return 'rgba(34, 197, 94, 0.5)'
    if (pct >= 75) return 'rgba(34, 197, 94, 0.3)'
    if (pct >= 55) return 'rgba(59, 130, 246, 0.25)'
    if (pct >= 35) return 'rgba(245, 158, 11, 0.2)'
    return 'rgba(239, 68, 68, 0.15)'
  }

  return (
    <Widget title="Seed Performance Matrix" subtitle="Consensus % heatmap — hover for details, click to navigate" className="col-span-full">
      <div className="overflow-x-auto">
        <table className="w-full text-xs">
          <thead>
            <tr>
              <th className="text-left py-1 px-2 text-text-muted font-medium w-10">Seed</th>
              {regions.map(r => (
                <th key={r} className="py-1 px-2 text-center font-medium" style={{ color: REGION_COLORS[r] }}>{r}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {seeds.map(seed => (
              <tr key={seed}>
                <td className="py-1 px-2 font-mono text-text-muted">{seed}</td>
                {regions.map(region => {
                  const t = findTeam(region, seed)
                  return (
                    <td key={region} className="py-1 px-2 text-center cursor-pointer hover:brightness-125 transition-all"
                      style={{ backgroundColor: heatColor(t?.consensus_pct) }}
                      onClick={() => t && navigate(`/teams/${t.team_id}`)}>
                      <div className="font-medium text-text-primary truncate">{t?.name || '—'}</div>
                      <div className="font-mono text-text-muted">{t?.consensus_pct != null ? fmt(t.consensus_pct) + '%' : ''}</div>
                    </td>
                  )
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Widget>
  )
}

// ─── W10: Fragility Watchlist ─────────────────────────────────────

function FragilityWatchlist({ teams, navigate }) {
  const fragile = teams
    .filter(t => t.seed <= 6 && t.fragility != null)
    .sort((a, b) => b.fragility - a.fragility)
    .slice(0, 8)

  return (
    <Widget title="Fragility Watchlist" subtitle="Seeds 1-6 most vulnerable to upset">
      <div className="space-y-2">
        {fragile.map(t => {
          const maxFrag = fragile[0]?.fragility || 1
          return (
            <div key={t.team_id} className="flex items-center gap-2 cursor-pointer hover:bg-surface-hover rounded px-1 py-1"
              onClick={() => navigate(`/teams/${t.team_id}`)}>
              <span className="font-mono text-xs w-5 text-text-muted">{t.seed}</span>
              <span className="text-xs font-medium text-text-primary w-28 truncate">{t.name}</span>
              <div className="flex-1 h-3 bg-border rounded-full overflow-hidden relative">
                <div className="h-full rounded-full bg-fail/40" style={{ width: `${(t.volatility || 0) / maxFrag * 100}%` }} />
                <div className="h-full rounded-full bg-fail/70 absolute top-0 left-0" style={{ width: `${t.fragility / maxFrag * 100}%`, mixBlendMode: 'screen' }} />
              </div>
              <span className="font-mono text-xs text-fail w-12 text-right">{fmt(t.fragility, 3)}</span>
            </div>
          )
        })}
      </div>
    </Widget>
  )
}

// ─── W11: Underseeded / Overseeded ────────────────────────────────

function SeedGaps({ teams, navigate }) {
  const under = [...teams].filter(t => t.s_diff != null && t.s_diff > 0).sort((a, b) => b.s_diff - a.s_diff).slice(0, 8)
  const over = [...teams].filter(t => t.s_diff != null && t.s_diff < 0).sort((a, b) => a.s_diff - b.s_diff).slice(0, 8)

  function List({ items, color, label }) {
    return (
      <div>
        <p className="text-xs font-medium mb-2" style={{ color }}>{label}</p>
        <div className="space-y-1">
          {items.map(t => (
            <div key={t.team_id} className="flex items-center gap-2 text-xs cursor-pointer hover:bg-surface-hover rounded px-1 py-0.5"
              onClick={() => navigate(`/teams/${t.team_id}`)}>
              <span className="font-mono w-5 text-text-muted">{t.seed}</span>
              <span className="text-text-primary flex-1 truncate">{t.name}</span>
              <span className="font-mono" style={{ color }}>{t.s_diff > 0 ? '+' : ''}{t.s_diff}</span>
              <span className="font-mono text-text-muted w-12 text-right">{fmt(t.consensus_pct)}%</span>
            </div>
          ))}
        </div>
      </div>
    )
  }

  return (
    <Widget title="Seed Gaps" subtitle="S-Curve diff: model vs committee seeding">
      <div className="grid grid-cols-2 gap-4">
        <List items={under} color="#22c55e" label="Underseeded (value)" />
        <List items={over} color="#ef4444" label="Overseeded (risk)" />
      </div>
    </Widget>
  )
}

// ─── W12: Volatility Risk Bubble ──────────────────────────────────

function VolatilityBubble({ teams, navigate }) {
  const data = teams
    .filter(t => t.volatility != null)
    .map(t => ({ name: t.name, seed: t.seed, region: t.region, team_id: t.team_id, x: t.seed, y: t.volatility, margin: t.adj_margin }))

  return (
    <Widget title="Volatility Risk Map" subtitle="High volatility + low seed = danger zone">
      <ResponsiveContainer width="100%" height={260}>
        <ScatterChart margin={{ top: 10, right: 10, bottom: 20, left: 10 }}
          onClick={(e) => e?.activePayload?.[0] && navigate(`/teams/${e.activePayload[0].payload.team_id}`)}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="x" name="Seed" type="number" domain={[0, 17]}
            label={{ value: 'Seed', position: 'bottom', offset: 5, style: { fill: '#a3a3a3', fontSize: 10 } }} />
          <YAxis dataKey="y" name="Volatility" type="number" domain={[0, 'auto']}
            label={{ value: 'Volatility', angle: -90, position: 'left', offset: -5, style: { fill: '#a3a3a3', fontSize: 10 } }} />
          <Tooltip content={({ payload }) => {
            if (!payload?.[0]) return null
            const d = payload[0].payload
            return (
              <div className="bg-surface-raised border border-border rounded-md px-3 py-2 text-xs">
                <p className="font-medium text-text-primary">{d.name} ({d.seed})</p>
                <p className="text-text-secondary">Volatility: {fmt(d.y, 3)}</p>
                <p className="text-text-secondary">Margin: {fmt(d.margin)}</p>
              </div>
            )
          }} />
          <Scatter data={data} cursor="pointer">
            {data.map((d, i) => <Cell key={i} fill={REGION_COLORS[d.region] || '#888'} fillOpacity={0.75} r={Math.max(3, Math.min(10, (d.margin || 0) / 4))} />)}
          </Scatter>
        </ScatterChart>
      </ResponsiveContainer>
    </Widget>
  )
}

// ─── W13: Four Factors Leaderboard ────────────────────────────────

function FourFactorsLeaderboard({ teams, navigate }) {
  const tabs = [
    { key: 'efg_o', label: 'eFG% Off', higher: true },
    { key: 'efg_d', label: 'eFG% Def', higher: false },
    { key: 'ball_sec', label: 'Ball Security', higher: true },
    { key: 'force_to', label: 'Force TO', higher: true },
    { key: 'orb', label: 'ORB Rate', higher: true },
    { key: 'def_reb', label: 'Def Rebounding', higher: true },
    { key: 'ftr', label: 'FT Rate Off', higher: true },
    { key: 'foul_avoid', label: 'Foul Avoidance', higher: true },
  ]
  const [activeTab, setActiveTab] = useState(0)
  const tab = tabs[activeTab]

  const sorted = useMemo(() => {
    return [...teams].filter(t => t[tab.key] != null)
      .sort((a, b) => tab.higher ? b[tab.key] - a[tab.key] : a[tab.key] - b[tab.key])
  }, [teams, tab])

  const top = sorted.slice(0, 12)
  const bottom = sorted.slice(-5).reverse()

  return (
    <Widget title="Four Factors Leaderboard" subtitle="Top 12 and bottom 5 in each factor" className="col-span-2">
      <div className="flex gap-1 mb-3 flex-wrap">
        {tabs.map((t, i) => (
          <button key={t.key} onClick={() => setActiveTab(i)}
            className={`px-2 py-0.5 text-xs rounded ${activeTab === i ? 'bg-accent/20 text-accent border border-accent/30' : 'text-text-muted border border-transparent'}`}>
            {t.label}
          </button>
        ))}
      </div>
      <div className="grid grid-cols-2 gap-4">
        <div>
          <p className="text-xs text-pass mb-1 font-medium">Best</p>
          {top.map((t, i) => (
            <div key={t.team_id} className="flex items-center gap-2 text-xs py-0.5 cursor-pointer hover:bg-surface-hover rounded px-1"
              onClick={() => navigate(`/teams/${t.team_id}`)}>
              <span className="font-mono w-5 text-text-muted">{i + 1}</span>
              <span className="w-3 h-3 rounded-full shrink-0" style={{ backgroundColor: REGION_COLORS[t.region] }} />
              <span className="text-text-primary flex-1 truncate">{t.name}</span>
              <span className="font-mono text-pass">{fmt(t[tab.key], 3)}</span>
            </div>
          ))}
        </div>
        <div>
          <p className="text-xs text-fail mb-1 font-medium">Worst</p>
          {bottom.map((t, i) => (
            <div key={t.team_id} className="flex items-center gap-2 text-xs py-0.5 cursor-pointer hover:bg-surface-hover rounded px-1"
              onClick={() => navigate(`/teams/${t.team_id}`)}>
              <span className="font-mono w-5 text-text-muted">{sorted.length - 4 + i}</span>
              <span className="w-3 h-3 rounded-full shrink-0" style={{ backgroundColor: REGION_COLORS[t.region] }} />
              <span className="text-text-primary flex-1 truncate">{t.name}</span>
              <span className="font-mono text-fail">{fmt(t[tab.key], 3)}</span>
            </div>
          ))}
        </div>
      </div>
    </Widget>
  )
}

// ─── W14: Balance Spectrum ────────────────────────────────────────

function BalanceSpectrum({ teams, navigate }) {
  const sorted = [...teams]
    .filter(t => t.adj_oe != null && t.adj_de != null)
    .sort((a, b) => (b.balance || 0) - (a.balance || 0))
    .slice(0, 20)
    .map(t => {
      const offPct = t.adj_oe ? Math.min(100, (t.adj_oe - 95) * 2.5) : 0
      const defPct = t.adj_de ? Math.min(100, (120 - t.adj_de) * 3) : 0
      return { name: t.name, team_id: t.team_id, region: t.region, seed: t.seed, offPct, defPct, balance: t.balance }
    })

  return (
    <Widget title="Balance Spectrum" subtitle="Top 20 teams — offense (right) vs defense (left)">
      <div className="space-y-1">
        {sorted.map(t => (
          <div key={t.team_id} className="flex items-center gap-2 text-xs cursor-pointer hover:bg-surface-hover rounded px-1 py-0.5"
            onClick={() => navigate(`/teams/${t.team_id}`)}>
            <span className="w-28 truncate text-text-primary font-medium text-right">{t.name}</span>
            <span className="font-mono text-text-muted w-8 text-right">{fmt(t.balance, 2)}</span>
            <div className="flex-1 flex items-center gap-0.5">
              <div className="w-1/2 flex justify-end">
                <div className="h-2 bg-pass/50 rounded-l" style={{ width: `${t.defPct}%` }} />
              </div>
              <div className="w-px h-3 bg-text-muted shrink-0" />
              <div className="w-1/2">
                <div className="h-2 bg-accent/50 rounded-r" style={{ width: `${t.offPct}%` }} />
              </div>
            </div>
          </div>
        ))}
        <div className="flex justify-between text-xs text-text-muted px-1 mt-1">
          <span>← Defense</span>
          <span>Offense →</span>
        </div>
      </div>
    </Widget>
  )
}

// ─── W15: Barthag vs SOS ──────────────────────────────────────────

function BarthagSOS({ teams, navigate }) {
  const data = teams
    .filter(t => t.barthag != null && t.sos != null)
    .map(t => ({ name: t.name, seed: t.seed, region: t.region, team_id: t.team_id, x: t.sos, y: t.barthag }))

  return (
    <Widget title="Barthag vs Strength of Schedule" subtitle="Top-right = elite team, tough schedule">
      <ResponsiveContainer width="100%" height={280}>
        <ScatterChart margin={{ top: 10, right: 10, bottom: 20, left: 10 }}
          onClick={(e) => e?.activePayload?.[0] && navigate(`/teams/${e.activePayload[0].payload.team_id}`)}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="x" name="SOS" type="number" domain={['auto', 'auto']}
            label={{ value: 'Strength of Schedule', position: 'bottom', offset: 5, style: { fill: '#a3a3a3', fontSize: 10 } }} />
          <YAxis dataKey="y" name="Barthag" type="number" domain={['auto', 'auto']}
            label={{ value: 'Barthag', angle: -90, position: 'left', offset: -5, style: { fill: '#a3a3a3', fontSize: 10 } }} />
          <Tooltip content={({ payload }) => {
            if (!payload?.[0]) return null
            const d = payload[0].payload
            return (
              <div className="bg-surface-raised border border-border rounded-md px-3 py-2 text-xs">
                <p className="font-medium text-text-primary">{d.name} ({d.seed})</p>
                <p className="text-text-secondary">Barthag: {fmt(d.y, 3)}</p>
                <p className="text-text-secondary">SOS: {fmt(d.x, 3)}</p>
              </div>
            )
          }} />
          <Scatter data={data} cursor="pointer">
            {data.map((d, i) => <Cell key={i} fill={REGION_COLORS[d.region] || '#888'} fillOpacity={0.8} r={d.seed <= 4 ? 6 : 4} />)}
          </Scatter>
        </ScatterChart>
      </ResponsiveContainer>
    </Widget>
  )
}

// ─── W16: Head-to-Head Comparator ─────────────────────────────────

function HeadToHead({ teams, navigate }) {
  const [teamA, setTeamA] = useState(null)
  const [teamB, setTeamB] = useState(null)

  const sorted = useMemo(() => [...teams].sort((a, b) => a.seed - b.seed || a.name.localeCompare(b.name)), [teams])

  const a = teamA ? teams.find(t => t.team_id === teamA) : null
  const b = teamB ? teams.find(t => t.team_id === teamB) : null

  const radarFields = [
    { axis: 'Consensus', key: 'consensus_pct', max: 100 },
    { axis: 'Offense', key: 'adj_oe', transform: v => Math.min(100, (v - 95) * 2.5) },
    { axis: 'Defense', key: 'adj_de', transform: v => Math.min(100, (120 - v) * 3) },
    { axis: 'Balance', key: 'balance', transform: v => v * 100 },
    { axis: 'Experience', key: 'exp_idx', transform: v => (v - 1) * 25 },
    { axis: 'Stability', key: 'volatility', transform: v => (1 - v) * 100 },
  ]

  const radarData = radarFields.map(f => {
    const getVal = (t) => {
      if (!t || t[f.key] == null) return 0
      return f.transform ? f.transform(t[f.key]) : t[f.key]
    }
    return { axis: f.axis, teamA: getVal(a), teamB: getVal(b) }
  })

  const compareFields = [
    ['Consensus %', 'consensus_pct', true],
    ['Adj Off Eff', 'adj_oe', true],
    ['Adj Def Eff', 'adj_de', false],
    ['Eff Margin', 'adj_margin', true],
    ['Balance', 'balance', true],
    ['R1 Win Prob', 'r1_win_prob', true],
    ['Market Power', 'mkt_power', true],
    ['Title Score', 'title_score', true],
    ['Deep Run', 'deep_run', true],
    ['Volatility', 'volatility', false],
    ['eFG Off', 'efg_o', true],
    ['eFG Def', 'efg_d', false],
    ['Ball Security', 'ball_sec', true],
    ['Barthag', 'barthag', true],
    ['SOS', 'sos', true],
    ['DK Title %', 'dk_title_prob', true],
  ]

  return (
    <Widget title="Head-to-Head Comparator" subtitle="Select two teams to compare" className="col-span-full">
      <div className="flex gap-4 mb-4">
        <select value={teamA || ''} onChange={e => setTeamA(e.target.value || null)}
          className="bg-surface border border-border rounded px-3 py-1.5 text-sm text-text-primary outline-none focus:border-accent flex-1">
          <option value="">Select Team A...</option>
          {sorted.map(t => <option key={t.team_id} value={t.team_id}>{t.seed} {t.name} ({t.conf})</option>)}
        </select>
        <span className="text-text-muted self-center text-sm">vs</span>
        <select value={teamB || ''} onChange={e => setTeamB(e.target.value || null)}
          className="bg-surface border border-border rounded px-3 py-1.5 text-sm text-text-primary outline-none focus:border-accent flex-1">
          <option value="">Select Team B...</option>
          {sorted.map(t => <option key={t.team_id} value={t.team_id}>{t.seed} {t.name} ({t.conf})</option>)}
        </select>
      </div>
      {a && b && (
        <div className="grid grid-cols-2 gap-6">
          <div>
            <ResponsiveContainer width="100%" height={280}>
              <RadarChart data={radarData} cx="50%" cy="50%" outerRadius="70%">
                <PolarGrid stroke="#262626" />
                <PolarAngleAxis dataKey="axis" tick={{ fill: '#a3a3a3', fontSize: 10 }} />
                <Radar name={a.name} dataKey="teamA" stroke={REGION_COLORS[a.region]} fill={REGION_COLORS[a.region]} fillOpacity={0.15} strokeWidth={2} />
                <Radar name={b.name} dataKey="teamB" stroke={REGION_COLORS[b.region]} fill={REGION_COLORS[b.region]} fillOpacity={0.15} strokeWidth={2} />
              </RadarChart>
            </ResponsiveContainer>
            <div className="flex justify-center gap-6 text-xs">
              <span className="flex items-center gap-1.5">
                <span className="w-3 h-0.5 rounded" style={{ backgroundColor: REGION_COLORS[a.region] }} />
                <span className="cursor-pointer hover:text-accent" onClick={() => navigate(`/teams/${a.team_id}`)}>{a.name}</span>
              </span>
              <span className="flex items-center gap-1.5">
                <span className="w-3 h-0.5 rounded" style={{ backgroundColor: REGION_COLORS[b.region] }} />
                <span className="cursor-pointer hover:text-accent" onClick={() => navigate(`/teams/${b.team_id}`)}>{b.name}</span>
              </span>
            </div>
          </div>
          <div className="space-y-0.5">
            <div className="grid grid-cols-3 gap-1 text-xs text-text-muted mb-1 px-1">
              <span>Metric</span>
              <span className="text-center cursor-pointer hover:text-accent" onClick={() => navigate(`/teams/${a.team_id}`)}>{a.name}</span>
              <span className="text-center cursor-pointer hover:text-accent" onClick={() => navigate(`/teams/${b.team_id}`)}>{b.name}</span>
            </div>
            {compareFields.map(([label, key, higherBetter]) => {
              const av = a[key], bv = b[key]
              const aWins = av != null && bv != null && (higherBetter ? av > bv : av < bv)
              const bWins = av != null && bv != null && (higherBetter ? bv > av : bv < av)
              return (
                <div key={key} className="grid grid-cols-3 gap-1 text-xs py-0.5 px-1 rounded hover:bg-surface-hover">
                  <span className="text-text-secondary">{label}</span>
                  <span className={`font-mono text-center ${aWins ? 'text-pass font-medium' : 'text-text-primary'}`}>
                    {av != null ? fmt(av, key === 'dk_title_prob' || key === 'r1_win_prob' ? 3 : 2) : '—'}
                  </span>
                  <span className={`font-mono text-center ${bWins ? 'text-pass font-medium' : 'text-text-primary'}`}>
                    {bv != null ? fmt(bv, key === 'dk_title_prob' || key === 'r1_win_prob' ? 3 : 2) : '—'}
                  </span>
                </div>
              )
            })}
          </div>
        </div>
      )}
      {(!a || !b) && <p className="text-xs text-text-muted text-center py-8">Select two teams above to begin comparison</p>}
    </Widget>
  )
}

// ─── Page Component ───────────────────────────────────────────────

export default function AdvancedAnalytics() {
  const { data } = useData()
  const navigate = useNavigate()
  if (!data) return null

  const { teams, matchups, teamById } = data

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-xl font-semibold">Advanced Analytics</h2>
        <p className="text-sm text-text-muted mt-0.5">Deep-dive matchup analysis, risk detection, and team comparisons</p>
      </div>

      {/* Section 1: Title & Tournament Outlook */}
      <Section title="Title & Tournament Outlook" subtitle="Who can win it all, where the market sees value, and who's banged up">
        <div className="grid grid-cols-3 gap-4">
          <TierList teams={teams} navigate={navigate} />
          <FuturesValueMap teams={teams} navigate={navigate} />
          <InjuryPanel teams={teams} navigate={navigate} />
        </div>
      </Section>

      {/* Section 2: Matchup Analysis */}
      <Section title="Round 1 Matchup Analysis" subtitle="Upset probabilities, spread analysis, and market-model disagreements">
        <div className="grid grid-cols-3 gap-4">
          <UpsetMatrix matchups={matchups} teamById={teamById} navigate={navigate} />
          <div className="space-y-4">
            <SpreadDistribution matchups={matchups} />
            <MarketModelDisagreements matchups={matchups} teamById={teamById} navigate={navigate} />
          </div>
        </div>
      </Section>

      {/* Section 3: Team Tiering & Clustering */}
      <Section title="Team Tiering & Clustering" subtitle="Conference power, playing style, and seed-level analysis">
        <div className="grid grid-cols-2 gap-4">
          <ConferencePower teams={teams} navigate={navigate} />
          <StyleClustering teams={teams} navigate={navigate} />
        </div>
        <SeedMatrix teams={teams} navigate={navigate} />
      </Section>

      {/* Section 4: Risk & Edge Detection */}
      <Section title="Risk & Edge Detection" subtitle="Fragile favorites, mispriced seeds, and volatility danger zones">
        <div className="grid grid-cols-3 gap-4">
          <FragilityWatchlist teams={teams} navigate={navigate} />
          <SeedGaps teams={teams} navigate={navigate} />
          <VolatilityBubble teams={teams} navigate={navigate} />
        </div>
      </Section>

      {/* Section 5: Efficiency Deep Dive */}
      <Section title="Efficiency Deep Dive" subtitle="Four Factors leaderboards, offensive-defensive balance, and quality metrics">
        <div className="grid grid-cols-3 gap-4">
          <FourFactorsLeaderboard teams={teams} navigate={navigate} />
          <BalanceSpectrum teams={teams} navigate={navigate} />
        </div>
        <div className="grid grid-cols-2 gap-4">
          <BarthagSOS teams={teams} navigate={navigate} />
        </div>
      </Section>

      {/* Section 6: Head-to-Head */}
      <Section title="Head-to-Head Comparator" subtitle="Pick any two teams for a detailed side-by-side breakdown">
        <HeadToHead teams={teams} navigate={navigate} />
      </Section>
    </div>
  )
}
