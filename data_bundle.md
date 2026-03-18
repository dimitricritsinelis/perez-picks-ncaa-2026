# March Madness 2026 data bundle

## Scope

This bundle is scoped to the **2025-26 men's college basketball season / 2026 NCAA tournament** only.

## What is complete

- **Official tournament field / bracket structure**
  - `tournament_field_2026.csv`
  - `first_four_2026.csv`
  - `round_of_64_matchups_current_2026.csv`
- **Bart Torvik raw ratings**
  - `torvik_team_ratings_all_d1_2026_raw.csv`
  - `torvik_team_ratings_tournament_2026.csv`
- **Join helpers**
  - `team_name_crosswalk_2026.csv`
  - `ratings_consensus_partial_2026.csv`

## What is partial

- **DraftKings futures via ESPN**
  - `draftkings_futures_partial_2026.csv`
  - All 68 tournament teams are included as rows.
  - 55 teams were confirmed visible in the accessible article lines.
  - Exact odds were captured for 5 teams only in this run.
  - Use `coverage_status`, `row_visible_in_accessible_lines`, and `exact_odds_captured` to filter.

- **ESPN BPI**
  - `espn_bpi_top50_partial_2026.csv`
  - `espn_bpi_tournament_partial_2026.csv`
  - Top-30 teams have full BPI/OFF/DEF metrics captured.
  - Additional teams in the visible top-50 list have rank/name coverage only.

- **Opening game lines**
  - `round1_lines_snapshot_partial_2026.csv`
  - Structured rows for all 36 opening games.
  - Exact odds were captured for the 4 First Four games.
  - Play-in dependent Round of 64 slots are flagged `TBD_in_source_at_snapshot`.

- **Injuries / availability**
  - `injury_news_tournament_snapshot_partial_2026.csv`
  - This is a notable-player media snapshot, not a full official availability pull.

- **KenPom**
  - `kenpom_tournament_placeholder_2026.csv`
  - Join-ready scaffold only.
  - Metric columns are blank in this run.

## Recommended join key

Use `canonical_team` as the primary join key across files.

## Naming gotchas already handled

Examples:
- `UConn` -> `Connecticut`
- `Long Island` -> `LIU`
- `Miami (FL)` -> `Miami FL`
- `Miami (OH)` -> `Miami OH`
- `Queens (N.C.)` -> `Queens`
- `Hawai'i` -> `Hawaii`
- `NC State` -> `N.C. State` in Torvik
- `McNeese` -> `McNeese St.` in Torvik

## File guide

- `source_pull_status_2026.csv`: source-level completeness and limitations.
- `data_dictionary_2026.csv`: column-level data dictionary for the bundle.
- `team_name_crosswalk_2026.csv`: source-name normalization helper.
- `ratings_consensus_partial_2026.csv`: convenient tournament-level Torvik + ESPN BPI join.

## Important caveats

- Torvik bulk files are live-updating season files. This bundle uses a live 2026 CSV snapshot, not a frozen time-machine Selection Sunday archive.
- DraftKings futures and ESPN game odds are dynamic market data. Treat them as a snapshot, not final closing truth.
- The injury file should be refreshed against official availability reports the night before and again close to tip.
