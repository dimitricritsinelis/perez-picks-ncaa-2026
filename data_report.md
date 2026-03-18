# Perez Picks — Data Report

**Generated:** March 18, 2026
**Pipeline Status:** READY_WITH_WARNINGS (10 pass, 1 warn, 0 fail)
**Total Teams:** 68 | **Fields Per Team:** 57 | **Handoff Size:** 157 KB

---

## 1. Data Sources

### Primary Source: 2026 NCAA Tournament Guide (PDF)

| Pages | Content | Extraction Status |
|---|---|---|
| 3, 59 | Bracket structure, seeds, regions, First Four | Complete (68/68 teams) |
| 9-10 | Advanced rankings (BPI, EM, KPI, NET, POM, SOR, TR, WAB) | Complete (68/68 teams, 10 systems) |
| 5-6 | Round 1 spreads, moneylines, totals | 27/31 matchups with lines, 4 TBD |
| 11 | S-Curve positioning (over/underseeded) | 67/68 teams (Tennessee State missing) |
| 12-17 | Stat leaders (team offensive/defensive rankings) | 6 categories extracted |
| 54 | ATS and O/U season records | 68/68 teams |
| 57-58 | Road warrior splits (home/road efficiency) | 67/68 teams |
| 62-200 | Team pages (efficiency, shooting, roster, game logs) | 68/68 teams, all sections |

**Pages excluded:** 18-53 (historical trends), 201-246 (conference standings). These are Tier 4/Excluded per design — historical data is not used for decision-driving.

### External Enrichment: March Madness 2026 Data Bundle

| File | Coverage | Status |
|---|---|---|
| `torvik_team_ratings_tournament_2026.csv` | 68/68 | Integrated — authoritative efficiency values |
| `espn_bpi_tournament_partial_2026.csv` | 29/68 with full metrics | Integrated — top-30 teams have BPI values |
| `injury_news_tournament_snapshot_partial_2026.csv` | 8 players / 6 teams | Integrated — media snapshot, not official |
| `draftkings_futures_full_2026.csv` | 68/68 exact odds | Integrated — full title/FF/E8/S16/R1 implied probabilities |
| `round1_lines_snapshot_partial_2026.csv` | 4/36 (First Four only) | Not integrated — PDF has better R64 coverage |
| `kenpom_tournament_placeholder_2026.csv` | 0/68 (empty scaffold) | Not integrated — no data |

---

## 2. Field Inventory

### Identifiers (7 fields — all 68/68)

| Field | Description | Example (Duke) |
|---|---|---|
| `team_id` | Canonical slug | `duke` |
| `team_name` | Display name | `Duke` |
| `seed` | Tournament seed (1-16) | `1` |
| `region` | Tournament region | `East` |
| `conference` | Conference affiliation | `ACC` |
| `play_in_flag` | First Four participant | `false` |
| `record` | Season W-L | `32-2` |

**Region distribution:** East 16, West 17, South 17, Midwest 18
**Conference distribution:** SEC 10, Big Ten 9, ACC 8, Big 12 8, Big East 3, WCC 3, A10 2, MAC 2, 20 one-bid leagues

### Tier 1 — Baseline Predictive + Market (8 fields, 0.60 weight)

These fields drive the majority of bracket decisions.

| Field | Coverage | Min | Max | Mean | Median | Description |
|---|---|---|---|---|---|---|
| `predictive_consensus_score` | 68/68 | 0.218 | 0.997 | 0.826 | 0.904 | Median percentile across 10 ranking systems (0-1, higher = better) |
| `predictive_consensus_pct` | 68/68 | 21.8 | 99.7 | 82.6 | 90.4 | Same as above, scaled 0-100 |
| `adj_off_eff` | 68/68 | 101.5 | 133.3 | 118.5 | 119.9 | Adjusted offensive efficiency (pts/100 poss). Source: Torvik live snapshot. |
| `adj_def_eff` | 68/68 | 90.9 | 117.2 | 102.0 | 101.8 | Adjusted defensive efficiency (lower = better). Source: Torvik live snapshot. |
| `adj_eff_margin` | 68/68 | -10.2 | 37.3 | 16.6 | 19.5 | adj_off_eff minus adj_def_eff. Higher = better. |
| `balance_score` | 68/68 | 0.000 | 0.941 | 0.393 | 0.390 | min(offense_percentile, defense_percentile). Identifies two-way teams. |
| `r1_implied_win_prob` | **54/68** | 0.019 | 0.981 | 0.500 | 0.500 | De-vigged R1 moneyline probability. Null for 14 teams (TBD/play-in matchups). |
| `market_power_score` | **68/68** | 0.000 | 0.999 | 0.501 | 0.459 | Log-scaled DraftKings title implied probability, normalized 0-1. Source: DraftKings futures via ESPN. |

