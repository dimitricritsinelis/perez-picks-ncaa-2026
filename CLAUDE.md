# NCAA 2026 Tournament Data Extraction Pipeline

## Mission

Extract, normalize, validate, and package the 2026 NCAA Men's Tournament PDF into a decision-ready dataset for a separate bracket-decision pass (Prompt 2). Prompt 2 runs in Claude Opus with extended thinking in a fresh context window.

**You are NOT filling a bracket. You are building the dataset that enables one.**

## Critical Constraints

1. **Never hallucinate.** If a field cannot be extracted or validated, set it to `null` and log why.
2. **PDF is the primary source.** Network egress is restricted to package registries only. You cannot reach barttorvik.com, kenpom.com, ESPN, DraftKings, or any external data source. All data must come from the PDF unless the user provides supplementary CSV files in `data/external/`.
3. **Current-season only.** The PDF contains historical trend pages (pages 18-58, 201-246). These are Tier 4 / Excluded. Do not promote historical data to decision-driving features.
4. **Use Python for all arithmetic.** No freehand math.
5. **No picks.** No bracket selections, no winner predictions, no game analysis.

## PDF Structure Map

```
Pages 1-2:    Title / intro
Page 3:       Full bracket with First Four matchups
Page 4:       Table of contents
Pages 5-6:    First Round schedule with spreads, moneylines, totals
Page 7:       Daily survivor schedule
Pages 9-10:   Advanced ranking systems (BPI, BT, EM, KPI, NET, POM, SOR, TR, WAB)
Page 11:      S-Curve positioning (over/under seeded)
Pages 12-17:  Stat leaders (individual + team offense/defense)
Pages 18-53:  Historical trends (Tier 4 / Excluded from decision-driving)
Page 54:      2025-26 ATS & O/U team results
Pages 57-58:  Road Warriors (home/road Torvik efficiency splits)
Page 59:      Region and team listing
Page 60:      Team page key/legend
Pages 61-200: Team pages (68 teams, 2 pages each)
              - Even pages: Summary (rankings, record, splits, shooting, players, efficiency)
              - Odd pages: Game log (per-game possessions, efficiency, FG/3PT/FT/OReb/TO)
Pages 201-246: Conference standings + historical data (Tier 4 / Excluded)
```

## Project Structure

```
project/
├── CLAUDE.md                    # This file
├── config.yaml                  # Thresholds, tier weights, schema config
├── entity_map.json              # Canonical team aliases and bracket slots
├── data/
│   ├── raw/                     # PDF extraction outputs
│   │   ├── bracket.json         # Seeds, regions, First Four
│   │   ├── rankings.json        # Pages 9-10 advanced rankings
│   │   ├── s_curve.json         # Page 11
│   │   ├── schedule_lines.json  # Pages 5-6 spreads/moneylines/totals
│   │   ├── stat_leaders.json    # Pages 12-17
│   │   ├── road_splits.json     # Pages 57-58
│   │   ├── ats_records.json     # Page 54
│   │   └── team_pages/          # One JSON per team from pages 62-200
│   ├── external/                # User-provided CSVs (optional enrichment)
│   └── output/                  # Final artifacts
│       ├── source_manifest.json
│       ├── field_dictionary.json
│       ├── teams_master.jsonl
│       ├── decision_config.json
│       ├── validation_report.json
│       └── prompt2_handoff.json
└── scripts/
    ├── 01_extract_bracket.py
    ├── 02_extract_rankings.py
    ├── 03_extract_team_pages.py
    ├── 04_extract_schedule_lines.py
    ├── 05_extract_supplementary.py
    ├── 06_merge_and_normalize.py
    ├── 07_engineer_features.py
    ├── 08_validate.py
    └── 09_build_artifacts.py
```

## Execution Order

Run each stage sequentially. Validate output before proceeding.

### Stage 1: Extract bracket structure
**Script:** `01_extract_bracket.py`
**Input:** PDF page 3, page 59
**Output:** `data/raw/bracket.json`
**Task:**
- Parse the bracket from page 3 and the region listing from page 59
- Identify all 68 teams (64 bracket slots + 8 First Four teams = 4 First Four games)
- For each team: team_name, seed, region, bracket_slot_id
- For First Four: play_in_group_id, play_in_opponent
- Cross-reference with `entity_map.json` for canonical names
- First Four pairings from page 3:
  - 16-seed: UMBC vs Howard (Midwest)
  - 16-seed: Prairie View A&M vs Lehigh (South)
  - 11-seed: NC State vs Texas (West)
  - 11-seed: Miami (OH) vs SMU (Midwest)

