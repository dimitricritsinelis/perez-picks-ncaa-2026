import { useState, useEffect, createContext, useContext } from 'react'

const DataContext = createContext(null)

const ENDPOINTS = {
  handoff: '/data/output/prompt2_handoff.json',
  validation: '/data/output/validation_report.json',
  rankings: '/data/raw/rankings.json',
  sCurve: '/data/raw/s_curve.json',
  bracket: '/data/raw/bracket.json',
}

function columnarToObjects(columns, rows) {
  return rows.map(row => {
    const obj = {}
    for (let i = 0; i < columns.length; i++) {
      obj[columns[i]] = row[i]
    }
    return obj
  })
}

export function DataProvider({ children }) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    async function fetchAll() {
      try {
        const results = await Promise.all(
          Object.entries(ENDPOINTS).map(async ([key, url]) => {
            const res = await fetch(url)
            if (!res.ok) throw new Error(`Failed to fetch ${url}: ${res.status}`)
            return [key, await res.json()]
          })
        )
        const loaded = Object.fromEntries(results)

        // Convert columnar handoff to objects
        const handoff = loaded.handoff
        loaded.teams = columnarToObjects(handoff.columns, handoff.teams)
        loaded.matchups = columnarToObjects(handoff.matchup_columns, handoff.matchups)
        loaded.firstFour = handoff.first_four || []
        loaded.meta = handoff.meta || {}
        loaded.config = handoff.decision_config || {}
        loaded.globalPriors = handoff.global_priors || {}

        loaded.rankingsData = loaded.rankings?.rankings || []
        loaded.sCurveEntries = loaded.sCurve?.entries || []

        // Index teams by id
        loaded.teamById = {}
        for (const t of loaded.teams) {
          loaded.teamById[t.team_id] = t
        }

        // Index rankings by team_id
        loaded.rankingById = {}
        for (const r of loaded.rankingsData) {
          loaded.rankingById[r.team_id] = r
        }

        setData(loaded)
      } catch (e) {
        console.error('Data load error:', e)
        setError(e.message)
      } finally {
        setLoading(false)
      }
    }
    fetchAll()
  }, [])

  return (
    <DataContext.Provider value={{ data, loading, error }}>
      {children}
    </DataContext.Provider>
  )
}

export function useData() {
  return useContext(DataContext)
}

export const REGION_COLORS = {
  East: '#3b82f6',
  West: '#ef4444',
  South: '#22c55e',
  Midwest: '#f59e0b',
}

export function fmt(val, decimals = 1) {
  if (val == null) return '—'
  if (typeof val === 'boolean') return val ? 'Yes' : 'No'
  if (typeof val === 'string') return val
  return Number(val).toFixed(decimals)
}

export function pct(val) {
  if (val == null) return '—'
  return (val * 100).toFixed(1) + '%'
}