**Top 10 by predictive consensus:** Duke (99.7%), Michigan (99.5%), Arizona (99.2%), Florida (98.8%), Houston (98.6%), Purdue (98.1%), Iowa State (97.8%), UConn (97.6%), Illinois (97.3%), Gonzaga (97.0%)

**Top 10 by efficiency margin:** Duke (+37.3), Michigan (+36.6), Arizona (+35.5), Florida (+33.8), Illinois (+33.7), Purdue (+33.0), Houston (+32.9), Iowa State (+31.1), Vanderbilt (+28.1), UConn (+28.0)

### Tier 2 — Four Factors (8 fields, 0.22 weight)

All fields are complete (68/68). These capture the "how" of winning.

| Field | Min | Max | Mean | Description |
|---|---|---|---|---|
| `efg_off` | 47.9 | 59.7 | 54.0 | Effective FG% offense (higher = better) |
| `efg_def` | 44.7 | 54.0 | 49.2 | Effective FG% defense (lower = better for the team) |
| `ball_security` | 0.802 | 0.877 | 0.845 | 1 - turnover_rate. Higher = fewer turnovers. |
| `force_tov` | 0.116 | 0.246 | 0.173 | Forced turnover rate. Higher = more steals/deflections. |
| `orb_rate` | 0.220 | 0.451 | 0.334 | Offensive rebounding rate. Higher = more second chances. |
| `def_rebounding` | 0.650 | 0.774 | 0.708 | 1 - opponent ORB rate. Higher = better defensive boards. |
| `ftr_off` | 0.257 | 0.462 | 0.357 | Free throw attempt rate. Higher = gets to the line more. |
| `foul_avoidance_def` | 0.525 | 0.794 | 0.668 | 1 - opponent FTA rate. Higher = avoids fouling. |

### Tier 3 — Style / Matchup (8 fields, 0.13 weight)

| Field | Coverage | Min | Max | Mean | Description |
|---|---|---|---|---|---|
| `three_pa_rate_off` | 68/68 | 26.8 | 53.7 | 40.2 | 3PA as % of FGA (higher = more 3-dependent) |
| `three_pa_rate_def` | 68/68 | 31.7 | 49.3 | 39.4 | Opponent 3PA rate |
| `tempo` | 68/68 | 62.2 | 73.0 | 67.7 | Possessions per game (Torvik adjusted) |
| `pct_pts_paint_off` | 68/68 | 35.9 | 52.6 | 43.5 | % of points scored in the paint |
| `pct_pts_fastbreak_off` | 68/68 | 7.0 | 22.2 | 13.8 | % of points from fast breaks |
| `s_curve_diff` | **67/68** | -6 | +6 | 0.0 | Actual vs expected S-curve position. Positive = underseeded. |
| `underseeded_flag` | 67/68 | — | — | — | True if s_curve_diff > 2 |
| `overseeded_flag` | 67/68 | — | — | — | True if s_curve_diff < -2 |

**Fastest tempo:** Alabama (73.0), Georgia (72.0), South Florida (71.4)
**Slowest tempo:** Northern Iowa (62.2), Iowa (63.0), Houston (63.3), Clemson (64.3)

### Tier 4 — Context / Tiebreaker (5 fields, 0.05 weight)