### Stage 2: Extract advanced rankings
**Script:** `02_extract_rankings.py`
**Input:** PDF pages 9-10
**Output:** `data/raw/rankings.json`
**Task:**
- Parse the ranking table: TEAM, AVG, BPI, EM, KPI, NET, POM, SOR, TR, WAB-T, WAB-N
- All 68 tournament teams should appear
- Store as integers (these are ranks, not ratings)
- Cross-reference team names with entity_map

### Stage 3: Extract team pages
**Script:** `03_extract_team_pages.py`
**Input:** PDF pages 62-200 (68 teams x 2 pages)
**Output:** `data/raw/team_pages/{normalized_team_name}.json`
**Task:**

Each summary page (even page) contains:
```
EXTRACTABLE FIELDS:
- Team name, conference, seed (from header like "#1 Duke Blue Devils - ACC")
- Ranking systems: BPI, BT, EM, KPI, NET, POM, SOR (inline)
- Record: overall (W-L), conference (W-L)
- Home/Road/Neutral record
- PPG and PPG-OPP (season, wins, losses)
- vs. Opponent tiers: 1-25, 26-50, 51-100, 101-200, 201+ (home/road/neutral)
- NCAA WAB Rank (Torvik and NCAA)
- Record in games decided by 5 pts or less
- Avg. Opponent Torvik ranking (non-conf, conf)
- Offensive shooting: eFG%, FT%, 2PT%, 3PT%, FTA/FGA%, 3PA/FGA% (with national rank)
- Defensive shooting: same categories with national rank
- % of Points: In Paint, Fast Break, 2nd Chance, Off Turnover (with rank, both sides)
- Splits tables: FT%, 2PT%, 3PT%, 3PM/G for Last 5 / Win / Loss / Home / Road / Conf / Non-Conf
- Game +/- Margin: O-Reb, Reb, TO, FTM for same split categories
- Player roster: Name, HT, YR, DNP, MPG, PPG, RPG, APG, TOV, SPG, BPG, 2PT%, 3PT%, FT%
- Bottom metrics: Poss (tempo), Adj Off-Eff, Adj Def-Eff, Turnover%, Force TO%, Off-Reb%, Opp O-Reb%
  (with national rank for each)
```

Each game log page (odd page) contains:
```
Per-game: Opponent, Possessions, Off/Def efficiency rank, FG (made-att), 3PT, FT, Off-Reb%, TO%
```

**Priority extraction (summary page):**
1. Efficiency metrics at bottom: Poss, Adj_Off_Eff, Adj_Def_Eff, TO%, Force_TO%, ORB%, Opp_ORB%
2. Shooting percentages (offense and defense): eFG%, FT%, 2PT%, 3PT%, FTA/FGA%, 3PA/FGA%
3. Record and splits
4. Player roster (for experience, height, rotation analysis)
5. % of Points breakdown

**Game log page:** Extract per-game data ONLY if needed for engineering (e.g., recent form). Otherwise, skip to save context. The summary page has the aggregated stats we need.

### Stage 4: Extract schedule and lines
**Script:** `04_extract_schedule_lines.py`
**Input:** PDF pages 5-6
**Output:** `data/raw/schedule_lines.json`
**Task:**
- For each Round 1 matchup: higher_seed, lower_seed, spread, moneyline_fav, moneyline_dog, total
- These are the ONLY market data points available (no external sources)
- Flag as `source: "pdf_vsin_draftkings"`, `market_timestamp: "pre_tournament_print"`
- Note: lines for First Four matchups and some games on page 6 may be missing or TBD

### Stage 5: Extract supplementary tables
**Script:** `05_extract_supplementary.py`
**Input:** PDF pages 11, 54, 57-58, 12-17
**Output:** `data/raw/s_curve.json`, `data/raw/ats_records.json`, `data/raw/road_splits.json`, `data/raw/stat_leaders.json`
**Task:**
- S-Curve (page 11): team, S-DIFF, expected S-curve position, actual S-curve position
- ATS records (page 54): team, ATS record, O/U record (Tier 4, context only)
- Road splits (pages 57-58): team, home Torvik off-eff, road Torvik off-eff, difference (offense and defense)
- Stat leaders (pages 12-17): ranked lists for tempo, PPG, adj off/def eff, 3PA rate, FTA rate, TO rate, fastbreak %, paint % (useful for percentile anchoring)

