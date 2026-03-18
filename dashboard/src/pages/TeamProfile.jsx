import { useParams, Link } from 'react-router-dom'
import { useData, REGION_COLORS, fmt, pct } from '../hooks/useData'
import { RadarChart, Radar, PolarGrid, PolarAngleAxis, ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Cell, CartesianGrid } from 'recharts'

function StatRow({ label, value, rank, good }) {
  return (
    <div className="flex items-center justify-between py-1.5 border-b border-border-subtle last:border-0">
      <span className="text-xs text-text-secondary">{label}</span>
      <div className="flex items-center gap-3">
        <span className="font-mono text-sm text-text-primary">{value}</span>
        {rank && <span className="font-mono text-xs text-text-muted">#{rank}</span>}
      </div>
    </div>
  )
}

function Section({ title, children }) {
  return (
    <div className="bg-surface-raised border border-border rounded-lg p-5">
      <h3 className="text-sm font-medium text-text-primary mb-3">{title}</h3>
      {children}
    </div>
  )
}

export default function TeamProfile() {
  const { teamId } = useParams()
  const { data } = useData()
  if (!data) return null

  const team = data.teamById[teamId]
  if (!team) return <p className="text-text-muted">Team not found: {teamId}</p>

  const ranking = data.rankingById[teamId]
  const regionColor = REGION_COLORS[team.region]

  // Radar data (normalize to 0-100)
  const radarData = [
    { axis: 'Consensus', value: team.consensus_pct || 0 },
    { axis: 'Offense', value: team.adj_oe ? Math.min(100, (team.adj_oe - 95) * 2.5) : 0 },
    { axis: 'Defense', value: team.adj_de ? Math.min(100, (120 - team.adj_de) * 3) : 0 },
    { axis: 'Balance', value: (team.balance || 0) * 100 },
    { axis: 'Experience', value: team.exp_idx ? (team.exp_idx - 1) * 25 : 0 },
    { axis: 'Stability', value: (1 - (team.volatility || 0)) * 100 },
  ]

  // Four Factors comparison bars
  const fourFactors = [
    { name: 'eFG%', offense: team.efg_o, defense: team.efg_d },
    { name: 'Ball Sec.', offense: (team.ball_sec || 0) * 100, defense: null },
    { name: 'Force TO', offense: null, defense: (team.force_to || 0) * 100 },
    { name: 'ORB Rate', offense: (team.orb || 0) * 100, defense: (team.def_reb || 0) * 100 },
    { name: 'FT Rate', offense: (team.ftr || 0) * 100, defense: (team.foul_avoid || 0) * 100 },
  ]

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <Link to="/teams" className="text-xs text-text-muted hover:text-accent transition-colors">← All Teams</Link>
        <div className="flex items-baseline gap-4 mt-2">
          <h2 className="text-2xl font-semibold">{team.name}</h2>
          <div className="flex items-center gap-2">
            <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: regionColor }} />
            <span className="text-sm text-text-secondary">{team.region} Region</span>
          </div>
          <span className="text-sm text-text-muted">{team.seed}-seed</span>
          <span className="text-sm text-text-muted">{team.conf}</span>
          <span className="font-mono text-sm text-text-secondary">{team.record}</span>
        </div>
        <div className="flex items-center gap-2 mt-1">
          {team.play_in && (
            <span className="inline-block px-2 py-0.5 text-xs bg-warn/20 text-warn rounded">First Four</span>
          )}
          {team.injured && (
            <span className="inline-block px-2 py-0.5 text-xs bg-fail/20 text-fail rounded">Injuries</span>
          )}
        </div>
      </div>

      {/* Injury detail */}
      {team.injury_detail?.length > 0 && (
        <div className="bg-fail/5 border border-fail/20 rounded-lg p-4">
          <h3 className="text-sm font-medium text-fail mb-2">Injury Report</h3>
          <div className="space-y-1">
            {team.injury_detail.map((inj, i) => {
              const [player, status] = Object.entries(inj)[0]
              return (
                <div key={i} className="flex items-center gap-2">
                  <span className="text-xs text-text-primary font-medium">{player}</span>
                  <span className="text-xs text-fail">{status.replace(/_/g, ' ')}</span>
                </div>
              )
            })}
          </div>
        </div>
      )}

      <div className="grid grid-cols-3 gap-6">
        {/* Radar */}
        <Section title="Team Profile">
          <ResponsiveContainer width="100%" height={260}>
            <RadarChart data={radarData} cx="50%" cy="50%" outerRadius="75%">
              <PolarGrid stroke="#262626" />
              <PolarAngleAxis dataKey="axis" tick={{ fill: '#a3a3a3', fontSize: 11 }} />
              <Radar dataKey="value" stroke={regionColor} fill={regionColor} fillOpacity={0.2} strokeWidth={2} />
            </RadarChart>
          </ResponsiveContainer>
        </Section>

        {/* Composite Scores */}
        <Section title="Composite Scores">
          <StatRow label="Predictive Consensus" value={fmt(team.consensus_pct) + '%'} />
          <StatRow label="Eff. Margin" value={(team.adj_margin > 0 ? '+' : '') + fmt(team.adj_margin)} />
          <StatRow label="Balance Score" value={fmt(team.balance, 3)} />
          <StatRow label="R1 Implied Win%" value={team.r1_win_prob != null ? pct(team.r1_win_prob) : '—'} />
          <StatRow label="Market Power" value={team.mkt_power != null ? fmt(team.mkt_power, 3) : '—'} />
          <StatRow label="Title Candidate" value={team.title_score != null ? fmt(team.title_score, 3) : '—'} />
          <StatRow label="Deep Run Score" value={team.deep_run != null ? fmt(team.deep_run, 3) : '—'} />
          <StatRow label="Volatility" value={fmt(team.volatility, 3)} />
          {team.fragility != null && (
            <StatRow label="Fragility" value={fmt(team.fragility, 3)} />
          )}
        </Section>

        {/* Efficiency */}
        <Section title="Efficiency">
          <StatRow label="Adj Offensive Eff." value={fmt(team.adj_oe)} />
          <StatRow label="Adj Defensive Eff." value={fmt(team.adj_de)} />
          <StatRow label="Tempo (Poss/G)" value={fmt(team.tempo)} />
          <StatRow label="Barthag" value={fmt(team.barthag, 3)} />
          <StatRow label="Strength of Schedule" value={fmt(team.sos, 3)} />
          <div className="border-t border-border mt-3 pt-3">
            <p className="text-xs text-text-muted mb-2">Style</p>
            <StatRow label="3PA Rate (Off)" value={fmt(team.three_pa_rate) + '%'} />
            <StatRow label="Paint Pts (Off)" value={fmt(team.paint_pct) + '%'} />
          </div>
        </Section>
      </div>

      {/* DraftKings Futures */}
      {(team.dk_title_prob != null || team.dk_ff_prob != null) && (
        <div className="grid grid-cols-2 gap-6">
          <Section title="DraftKings Futures">
            <StatRow label="Title Probability" value={team.dk_title_prob != null ? (team.dk_title_prob * 100).toFixed(1) + '%' : '—'} />
            <StatRow label="Final Four Probability" value={team.dk_ff_prob != null ? (team.dk_ff_prob * 100).toFixed(1) + '%' : '—'} />
          </Section>
        </div>
      )}

      <div className="grid grid-cols-2 gap-6">
        {/* Four Factors */}
        <Section title="Four Factors">
          <div className="space-y-0">
            {fourFactors.map(ff => (
              <div key={ff.name} className="flex items-center gap-3 py-1.5 border-b border-border-subtle last:border-0">
                <span className="text-xs text-text-secondary w-20">{ff.name}</span>
                <div className="flex-1 flex gap-2">
                  {ff.offense != null && (
                    <div className="flex-1">
                      <div className="flex justify-between text-xs mb-0.5">
                        <span className="text-text-muted">Off</span>
                        <span className="font-mono text-text-primary">{fmt(ff.offense)}</span>
                      </div>
                      <div className="h-1.5 bg-border rounded-full overflow-hidden">
                        <div className="h-full bg-accent rounded-full" style={{ width: `${Math.min(100, ff.offense)}%` }} />
                      </div>
                    </div>
                  )}
                  {ff.defense != null && (
                    <div className="flex-1">
                      <div className="flex justify-between text-xs mb-0.5">
                        <span className="text-text-muted">Def</span>
                        <span className="font-mono text-text-primary">{fmt(ff.defense)}</span>
                      </div>
                      <div className="h-1.5 bg-border rounded-full overflow-hidden">
                        <div className="h-full bg-pass rounded-full" style={{ width: `${Math.min(100, ff.defense)}%` }} />
                      </div>
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        </Section>

        {/* Rankings + Context */}
        <Section title="Rankings & Context">
          {ranking && (
            <div className="grid grid-cols-5 gap-2 mb-4">
              {['bpi', 'em', 'kpi', 'net', 'pom', 'sor', 'tr', 'wab_t', 'wab_n'].map(sys => (
                <div key={sys} className="text-center p-2 bg-surface rounded border border-border-subtle">
                  <p className="text-xs text-text-muted uppercase">{sys.replace('_', '-')}</p>
                  <p className="font-mono text-sm text-text-primary mt-0.5">{ranking[sys]}</p>
                </div>
              ))}
              <div className="text-center p-2 bg-surface rounded border border-border-subtle">
                <p className="text-xs text-text-muted uppercase">AVG</p>
                <p className="font-mono text-sm text-accent mt-0.5">{fmt(ranking.avg)}</p>
              </div>
            </div>
          )}

          <StatRow label="S-Curve Diff" value={team.s_diff != null ? (team.s_diff > 0 ? '+' : '') + team.s_diff : '—'} />
          {team.underseeded && <p className="text-xs text-warn mt-1">Underseeded</p>}
          {team.overseeded && <p className="text-xs text-fail mt-1">Overseeded</p>}

          <div className="border-t border-border mt-3 pt-3">
            <StatRow label="Experience Index" value={fmt(team.exp_idx, 2)} />
          </div>

          <div className="border-t border-border mt-3 pt-3">
            <p className="text-xs text-text-muted mb-1">Data Quality: {fmt(team.quality, 2)}</p>
            {team.flags?.length > 0 && (
              <div className="flex flex-wrap gap-1 mt-1">
                {team.flags.map(f => (
                  <span key={f} className="text-xs px-1.5 py-0.5 bg-warn/10 text-warn rounded">{f}</span>
                ))}
              </div>
            )}
          </div>
        </Section>
      </div>
    </div>
  )
}