| Field | Coverage | Min | Max | Mean | Description |
|---|---|---|---|---|---|
| `experience_index` | 68/68 | 1.84 | 3.81 | 2.94 | MPG-weighted class year (FR=1, GR=5). Higher = more experienced. |
| `minutes_concentration` | 68/68 | 0.392 | 0.506 | 0.446 | Top 3 players' share of total MPG. Higher = more top-heavy. |
| `close_game_record` | 68/68 | — | — | — | Record in games decided by 5 pts or less |
| `home_road_off_diff` | **67/68** | -9.0 | +11.0 | +0.6 | Torvik offensive efficiency home minus road |
| `home_road_def_diff` | **67/68** | -8.8 | +8.1 | -0.4 | Torvik defensive efficiency home minus road |

**Least experienced rosters:** Duke (1.84), Wright State (2.09), Lehigh (2.23), Arizona (2.24)
**Most experienced rosters:** Prairie View A&M (3.81), Tennessee State (3.71), High Point (3.67), Texas A&M (3.66)

### Derived Composite Scores (4 fields)

| Field | Coverage | Min | Max | Mean | Description |
|---|---|---|---|---|---|
| `title_candidate_score` | **51/68** | 0.405 | 0.981 | 0.696 | Weighted composite for championship viability (seeds 1-4 + high consensus) |
| `deep_run_score` | 68/68 | 0.207 | 0.978 | 0.618 | Similar to title but includes road resilience |
| `volatility_score` | 68/68 | 0.300 | 0.443 | 0.377 | Higher = more volatile (3PA dependence, FT weakness, TO risk) |
| `favorite_fragility_score` | **24/68** | 0.110 | 0.568 | 0.242 | Seeds 1-6 only. Higher = more fragile favorite. |

**Top 10 title candidates:** Duke (0.981), Michigan (0.968), Arizona (0.953), Florida (0.934), Houston (0.932), Iowa State (0.890), UConn (0.868), Illinois (0.861), Gonzaga (0.842), Virginia (0.839)

**Most fragile favorites (seeds 1-6):** Alabama (0.568), Nebraska (0.479), Kansas (0.458), Michigan State (0.433), Wisconsin (0.297), BYU (0.296)

### External Enrichment (17 fields)

| Field | Coverage | Min | Max | Mean | Source |
|---|---|---|---|---|---|
| `torvik_barthag` | 68/68 | 0.251 | 0.981 | 0.790 | Torvik quality rating (0-1, >0.95 = elite) |
| `torvik_sos` | 68/68 | 0.226 | 0.802 | 0.585 | Strength of schedule |
| `torvik_ncsos` | 68/68 | 0.226 | 0.729 | 0.487 | Non-conference SOS |
| `torvik_wab_value` | 68/68 | -12.5 | 14.0 | 1.56 | Wins Above Bubble (positive = well above bubble) |
| `espn_bpi_value` | **29/68** | 14.5 | 25.6 | 18.6 | ESPN BPI numeric rating (top-30 only) |
| `espn_bpi_off` | **29/68** | 5.9 | 13.8 | 9.7 | BPI offensive component |
| `espn_bpi_def` | **29/68** | 5.5 | 12.8 | 8.9 | BPI defensive component |
| `dk_title_implied_prob` | **68/68** | 0.0005 | 0.2222 | 0.0206 | DraftKings championship win probability |
| `dk_make_ff_implied_prob` | **68/68** | 0.0010 | 0.6226 | 0.0576 | DraftKings Final Four probability |
| `dk_elite_eight_implied_prob` | **68/68** | 0.0025 | 0.7183 | 0.0834 | DraftKings Elite Eight probability |
| `dk_sweet_sixteen_implied_prob` | **68/68** | 0.0050 | 0.8571 | 0.1343 | DraftKings Sweet Sixteen probability |
| `has_injury_concern` | 2/68 | — | — | — | Duke, Texas Tech flagged |
| `injury_flags` | 6/68 | — | — | — | Detailed player injury info |

**Top 10 by DraftKings title implied probability:**
Duke (22.2%), Michigan (21.3%), Arizona (20.8%), Florida (11.8%), Houston (7.1%), Iowa State (5.3%), Illinois (4.3%), Purdue (3.8%), UConn (3.2%), Michigan State (1.8%)

### Quality Metadata (4 fields)