### Stage 6: Merge and normalize
**Script:** `06_merge_and_normalize.py`
**Input:** All `data/raw/` files + `entity_map.json` + optional `data/external/*.csv`
**Output:** `data/raw/teams_merged.jsonl`
**Task:**
- Join all extracted data on canonical team_id
- Apply entity_map aliases to resolve name mismatches
- If external CSVs exist in `data/external/`, merge them with provenance tracking
- Normalize all team names to canonical form
- Verify: every bracket team has a merged record
- Flag any join failures

### Stage 7: Engineer features
**Script:** `07_engineer_features.py`
**Input:** `data/raw/teams_merged.jsonl`, `config.yaml`
**Output:** `data/raw/teams_engineered.jsonl`
**Task:**

**7a. Predictive consensus score**
- Input: BPI rank, BT rank, EM rank, KPI rank, NET rank, POM rank, SOR rank, TR rank, WAB-T rank, WAB-N rank, AVG rank
- Method: convert each rank to percentile (1 - rank/68) so higher = better
- Aggregate: median of available percentiles
- Store: predictive_consensus_score (0-1), predictive_consensus_pct (0-100), component_count, max_min_spread

**7b. Market power score (PDF-only)**
- Input: Round 1 moneylines from pages 5-6
- Method: convert moneylines to implied win probabilities, de-vig using power method
- No futures available from PDF alone (flag this as data gap)
- Store: r1_implied_win_prob, market_source ("pdf_vsin_draftkings"), market_data_quality ("limited_r1_only")

**7c. Efficiency-derived scores**
- adj_eff_margin = adj_off_eff - adj_def_eff (validate against PDF if present)
- offense_strength_pct = percentile of adj_off_eff across 68 teams
- defense_strength_pct = percentile of adj_def_eff across 68 teams (lower raw = better, so invert)
- balance_score = min(offense_strength_pct, defense_strength_pct)

**7d. Four Factors (directional)**
- From team pages, extract: eFG_off, eFG_def (as def_shooting_prevention = 1 - opp_eFG)
- TO_off (lower = better for offense, so ball_security = 1 - TO_rate)
- Force_TO_def (higher = better)
- ORB_off (higher = better)
- Opp_ORB (lower = better for defense, so def_rebounding = 1 - opp_ORB_rate)
- FTR_off (higher = better)
- Opp_FTR (lower = better for defense, so foul_avoidance = 1 - opp_FTR)

**7e. Volatility score**
Combine (normalize each 0-1, average):
- 3PA dependence: 3PA/FGA% (high = more volatile)
- FT weakness: 1 - FT% (high = more volatile)
- Turnover risk: TO% (high = more volatile)
- Market thinness: if only R1 line available and no futures, add penalty

**7f. S-curve gap**
- seed_vs_model_gap = S-DIFF from page 11
- underseeded_flag = S-DIFF > 2
- overseeded_flag = S-DIFF < -2

**7g. Title candidate score**
- Composite of: predictive_consensus_pct, balance_score, defense_strength_pct, r1_implied_win_prob (if applicable)
- Weighted: predictive 0.35, balance 0.25, defense 0.25, market 0.15
- Only compute for seeds 1-4 and any team with predictive_consensus_pct > 75

**7h. Deep run score**
- Same components as title but include neutral/road competence from road splits
- Weighted: predictive 0.30, balance 0.20, defense 0.20, road_resilience 0.15, market 0.15

**7i. Favorite fragility score (seeds 1-6 only)**
- Weak defense relative to seed expectation
- High volatility score
- Overseeded (negative S-DIFF)
- Low balance score

**7j. Experience and roster metrics**
- From player roster: count players by year (FR/SO/JR/SR/GR)
- experience_index = weighted average (FR=1, SO=2, JR=3, SR=4, GR=5) by MPG
- minutes_concentration = sum of top-3 players' MPG / sum of all listed players' MPG
- avg_height = MPG-weighted average height (convert HT to inches first)

**7k. Data quality score**
- Count non-null Tier 1 and Tier 2 fields
- data_quality_score = count_present / count_expected
- missing_critical_count = count of null Tier 1 fields

