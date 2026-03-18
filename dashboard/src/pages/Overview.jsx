import { useData, REGION_COLORS, fmt } from '../hooks/useData'
import MetricCard from '../components/MetricCard'
import { ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar, Cell } from 'recharts'
import { useNavigate } from 'react-router-dom'

function EfficiencyScatter({ teams }) {
  const data = teams.map(t => ({
    name: t.name,
    seed: t.seed,
    region: t.region,
    x: t.adj_oe,
    y: t.adj_de,
    margin: t.adj_margin,
    team_id: t.team_id,
  })).filter(d => d.x != null && d.y != null)

  return (
    <div className="bg-surface-raised border border-border rounded-lg p-5">
      <h3 className="text-sm font-medium text-text-primary mb-1">Offensive vs Defensive Efficiency</h3>
      <p className="text-xs text-text-muted mb-4">Top-left = elite (high offense, low defense allowed)</p>
      <ResponsiveContainer width="100%" height={400}>
        <ScatterChart margin={{ top: 10, right: 20, bottom: 20, left: 10 }}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="x" name="Adj Off Eff" type="number" domain={['auto', 'auto']}
            label={{ value: 'Adj Offensive Efficiency', position: 'bottom', offset: 5, style: { fill: '#a3a3a3', fontSize: 11 } }} />
          <YAxis dataKey="y" name="Adj Def Eff" type="number" domain={['auto', 'auto']} reversed
            label={{ value: 'Adj Defensive Efficiency (lower = better)', angle: -90, position: 'left', offset: -5, style: { fill: '#a3a3a3', fontSize: 11 } }} />
          <Tooltip
            content={({ payload }) => {
              if (!payload?.[0]) return null
              const d = payload[0].payload
              return (
                <div className="bg-surface-raised border border-border rounded-md px-3 py-2 text-xs">
                  <p className="font-medium text-text-primary">{d.name} ({d.seed})</p>
                  <p className="text-text-secondary">Off: {fmt(d.x)} / Def: {fmt(d.y)}</p>
                  <p className="text-text-secondary">Margin: {fmt(d.margin)}</p>
                </div>
              )
            }}
          />
          <Scatter data={data} fill="#3b82f6">
            {data.map((d, i) => (
              <Cell key={i} fill={REGION_COLORS[d.region] || '#888'} fillOpacity={0.8} r={d.seed <= 4 ? 6 : 4} />
            ))}
          </Scatter>
        </ScatterChart>
      </ResponsiveContainer>
    </div>
  )
}

function TopTeamsBar({ teams }) {
  const navigate = useNavigate()
  const top = [...teams]
    .sort((a, b) => (b.consensus_pct || 0) - (a.consensus_pct || 0))
    .slice(0, 15)
    .map(t => ({
      name: `${t.name} (${t.seed})`,
      value: t.consensus_pct,
      region: t.region,
      team_id: t.team_id,
    }))

  return (
    <div className="bg-surface-raised border border-border rounded-lg p-5">
      <h3 className="text-sm font-medium text-text-primary mb-1">Top 15 — Predictive Consensus</h3>
      <p className="text-xs text-text-muted mb-4">Median percentile across 10 ranking systems</p>
      <ResponsiveContainer width="100%" height={420}>
        <BarChart data={top} layout="vertical" margin={{ top: 0, right: 20, bottom: 0, left: 100 }}
          onClick={(e) => e?.activePayload?.[0] && navigate(`/teams/${e.activePayload[0].payload.team_id}`)}>
          <CartesianGrid strokeDasharray="3 3" horizontal={false} />
          <XAxis type="number" domain={[0, 100]} />
          <YAxis type="category" dataKey="name" width={95} tick={{ fontSize: 11 }} />
          <Tooltip
            content={({ payload }) => {
              if (!payload?.[0]) return null
              const d = payload[0].payload
              return (
                <div className="bg-surface-raised border border-border rounded-md px-3 py-2 text-xs">
                  <p className="font-medium text-text-primary">{d.name}</p>
                  <p className="text-text-secondary">Consensus: {fmt(d.value)}%</p>
                </div>
              )
            }}
          />
          <Bar dataKey="value" radius={[0, 3, 3, 0]} cursor="pointer">
            {top.map((d, i) => (
              <Cell key={i} fill={REGION_COLORS[d.region] || '#888'} fillOpacity={0.85} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

export default function Overview() {
  const { data } = useData()
  if (!data) return null

  const teams = data.teams
  const topConsensus = [...teams].sort((a, b) => (b.consensus_pct || 0) - (a.consensus_pct || 0))[0]
  const widestMargin = [...teams].sort((a, b) => (b.adj_margin || 0) - (a.adj_margin || 0))[0]
  const mostUnderseeded = [...teams].filter(t => t.s_diff != null).sort((a, b) => b.s_diff - a.s_diff)[0]
  const mostFragile = [...teams].filter(t => t.fragility != null).sort((a, b) => (b.fragility || 0) - (a.fragility || 0))[0]

  const ts = data.meta.extracted
  const dateStr = ts ? new Date(ts).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric', hour: '2-digit', minute: '2-digit' }) : '—'

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-baseline justify-between">
        <div>
          <h2 className="text-xl font-semibold">Tournament Overview</h2>
          <p className="text-sm text-text-muted mt-0.5">2026 NCAA Men's Basketball Tournament</p>
        </div>
        <p className="text-xs text-text-muted">Extracted {dateStr}</p>
      </div>

      {/* Metric cards */}
      <div className="grid grid-cols-4 gap-4">
        <MetricCard
          label="Top Consensus"
          value={topConsensus?.name}
          sub={`${fmt(topConsensus?.consensus_pct)}% — ${topConsensus?.region} ${topConsensus?.seed}-seed`}
          accent
        />
        <MetricCard
          label="Widest Eff. Margin"
          value={`+${fmt(widestMargin?.adj_margin)}`}
          sub={`${widestMargin?.name} (${widestMargin?.adj_oe} off / ${widestMargin?.adj_de} def)`}
        />
        <MetricCard
          label="Most Underseeded"
          value={mostUnderseeded?.name}
          sub={`S-Curve diff: +${mostUnderseeded?.s_diff} (expected higher seed)`}
        />
        <MetricCard
          label="Most Fragile Favorite"
          value={mostFragile?.name}
          sub={`Fragility: ${fmt(mostFragile?.fragility, 3)} — ${mostFragile?.seed}-seed`}
        />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-2 gap-6">
        <EfficiencyScatter teams={teams} />
        <TopTeamsBar teams={teams} />
      </div>

      {/* Region summary */}
      <div className="grid grid-cols-4 gap-4">
        {['East', 'West', 'South', 'Midwest'].map(region => {
          const regionTeams = teams.filter(t => t.region === region)
          const topSeed = regionTeams.find(t => t.seed === 1)
          const avgMargin = regionTeams.reduce((s, t) => s + (t.adj_margin || 0), 0) / regionTeams.length
          return (
            <div key={region} className="bg-surface-raised border border-border rounded-lg p-4">
              <div className="flex items-center gap-2 mb-2">
                <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: REGION_COLORS[region] }} />
                <span className="text-sm font-medium">{region} Region</span>
              </div>
              <p className="text-xs text-text-secondary">1-seed: {topSeed?.name}</p>
              <p className="text-xs text-text-muted mt-0.5">Avg margin: {fmt(avgMargin)}</p>
              <p className="text-xs text-text-muted">{regionTeams.length} teams</p>
            </div>
          )
        })}
      </div>
    </div>
  )
}