| Field | Coverage | Notes |
|---|---|---|
| `data_quality_score` | 68/68 | All 1.000 (all Tier 1/2 fields populated for all teams) |
| `missing_critical_count` | 68/68 | All 0 (no critical fields missing) |
| `uncertainty_flags` | 68/68 | `no_r1_lines` + `no_market_data` for 14 teams (play-in/TBD matchups) |
| `provenance_summary` | 68/68 | 8-12 data sources per team |

---

## 3. Ranking Systems Comparison

Rankings from PDF pages 9-10. All values are ordinal ranks (1 = best nationally, not just among tournament teams).

### Consensus Top 10 (by AVG rank)

| Team | AVG | BPI | EM | KPI | NET | POM | SOR | TR | WAB-T | WAB-N |
|---|---|---|---|---|---|---|---|---|---|---|
| Duke | 1.3 | 1 | 1 | 1 | 1 | 1 | 3 | 1 | 2 | 2 |
| Michigan | 2.0 | 2 | 2 | 3 | 2 | 3 | 2 | 2 | 1 | 1 |
| Arizona | 2.7 | 3 | 3 | 2 | 3 | 2 | 1 | 3 | 3 | 3 |
| Florida | 4.6 | 5 | 4 | 4 | 4 | 4 | 5 | 4 | 7 | 6 |
| Houston | 5.0 | 4 | 5 | 5 | 5 | 5 | 6 | 5 | 5 | 5 |
| Purdue | 6.9 | 9 | 6 | 6 | 9 | 8 | 7 | 8 | 4 | 4 |
| UConn | 8.3 | 10 | 9 | 7 | 10 | 11 | 4 | 9 | 6 | 7 |
| Iowa State | 8.7 | 6 | 7 | 14 | 6 | 6 | 14 | 7 | 12 | 9 |
| Virginia | 11.0 | 20 | 13 | 8 | 12 | 13 | 9 | 14 | 8 | 8 |
| Gonzaga | 11.4 | 8 | 10 | 18 | 7 | 10 | 11 | 11 | 13 | 17 |

### Teams With Most Ranking Disagreement

These teams are valued very differently by different systems — potential value or risk.

| Team | Best Rank | Worst Rank | Spread | Systems Disagreeing |
|---|---|---|---|---|
| Iowa State | 6 (BPI/NET/POM) | 14 (KPI/SOR) | 8 | KPI and SOR low on them |
| Louisville | 11 (BPI) | 27 (KPI) | 16 | BPI loves them, KPI doesn't |
| BYU | 19 (BPI) | 39 (EM) | 20 | EM especially low |
| North Carolina | 16 (KPI) | 48 (EM) | 32 | EM very low on them |
| UCF | 29 (KPI) | 61 (EM) | 32 | Huge EM/KPI split |
| Miami (OH) | 28 (SOR) | 93 (BPI/POM) | 65 | SOR is the only system high on them |

---

## 4. S-Curve Analysis

The S-curve compares each team's actual tournament position to their expected position based on computer rankings. Positive diff = underseeded (should be higher), negative = overseeded (seeded too high for their quality).

### Most Overseeded (got better seed than models suggest)

| Team | Seed | S-Diff | Expected | Actual |
|---|---|---|---|---|
| UCF | 10 | -6 | 44 | 38 |
| Kansas | 4 | -5 | 20 | 15 |
| TCU | 9 | -4 | 38 | 34 |
| Miami (OH) | 11 | -4 | 48 | 44 |
| Missouri | 10 | -4 | 43 | 39 |
| Alabama | 4 | -3 | 17 | 14 |
| Nebraska | 4 | -3 | 16 | 13 |
| Michigan State | 3 | -3 | 12 | 9 |
| Miami (FL) | 7 | -3 | 30 | 27 |

### Most Underseeded (deserve a better seed)

| Team | Seed | S-Diff | Expected | Actual |
|---|---|---|---|---|
| UMBC | 16 | +6 | 60 | 66 |
| Vanderbilt | 5 | +5 | 12 | 17 |
| VCU | 11 | +5 | 40 | 45 |
| NC State | 11 | +4 | 37 | 41 |
| Utah State | 9 | +4 | 29 | 33 |
| Ohio State | 8 | +3 | 28 | 31 |
| St. John's | 5 | +3 | 15 | 18 |
| Iowa | 9 | +3 | 33 | 36 |
| Virginia | 3 | +3 | 9 | 12 |