### Stage 8: Validate
**Script:** `08_validate.py`
**Input:** `data/raw/teams_engineered.jsonl`, `config.yaml`
**Output:** `data/raw/validation_report.json`
**Task:**
- [ ] 68 teams present (or 64 slots + 8 First Four teams)
- [ ] All seeds 1-16 present in each of 4 regions
- [ ] No duplicate team_ids
- [ ] adj_eff_margin ~ adj_off_eff - adj_def_eff (within tolerance)
- [ ] All percentages 0-100, all rates 0-1 where applicable
- [ ] All ranks 1-68 (or 1-362 for national ranks)
- [ ] Directional transforms correct (higher = better in handoff)
- [ ] No null in Tier 1 handoff fields for seeds 1-4
- [ ] Market data flagged with source and timestamp
- [ ] S-curve positions sum correctly
- [ ] Produce readiness_status: READY / READY_WITH_WARNINGS / NOT_READY

### Stage 9: Build artifacts
**Script:** `09_build_artifacts.py`
**Input:** `data/raw/teams_engineered.jsonl`, `data/raw/validation_report.json`, `config.yaml`
**Output:** All 6 artifacts in `data/output/`
**Task:**
- Generate `source_manifest.json`
- Generate `field_dictionary.json`
- Generate `teams_master.jsonl` (full audit artifact)
- Generate `decision_config.json` (from config.yaml)
- Copy `validation_report.json`
- Generate `prompt2_handoff.json` (compact, self-sufficient)

## Source Hierarchy (Field-Family Specific)

Do NOT use a single global hierarchy. Use per-field-family rules:

| Field Family | Best Source | PDF Role |
|---|---|---|
| Bracket structure, seeds, regions | PDF page 3 + page 59 | Authoritative |
| Team identity, record, conference | PDF team pages (cross-check) | Authoritative |
| Predictive rankings (BPI, NET, etc.) | PDF pages 9-10 + team page headers | Authoritative (these ARE current-season) |
| Efficiency metrics (adj off/def) | PDF team page bottom row | Authoritative |
| Four Factors / shooting | PDF team page shooting tables | Authoritative |
| Round 1 spreads, moneylines, totals | PDF pages 5-6 | Authoritative but snapshot-in-time |
| Futures (title odds, F4 odds) | NOT IN PDF | Null unless external CSV provided |
| Injuries / availability | NOT IN PDF | Null unless external CSV provided |
| Historical trends, ATS, PASE | PDF pages 18-53 | Tier 4 / Excluded from decision-driving |
| Home/road efficiency splits | PDF pages 57-58 | Tier 3 context |
| S-Curve over/under seed | PDF page 11 | Tier 3 context |

## External Enrichment Hook

If the user provides CSV files in `data/external/`, merge them with full provenance:
- Expected format: one CSV per source with columns matching field_dictionary
- Required metadata columns: `source_name`, `season_label`, `timestamp`
- Merge on canonical team_id from entity_map
- Fields from external CSVs inherit their own source_priority

**Ideal external supplements (user must provide):**
- `torvik_ratings.csv` -- full T-Rank ratings with efficiency values
- `market_futures.csv` -- title/F4/region odds from DraftKings/consensus
- `injuries.csv` -- confirmed out / questionable statuses

## Handoff Design for Prompt 2

