import { useState, useMemo } from 'react'
import { useData, REGION_COLORS, fmt } from '../hooks/useData'
import { ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell, BarChart, Bar } from 'recharts'
import { useNavigate } from 'react-router-dom'

const SCATTER_PRESETS = [
  { label: 'Offense vs Defense', x: 'adj_oe', y: 'adj_de', yReversed: true, xLabel: 'Adj Offensive Eff', yLabel: 'Adj Defensive Eff (lower=better)' },
  { label: 'Consensus vs Seed', x: 'seed', y: 'consensus_pct', yReversed: false, xLabel: 'Seed', yLabel: 'Predictive Consensus %' },
  { label: 'Volatility vs Consensus', x: 'consensus_pct', y: 'volatility', yReversed: false, xLabel: 'Predictive Consensus %', yLabel: 'Volatility Score' },
  { label: 'Balance vs Margin', x: 'adj_margin', y: 'balance', yReversed: false, xLabel: 'Efficiency Margin', yLabel: 'Balance Score' },
  { label: 'Experience vs Volatility', x: 'exp_idx', y: 'volatility', yReversed: false, xLabel: 'Experience Index', yLabel: 'Volatility Score' },
  { label: 'Win Prob vs Consensus', x: 'consensus_pct', y: 'r1_win_prob', yReversed: false, xLabel: 'Predictive Consensus %', yLabel: 'R1 Implied Win Prob' },
]

function CustomScatter({ teams, preset }) {
  const navigate = useNavigate()
  const plotData = teams
    .filter(t => t[preset.x] != null && t[preset.y] != null)
    .map(t => ({
      name: t.name,
      seed: t.seed,
      region: t.region,
      team_id: t.team_id,
      x: t[preset.x],
      y: t[preset.y],
    }))

  return (
    <ResponsiveContainer width="100%" height={380}>
      <ScatterChart margin={{ top: 10, right: 20, bottom: 25, left: 15 }}
        onClick={(e) => e?.activePayload?.[0] && navigate(`/teams/${e.activePayload[0].payload.team_id}`)}>
        <CartesianGrid strokeDasharray="3 3" />
        <XAxis dataKey="x" name={preset.xLabel} type="number" domain={['auto', 'auto']}
          label={{ value: preset.xLabel, position: 'bottom', offset: 8, style: { fill: '#a3a3a3', fontSize: 11 } }} />
        <YAxis dataKey="y" name={preset.yLabel} type="number" domain={['auto', 'auto']}
          reversed={preset.yReversed}
          label={{ value: preset.yLabel, angle: -90, position: 'left', offset: -2, style: { fill: '#a3a3a3', fontSize: 11 } }} />
        <Tooltip content={({ payload }) => {
          if (!payload?.[0]) return null
          const d = payload[0].payload
          return (
            <div className="bg-surface-raised border border-border rounded-md px-3 py-2 text-xs">
              <p className="font-medium text-text-primary">{d.name} ({d.seed})</p>
              <p className="text-text-secondary">{preset.xLabel}: {fmt(d.x, 2)}</p>
              <p className="text-text-secondary">{preset.yLabel}: {fmt(d.y, 3)}</p>
            </div>
          )
        }} />
        <Scatter data={plotData} cursor="pointer">
          {plotData.map((d, i) => (
            <Cell key={i} fill={REGION_COLORS[d.region] || '#888'} fillOpacity={0.8} r={d.seed <= 4 ? 6 : 4} />
          ))}
        </Scatter>
      </ScatterChart>
    </ResponsiveContainer>
  )
}