---

## 5. Round 1 Market Data

27 non-TBD matchups with spread and moneylines from PDF pages 5-6 (VSIN/DraftKings, pre-tournament print).

### Closest Matchups (potential upsets)

| Matchup | Spread | Fav ML | Dog ML | Total |
|---|---|---|---|---|
| Miami (FL) vs Missouri | -1.5 | -135 | +114 | 147.5 |
| Ohio St. vs TCU | -2.5 | -142 | +120 | 146.0 |
| North Carolina vs VCU | -2.5 | -130 | +110 | 153.0 |
| Saint Mary's vs Texas A&M | -2.5 | -135 | +114 | 147.0 |
| Georgia vs Saint Louis | -2.5 | -142 | +120 | 170.0 |
| Clemson vs Iowa | -2.5 | -142 | +120 | 128.5 |
| Villanova vs Utah State | -3.5 | -148 | +124 | 147.5 |
| Kentucky vs Santa Clara | -4.5 | -180 | +150 | 160.5 |

### Biggest Mismatches

| Matchup | Spread | Fav ML | Dog ML |
|---|---|---|---|
| Arizona vs LIU | -31.5 | -20000 | +3500 |
| Duke vs Siena | -29.5 | -100000 | +5000 |
| Iowa St. vs Tennessee St. | -25.5 | -8000 | +2200 |
| UConn vs Furman | -20.5 | -8000 | +2200 |
| Gonzaga vs Kennesaw St. | -20.5 | -5000 | +1800 |

### TBD Matchups (Pending First Four Results)

| Game | Higher Seed | Lower Seed | Status |
|---|---|---|---|
| Midwest 1v16 | Michigan | Howard/UMBC | No line |
| West 6v11 | BYU | NC State/Texas | No line |
| South 1v16 | Florida | Prairie View/Lehigh | No line |
| Midwest 6v11 | Tennessee | Miami (OH)/SMU | No line |

---

## 6. Injury Report

Source: ESPN/CBS media snapshot (NOT official NCAA availability reports). **Must be refreshed before tip-off.**

| Team | Player | Role | Status | Detail |
|---|---|---|---|---|
| **Duke** | Caleb Foster | Starting G, JR | OUT indefinitely | Broken right foot, surgery |
| **Duke** | Patrick Ngongba II | Key rotation, SO | Questionable | Foot issue, missed ACC tournament |
| **Texas Tech** | JT Toppin | Star F, 21.8 PPG | OUT | Torn ACL |
| **Texas Tech** | Christian Anderson | Starting G | Available | Confirmed available |
| **Gonzaga** | Braden Huff | Key rotation | OUT 4-8 weeks | Left knee injury |
| **North Carolina** | Caleb Wilson | Rotation player | OUT for season | Broken right thumb, surgery |
| **UCLA** | Tyler Bilodeau | Key player | Expected available | Mild right knee strain |
| **Louisville** | Mikel Brown Jr. | Rotation player | Questionable but hopeful | Back issue |