`prompt2_handoff.json` structure:
```json
{
  "meta": {
    "tournament": "2026 NCAA Men's Basketball Tournament",
    "season_label": "2025-26",
    "extraction_timestamp": "<ISO timestamp>",
    "market_data_scope": "round1_lines_only_unless_external",
    "readiness_status": "<from validation>",
    "total_teams": 68,
    "data_source_summary": "PDF-primary, no external enrichment unless noted"
  },
  "global_priors": {
    "round_adjustments": { ... },
    "champion_viability_summary": "...",
    "upset_policy_summary": "...",
    "market_limitations": "Round 1 lines only from PDF. No futures unless external CSV provided.",
    "source_hierarchy_summary": "...",
    "probability_confidence_summary": "..."
  },
  "decision_config": { ... },
  "teams": [
    {
      "team_id": "duke",
      "team_name": "Duke",
      "seed": 1,
      "region": "East",
      "conference": "ACC",
      "play_in_flag": false,
      "record": "32-2",
      "predictive_consensus_score": 0.98,
      "predictive_consensus_pct": 98,
      "adj_off_eff": 128.1,
      "adj_def_eff": 90.8,
      "adj_eff_margin": 37.3,
      "balance_score": 0.95,
      "r1_implied_win_prob": 0.99,
      "market_power_score": null,
      "efg_off": 56.8,
      "efg_def": 44.4,
      "ball_security": 0.843,
      "force_tov": 0.181,
      "orb_rate": 0.381,
      "def_rebounding": 0.752,
      "ftr_off": 0.351,
      "foul_avoidance_def": 0.763,
      "three_pa_rate_off": 0.457,
      "three_pa_rate_def": 0.341,
      "pct_pts_paint_off": 45.2,
      "pct_pts_fastbreak_off": 12.3,
      "tempo": 65.8,
      "home_road_off_diff": null,
      "home_road_def_diff": null,
      "s_curve_diff": 0,
      "underseeded_flag": false,
      "overseeded_flag": false,
      "experience_index": null,
      "minutes_concentration": null,
      "title_candidate_score": 0.97,
      "deep_run_score": 0.96,
      "volatility_score": 0.15,
      "favorite_fragility_score": 0.05,
      "data_quality_score": 0.85,
      "missing_critical_count": 1,
      "uncertainty_flags": ["no_futures_data"],
      "provenance_summary": ["pdf_p62", "pdf_p9", "pdf_p5"]
    }
  ]
}
```

## Decision Tiers

| Tier | Weight | Fields |
|---|---|---|
| Tier 1 (0.60) | Baseline predictive + market | predictive_consensus_score/pct, adj_eff_margin, adj_off_eff, adj_def_eff, balance_score, r1_implied_win_prob, market_power_score |
| Tier 2 (0.22) | Four Factors | efg_off, efg_def, ball_security, force_tov, orb_rate, def_rebounding, ftr_off, foul_avoidance_def |
| Tier 3 (0.13) | Style / matchup | three_pa_rate_off/def, tempo, pct_pts_paint, pct_pts_fastbreak, s_curve_diff, underseeded/overseeded |
| Tier 4 (0.05) | Context / tiebreaker | experience_index, minutes_concentration, home_road_splits, close_game_record |
| Excluded | Not in handoff | Raw PPG, historical ATS, coach PASE, brand/prestige, momentum |

## Non-Negotiable Rules

1. Never hallucinate. Null over guess.
2. Never promote historical trend data to Tier 1 or Tier 2.
3. Use Python for all arithmetic, normalization, and validation.
4. Do not make bracket picks or predictions.
5. Separate team-level market strength (futures) from matchup-level market pricing (R1 lines).
6. Every engineered field must have: formula, component_fields, component_count, normalization_basis.
7. Entity resolution before enrichment. All joins go through entity_map.
8. If adj_eff_margin != adj_off_eff - adj_def_eff within 0.5, flag as conflict.
9. Keep handoff compact. Target: < 80 fields per team in prompt2_handoff.json.
10. Final artifacts go to `data/output/`. Print a manifest at the end.

## Market Data Status (Pinned)

**Current state:** The PDF provides Round 1 spreads and moneylines only (pages 5-6). These are pre-tournament print snapshots from VSIN/DraftKings. The pipeline extracts these and computes `r1_implied_win_prob` via multiplicative de-vig.

**What's missing and coming from external sources:**
- **Futures odds** (title, Final Four, region winners) — not in the PDF. `market_power_score` is null for all teams.
- **Live/updated lines** — PDF lines are a frozen snapshot. Real-time odds will be more accurate.
- **Injuries/availability** — not in the PDF. No injury data captured.

**Impact on composite scores:**
- `title_candidate_score` and `deep_run_score` both have a `market_power` weight (0.15). This component is null, so these scores are computed from the remaining components with re-normalized weights. They are still directionally useful but will improve with futures data.
- `r1_implied_win_prob` is computed from PDF moneylines for ~25 non-TBD matchups. ~4 matchups are TBD (First Four winners). These probabilities are usable but should be replaced with live odds when available.

**When external data arrives:**
1. Place CSV files in `data/external/` with columns matching field_dictionary
2. Re-run stages 6-9 (`python scripts/06_merge_and_normalize.py` through `09_build_artifacts.py`)
3. External fields will merge with provenance tracking and flow into the handoff