function DistributionChart({ teams, field, label, bins = 12 }) {
  const values = teams.map(t => t[field]).filter(v => v != null)
  if (values.length === 0) return null

  const min = Math.min(...values)
  const max = Math.max(...values)
  const binWidth = (max - min) / bins || 1

  const histogram = Array.from({ length: bins }, (_, i) => {
    const lo = min + i * binWidth
    const hi = lo + binWidth
    const count = values.filter(v => v >= lo && (i === bins - 1 ? v <= hi : v < hi)).length
    return { range: fmt(lo, 1), count, lo, hi }
  })

  return (
    <div className="bg-surface-raised border border-border rounded-lg p-5">
      <h3 className="text-sm font-medium text-text-primary mb-1">{label}</h3>
      <p className="text-xs text-text-muted mb-3">n={values.length} | mean={fmt(values.reduce((a, b) => a + b, 0) / values.length, 2)} | range=[{fmt(min, 1)}, {fmt(max, 1)}]</p>
      <ResponsiveContainer width="100%" height={160}>
        <BarChart data={histogram} margin={{ top: 5, right: 5, bottom: 5, left: 5 }}>
          <XAxis dataKey="range" tick={{ fontSize: 9 }} />
          <YAxis tick={{ fontSize: 10 }} width={25} />
          <Bar dataKey="count" fill="#3b82f6" fillOpacity={0.6} radius={[2, 2, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

function RankingHeatmap({ teams, rankingById }) {
  const systems = ['bpi', 'em', 'kpi', 'net', 'pom', 'sor', 'tr', 'wab_t', 'wab_n']
  const navigate = useNavigate()

  // Show top 16 teams by avg
  const sorted = [...teams]
    .filter(t => rankingById[t.team_id])
    .sort((a, b) => {
      const ra = rankingById[a.team_id]?.avg || 999
      const rb = rankingById[b.team_id]?.avg || 999
      return ra - rb
    })
    .slice(0, 16)

  function cellColor(rank) {
    if (rank == null) return 'transparent'
    if (rank <= 5) return 'rgba(34, 197, 94, 0.4)'
    if (rank <= 15) return 'rgba(34, 197, 94, 0.2)'
    if (rank <= 30) return 'rgba(59, 130, 246, 0.15)'
    if (rank <= 50) return 'rgba(245, 158, 11, 0.15)'
    return 'rgba(239, 68, 68, 0.1)'
  }

  return (
    <div className="bg-surface-raised border border-border rounded-lg p-5 overflow-x-auto">
      <h3 className="text-sm font-medium text-text-primary mb-3">Ranking Systems Comparison (Top 16)</h3>
      <table className="w-full text-xs">
        <thead>
          <tr>
            <th className="text-left py-1 px-2 text-text-muted font-medium w-32">Team</th>
            <th className="py-1 px-2 text-text-muted font-medium">AVG</th>
            {systems.map(s => (
              <th key={s} className="py-1 px-2 text-text-muted font-medium uppercase">{s.replace('_', '-')}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {sorted.map(t => {
            const r = rankingById[t.team_id]
            if (!r) return null
            return (
              <tr key={t.team_id} className="hover:bg-surface-hover cursor-pointer" onClick={() => navigate(`/teams/${t.team_id}`)}>
                <td className="py-1.5 px-2 text-text-primary font-medium">{t.name}</td>
                <td className="py-1.5 px-2 text-center font-mono text-accent">{fmt(r.avg)}</td>
                {systems.map(s => (
                  <td key={s} className="py-1.5 px-2 text-center font-mono" style={{ backgroundColor: cellColor(r[s]) }}>
                    {r[s]}
                  </td>
                ))}
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

export default function Analytics() {
  const { data } = useData()
  const [selectedPreset, setSelectedPreset] = useState(0)

  if (!data) return null

  const preset = SCATTER_PRESETS[selectedPreset]

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold">Analytics</h2>
        <p className="text-sm text-text-muted mt-0.5">Explore relationships and distributions across teams</p>
      </div>

      {/* Scatter plot with preset selector */}
      <div className="bg-surface-raised border border-border rounded-lg p-5">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-sm font-medium text-text-primary">Scatter Analysis</h3>
          <div className="flex gap-1">
            {SCATTER_PRESETS.map((p, i) => (
              <button
                key={i}
                onClick={() => setSelectedPreset(i)}
                className={`px-3 py-1 text-xs rounded-md transition-colors ${
                  selectedPreset === i
                    ? 'bg-accent/20 text-accent border border-accent/30'
                    : 'text-text-muted hover:text-text-secondary border border-transparent'
                }`}
              >
                {p.label}
              </button>
            ))}
          </div>
        </div>
        <CustomScatter teams={data.teams} preset={preset} />
        <div className="flex gap-4 mt-3 justify-center">
          {Object.entries(REGION_COLORS).map(([region, color]) => (
            <div key={region} className="flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: color }} />
              <span className="text-xs text-text-muted">{region}</span>
            </div>
          ))}
          <span className="text-xs text-text-muted ml-2">Larger dots = seeds 1-4</span>
        </div>
      </div>

      {/* Distributions */}
      <div className="grid grid-cols-3 gap-4">
        <DistributionChart teams={data.teams} field="adj_margin" label="Efficiency Margin Distribution" />
        <DistributionChart teams={data.teams} field="balance" label="Balance Score Distribution" />
        <DistributionChart teams={data.teams} field="volatility" label="Volatility Distribution" />
      </div>

      {/* Ranking heatmap */}
      <RankingHeatmap teams={data.teams} rankingById={data.rankingById} />
    </div>
  )
}