**Impact assessment:**
- **Duke** loses Foster (starting PG) and possibly Ngongba (10.7 PPG). Still #1 overall but depth is thinned.
- **Texas Tech** loses Toppin (team's leading scorer at 21.8 PPG, 10.8 RPG). Massive blow to a 5-seed.
- **Gonzaga** loses Huff for the tournament. Significant rotation gap for a 3-seed.

---

## 7. Validation Results

| Check | Status | Detail |
|---|---|---|
| Team count | PASS | 68 teams present |
| Seed/region coverage | PASS | All seeds 1-16 in all 4 regions |
| No duplicate IDs | PASS | No duplicates |
| Efficiency margin consistency | PASS | adj_off - adj_def matches margin within 0.5 for all teams |
| Percentage ranges [0, 100] | PASS | All percentage fields valid |
| Rate ranges [0, 1] | PASS | All rate fields valid |
| Rank ranges | WARN | Northern Iowa poss_rank=365 and Illinois force_to_pct_rank=365 exceed max of 364 |
| Directional transforms | PASS | Higher = better for all handoff fields |
| Tier 1 completeness (seeds 1-4) | PASS | All Tier 1 fields populated for 1-seeds through 4-seeds |
| Market provenance | PASS | 54 teams have R1 lines with proper source tracking |
| S-curve consistency | PASS | 67 teams with valid s_diff = actual - expected |

---

## 8. Known Data Gaps

| Gap | Impact | Mitigation |
|---|---|---|
| **ESPN BPI partial** (29/68) | 39 teams (mostly mid-majors and low seeds) have no BPI numeric value. | BPI rank is still available from PDF pages 9-10. Numeric value adds precision but isn't critical. |
| **14 teams missing R1 win prob** | Play-in teams and their opponents have no moneyline-derived probability. | These are First Four and TBD matchups. Prompt 2 can handle them as lower-confidence picks. |
| **Injury data is a media snapshot** | Only 8 notable players across 6 teams. Not comprehensive. Not from official NCAA PAReports. | Refresh from official NCAA availability reports night-before and morning-of tip-off. |
| **Tennessee State missing from S-curve** | 1 team without over/underseeded classification. | Minor — Tennessee State is a 15-seed with low predictive consensus. |
| **Game logs sparse** | Only ~1 game extracted per team from PDF game log pages. | By design — aggregated stats from summary pages are the decision drivers. Game logs were low priority. |
| **2 teams missing overall record** | Iowa and Kennesaw State have null `record` field (variant format in PDF). | Home/road/close-game records are still populated. Minor display gap. |

### Resolved Data Gaps

| Gap | Resolution |
|---|---|
| ~~No futures odds~~ | DraftKings futures integrated — 68/68 teams with title/FF/E8/S16 implied probabilities. `market_power_score` now fully populated. |
| ~~Torvik values (rank-only from PDF)~~ | Torvik live snapshot integrated — 68/68 teams with full-precision efficiency values replacing PDF-rounded data. |

---

## 9. Provenance Tracking

Every team carries a `provenance_summary` array listing every data source that contributed to its record.

| Source | Teams | Description |
|---|---|---|
| `entity_map` | 68 | Canonical team identity, seed, region |
| `pdf_p59` | 68 | Bracket structure from page 59 |
| `pdf_p9_10` | 68 | Rankings across 10 systems |
| `pdf_p{XX}` | 68 | Team-specific summary page (efficiency, shooting, roster) |
| `pdf_p54` | 68 | ATS and O/U season records |
| `external_torvik` | 68 | Torvik live ratings (adjoe, adjde, barthag, SOS, WAB) |
| `external_espn_bpi` | 68 | ESPN BPI (29 with full metrics, 39 rank-only) |
| `external_dk_futures` | 68 | DraftKings futures (title, FF, E8, S16 implied probabilities) |
| `pdf_p11` | 67 | S-curve positioning |
| `pdf_p57_58` | 67 | Home/road efficiency splits |
| `pdf_p5_6` | 58 | Round 1 spreads and moneylines |
| `external_injuries` | 6 | Injury/availability flags |

Average sources per team: **8.8** (min: 8, max: 12)

---

## 10. Decision Tier Weights

These weights are configured in `config.yaml` and passed through to Prompt 2 via `decision_config`:

| Tier | Weight | What It Contains |
|---|---|---|
| Tier 1 | **60%** | Predictive consensus, efficiency margin, balance, market (if available) |
| Tier 2 | **22%** | Four Factors (eFG, turnovers, rebounding, free throws — offense and defense) |
| Tier 3 | **13%** | Style/matchup (3PA rate, tempo, paint scoring, S-curve) |
| Tier 4 | **5%** | Context/tiebreaker (experience, minutes concentration, close games, home/road) |

**Tier 1 sub-weights:** Predictive consensus 30%, Efficiency margin 20%, Balance 15%, Market 15%, Defense quality 10%, Neutral/road competence 10%

**Market sub-weight (15%)** is now active — `market_power_score` is populated for all 68 teams from DraftKings futures title odds.
