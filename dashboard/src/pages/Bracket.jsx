import { useData, REGION_COLORS, fmt } from '../hooks/useData'
import { useNavigate } from 'react-router-dom'

function Matchup({ higher, lower, matchup, navigate }) {
  const spread = matchup?.spread
  const isTbd = matchup?.tbd

  function TeamRow({ team, seed, isFav }) {
    if (!team) {
      return (
        <div className="flex items-center gap-2 px-3 py-1.5 text-xs text-text-muted italic">
          <span className="font-mono w-5 text-center">{seed}</span>
          <span>TBD</span>
        </div>
      )
    }
    const consensus = team.consensus_pct
    const barWidth = consensus ? `${consensus}%` : '0%'

    return (
      <div
        onClick={() => navigate(`/teams/${team.team_id}`)}
        className="flex items-center gap-2 px-3 py-1.5 hover:bg-surface-hover cursor-pointer transition-colors relative group"
      >
        <span className="font-mono text-xs w-5 text-center text-text-muted">{team.seed}</span>
        <span className="text-xs font-medium text-text-primary flex-1">{team.name}</span>
        {isFav && spread != null && (
          <span className="font-mono text-xs text-text-muted">{spread > 0 ? '+' : ''}{fmt(spread)}</span>
        )}
        <div className="absolute bottom-0 left-0 h-0.5 opacity-20 rounded-full" style={{ width: barWidth, backgroundColor: REGION_COLORS[team.region] }} />
      </div>
    )
  }

  return (
    <div className="border border-border-subtle rounded bg-surface-raised overflow-hidden">
      <TeamRow team={higher} seed={matchup?.higher_seed || higher?.seed} isFav={!isTbd && spread != null && matchup?.higher_seed_team === higher?.team_id} />
      <div className="border-t border-border-subtle" />
      <TeamRow team={lower} seed={matchup?.lower_seed || lower?.seed} isFav={!isTbd && spread != null && matchup?.higher_seed_team !== higher?.team_id} />
    </div>
  )
}

function RegionBracket({ region, teams, matchups, navigate }) {
  // Standard bracket order: 1v16, 8v9, 5v12, 4v13, 6v11, 3v14, 7v10, 2v15
  const seedPairs = [[1,16], [8,9], [5,12], [4,13], [6,11], [3,14], [7,10], [2,15]]
  const regionTeams = teams.filter(t => t.region === region)

  function findTeam(seed) {
    return regionTeams.find(t => t.seed === seed && !t.play_in) || regionTeams.find(t => t.seed === seed)
  }

  function findMatchup(seed1, seed2) {
    return matchups.find(m => {
      const higher = teams.find(t => t.team_id === m.higher_seed_team)
      const lower = teams.find(t => t.team_id === m.lower_seed_team)
      if (!higher || !lower) return false
      return higher.region === region &&
        ((higher.seed === Math.min(seed1, seed2) && lower.seed === Math.max(seed1, seed2)))
    })
  }

  return (
    <div className="space-y-3">
      <div className="flex items-center gap-2 mb-1">
        <span className="w-3 h-3 rounded-full" style={{ backgroundColor: REGION_COLORS[region] }} />
        <h3 className="text-sm font-semibold">{region} Region</h3>
      </div>

      <div className="space-y-2">
        {seedPairs.map(([s1, s2]) => {
          const higher = findTeam(s1)
          const lower = findTeam(s2)
          const matchup = findMatchup(s1, s2)
          return (
            <Matchup key={`${s1}v${s2}`} higher={higher} lower={lower} matchup={matchup} navigate={navigate} />
          )
        })}
      </div>
    </div>
  )
}

export default function Bracket() {
  const { data } = useData()
  const navigate = useNavigate()
  if (!data) return null

  const firstFour = data.firstFour || data.bracket?.first_four || []

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold">Tournament Bracket</h2>
        <p className="text-sm text-text-muted mt-0.5">First Round matchups with spreads</p>
      </div>

      {/* First Four */}
      {firstFour.length > 0 && (
        <div className="bg-surface-raised border border-border rounded-lg p-5">
          <h3 className="text-sm font-medium text-text-primary mb-3">First Four</h3>
          <div className="grid grid-cols-4 gap-3">
            {firstFour.map(ff => {
              const t1 = data.teamById[ff.teams[0]]
              const t2 = data.teamById[ff.teams[1]]
              return (
                <div key={ff.slot} className="border border-border-subtle rounded p-3">
                  <p className="text-xs text-text-muted mb-2">{ff.slot} ({ff.seed}-seed)</p>
                  <div className="space-y-1">
                    <p className="text-xs cursor-pointer hover:text-accent" onClick={() => t1 && navigate(`/teams/${t1.team_id}`)}>
                      {t1?.name || ff.teams[0]}
                    </p>
                    <p className="text-xs text-text-muted">vs</p>
                    <p className="text-xs cursor-pointer hover:text-accent" onClick={() => t2 && navigate(`/teams/${t2.team_id}`)}>
                      {t2?.name || ff.teams[1]}
                    </p>
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      )}

      {/* 4-region grid */}
      <div className="grid grid-cols-2 gap-8">
        {['East', 'West', 'South', 'Midwest'].map(region => (
          <RegionBracket
            key={region}
            region={region}
            teams={data.teams}
            matchups={data.matchups}
            navigate={navigate}
          />
        ))}
      </div>
    </div>
  )
}
