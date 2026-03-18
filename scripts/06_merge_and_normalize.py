#!/usr/bin/env python3
"""Stage 6: Merge and normalize all extracted data.

Joins bracket, rankings, team pages, schedule lines, and supplementary tables
on canonical team_id. Optionally merges external CSVs from data/external/.

Outputs data/raw/teams_merged.jsonl.
"""

import os
import sys
import csv
import glob

sys.path.insert(0, os.path.dirname(__file__))
from common.entity_resolver import EntityResolver
from common.io_utils import (ensure_dirs, read_json, write_jsonl,
                              project_path, load_entity_map)
from common.logging_config import setup_logging

logger = setup_logging("06_merge_and_normalize")


def load_bracket():
    data = read_json(project_path('data', 'raw', 'bracket.json'))
    return {t['team_id']: t for t in data['teams']}


def load_rankings():
    data = read_json(project_path('data', 'raw', 'rankings.json'))
    return {r['team_id']: r for r in data['rankings']}


def load_team_page(team_id):
    path = project_path('data', 'raw', 'team_pages', f'{team_id}.json')
    if os.path.exists(path):
        return read_json(path)
    return None


def load_schedule_lines():
    data = read_json(project_path('data', 'raw', 'schedule_lines.json'))
    # Index by team_id (both higher and lower seed)
    by_team = {}
    for m in data['matchups']:
        if m.get('higher_seed_team'):
            by_team[m['higher_seed_team']] = m
        if m.get('lower_seed_team'):
            by_team[m['lower_seed_team']] = m
    return by_team


def load_s_curve():
    data = read_json(project_path('data', 'raw', 's_curve.json'))
    return {e['team_id']: e for e in data['entries']}


def load_ats_records():
    data = read_json(project_path('data', 'raw', 'ats_records.json'))
    return {e['team_id']: e for e in data['entries']}


def load_road_splits():
    data = read_json(project_path('data', 'raw', 'road_splits.json'))
    return {e['team_id']: e for e in data['entries']}


def _safe_float(val):
    """Convert CSV value to float, returning None for blanks."""
    if val is None or val == '' or val == 'nan':
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _safe_int(val):
    if val is None or val == '' or val == 'nan':
        return None
    try:
        return int(float(val))
    except (TypeError, ValueError):
        return None


def load_external_bundle(resolver):
    """Load structured external data bundle from march_madness_2026_data/."""
    bundle_dir = project_path('data', 'external', 'march_madness_2026_data')
    result = {'torvik': {}, 'bpi': {}, 'injuries': {}}

    if not os.path.isdir(bundle_dir):
        logger.info("No external data bundle found at data/external/march_madness_2026_data/")
        return result

    # --- Torvik ratings (complete for 68 teams) ---
    torvik_path = os.path.join(bundle_dir, 'torvik_team_ratings_tournament_2026.csv')
    if os.path.exists(torvik_path):
        with open(torvik_path, 'r', encoding='utf-8') as f:
            for row in csv.DictReader(f):
                ct = row.get('canonical_team', '')
                team_id = resolver.resolve(ct)
                if not team_id:
                    logger.warning(f"Torvik: could not resolve '{ct}'")
                    continue
                result['torvik'][team_id] = {
                    'torvik_adjoe': _safe_float(row.get('torvik_adjoe')),
                    'torvik_adjde': _safe_float(row.get('torvik_adjde')),
                    'torvik_barthag': _safe_float(row.get('torvik_barthag')),
                    'torvik_adjt': _safe_float(row.get('torvik_adjt')),
                    'torvik_sos': _safe_float(row.get('torvik_sos')),
                    'torvik_ncsos': _safe_float(row.get('torvik_ncsos')),
                    'torvik_wab': _safe_float(row.get('torvik_wab')),
                    'torvik_wab_rank': _safe_int(row.get('torvik_wab_rank')),
                    'torvik_rank': _safe_int(row.get('torvik_rank')),
                }
        logger.info(f"Torvik: loaded {len(result['torvik'])} teams")

    # --- ESPN BPI (partial, top-30 have full metrics) ---
    bpi_path = os.path.join(bundle_dir, 'espn_bpi_tournament_partial_2026.csv')
    if os.path.exists(bpi_path):
        with open(bpi_path, 'r', encoding='utf-8') as f:
            for row in csv.DictReader(f):
                ct = row.get('canonical_team', '')
                team_id = resolver.resolve(ct)
                if not team_id:
                    logger.warning(f"BPI: could not resolve '{ct}'")
                    continue
                has_metrics = row.get('metrics_available', '').lower() == 'true'
                result['bpi'][team_id] = {
                    'espn_bpi': _safe_float(row.get('espn_bpi')),
                    'espn_bpi_off': _safe_float(row.get('off')),
                    'espn_bpi_def': _safe_float(row.get('def')),
                    'espn_bpi_rank': _safe_int(row.get('bpi_rank')),
                    'espn_bpi_metrics_available': has_metrics,
                }
        logger.info(f"BPI: loaded {len(result['bpi'])} teams ({sum(1 for v in result['bpi'].values() if v.get('espn_bpi_metrics_available'))} with full metrics)")

    # --- Injuries (8 notable players) ---
    inj_path = os.path.join(bundle_dir, 'injury_news_tournament_snapshot_partial_2026.csv')
    if os.path.exists(inj_path):
        with open(inj_path, 'r', encoding='utf-8') as f:
            for row in csv.DictReader(f):
                ct = row.get('canonical_team', '')
                team_id = resolver.resolve(ct)
                if not team_id:
                    continue
                if team_id not in result['injuries']:
                    result['injuries'][team_id] = []
                result['injuries'][team_id].append({
                    'player': row.get('player', ''),
                    'status': row.get('status', ''),
                    'detail': row.get('injury_detail', ''),
                    'note': row.get('availability_note', ''),
                })
        total_inj = sum(len(v) for v in result['injuries'].values())
        logger.info(f"Injuries: loaded {total_inj} entries across {len(result['injuries'])} teams")

    # --- DraftKings futures (full 68-team file) ---
    futures_path = os.path.join(bundle_dir, 'draftkings_futures_full_2026.csv')
    if not os.path.exists(futures_path):
        # Fall back to partial file
        futures_path = os.path.join(bundle_dir, 'draftkings_futures_partial_2026.csv')
    if os.path.exists(futures_path):
        result['futures'] = {}
        with open(futures_path, 'r', encoding='utf-8') as f:
            for row in csv.DictReader(f):
                ct = row.get('canonical_team', '')
                team_id = resolver.resolve(ct)
                if not team_id:
                    logger.warning(f"Futures: could not resolve '{ct}'")
                    continue
                result['futures'][team_id] = {
                    'dk_title_american': _safe_int(row.get('dk_title_american')),
                    'dk_title_implied_prob': _safe_float(row.get('dk_title_implied_prob')),
                    'dk_make_final_four_american': _safe_int(row.get('dk_make_final_four_american')),
                    'dk_make_final_four_implied_prob': _safe_float(row.get('dk_make_final_four_implied_prob')),
                    'dk_elite_eight_american': _safe_int(row.get('dk_elite_eight_american')),
                    'dk_elite_eight_implied_prob': _safe_float(row.get('dk_elite_eight_implied_prob')),
                    'dk_sweet_sixteen_american': _safe_int(row.get('dk_sweet_sixteen_american')),
                    'dk_sweet_sixteen_implied_prob': _safe_float(row.get('dk_sweet_sixteen_implied_prob')),
                    'dk_next_game_american': _safe_int(row.get('dk_next_game_american')),
                    'dk_next_game_implied_prob': _safe_float(row.get('dk_next_game_implied_prob')),
                }
        with_title = sum(1 for v in result['futures'].values() if v.get('dk_title_implied_prob') is not None)
        logger.info(f"Futures: loaded {len(result['futures'])} teams ({with_title} with title odds)")

    return result


def merge_team(team_id, bracket, rankings, team_page, schedule, s_curve,
               ats, road_splits, external, entity_map_entry):
    """Merge all data sources for a single team."""
    merged = {}
    provenance = []

    # Identity from entity_map (authoritative)
    merged['team_id'] = team_id
    merged['team_name'] = entity_map_entry['team_name']
    merged['full_name'] = entity_map_entry['full_name']
    merged['conference'] = entity_map_entry['conference']
    merged['seed'] = entity_map_entry['seed']
    merged['region'] = entity_map_entry['region']
    merged['play_in_flag'] = entity_map_entry.get('play_in_flag', False)
    merged['play_in_opponent'] = entity_map_entry.get('play_in_opponent')
    merged['play_in_group'] = entity_map_entry.get('play_in_group')
    provenance.append('entity_map')

    # Bracket (validation, should match entity_map)
    if team_id in bracket:
        provenance.append('pdf_p59')

    # Rankings from pages 9-10
    rank_data = rankings.get(team_id, {})
    if rank_data:
        for key in ['avg', 'bpi', 'em', 'kpi', 'net', 'pom', 'sor', 'tr', 'wab_t', 'wab_n']:
            merged[f'rank_{key}'] = rank_data.get(key)
        provenance.append('pdf_p9_10')

    # Team page data
    if team_page:
        page_num = team_page.get('pdf_summary_page', '?')
        provenance.append(f'pdf_p{page_num}')

        # Header rankings (cross-validate with pages 9-10)
        header = team_page.get('header', {})
        if header and header.get('header_rankings'):
            merged['header_rankings'] = header['header_rankings']

        # Record
        record = team_page.get('record', {})
        if record:
            merged['record'] = record.get('overall')
            merged['record_conf'] = record.get('conference')
            merged['record_home'] = record.get('home')
            merged['record_road'] = record.get('road')
            merged['ppg'] = record.get('ppg')
            merged['ppg_opp'] = record.get('ppg_opp')
            merged['close_game_record'] = record.get('close_game_record')
            merged['ncaa_wab_rank'] = record.get('ncaa_wab_rank')
            merged['torvik_wab_rank'] = record.get('torvik_wab_rank')
            merged['avg_opp_torvik_nonconf'] = record.get('avg_opp_torvik_nonconf')
            merged['avg_opp_torvik_conf'] = record.get('avg_opp_torvik_conf')

        # Efficiency (highest priority)
        eff = team_page.get('efficiency', {})
        if eff:
            merged['poss'] = eff.get('poss')
            merged['adj_off_eff'] = eff.get('adj_off_eff')
            merged['adj_def_eff'] = eff.get('adj_def_eff')
            merged['turnover_pct'] = eff.get('turnover_pct')
            merged['force_to_pct'] = eff.get('force_to_pct')
            merged['off_reb_pct'] = eff.get('off_reb_pct')
            merged['opp_oreb_pct'] = eff.get('opp_oreb_pct')
            # National ranks
            merged['poss_rank'] = eff.get('poss_rank')
            merged['adj_off_eff_rank'] = eff.get('adj_off_eff_rank')
            merged['adj_def_eff_rank'] = eff.get('adj_def_eff_rank')
            merged['turnover_pct_rank'] = eff.get('turnover_pct_rank')
            merged['force_to_pct_rank'] = eff.get('force_to_pct_rank')
            merged['off_reb_pct_rank'] = eff.get('off_reb_pct_rank')
            merged['opp_oreb_pct_rank'] = eff.get('opp_oreb_pct_rank')

        # Shooting
        shooting = team_page.get('shooting', {})
        if shooting:
            for side in ['offense', 'defense']:
                side_data = shooting.get(side, {})
                for key, val in side_data.items():
                    merged[f'shooting_{side}_{key}'] = val

        # % of Points
        pct_pts = team_page.get('pct_of_points', {})
        if pct_pts:
            for key, val in pct_pts.items():
                merged[key] = val

        # Players
        players = team_page.get('players', [])
        merged['player_count'] = len(players)
        merged['players'] = players

        # Game log summary
        game_log = team_page.get('game_log', [])
        merged['games_extracted'] = len(game_log)

    # Schedule lines
    sched = schedule.get(team_id, {})
    if sched:
        merged['r1_spread'] = sched.get('spread')
        merged['r1_moneyline_fav'] = sched.get('moneyline_fav')
        merged['r1_moneyline_dog'] = sched.get('moneyline_dog')
        merged['r1_total'] = sched.get('total')
        merged['r1_tbd'] = sched.get('tbd', False)
        merged['r1_favorite_team'] = sched.get('favorite_team')
        merged['r1_opponent_id'] = sched.get('lower_seed_team') if sched.get('higher_seed_team') == team_id else sched.get('higher_seed_team')
        provenance.append('pdf_p5_6')

    # S-Curve
    sc = s_curve.get(team_id, {})
    if sc:
        merged['s_diff'] = sc.get('s_diff')
        merged['expected_s_curve'] = sc.get('expected_s_curve')
        merged['actual_s_curve'] = sc.get('actual_s_curve')
        provenance.append('pdf_p11')

    # ATS records (Tier 4)
    ats_data = ats.get(team_id, {})
    if ats_data:
        merged['ats_record'] = ats_data.get('ats_record')
        merged['ou_record'] = ats_data.get('ou_record')
        provenance.append('pdf_p54')

    # Road splits
    road = road_splits.get(team_id, {})
    if road:
        merged['road_off_home'] = road.get('offense_home')
        merged['road_off_road'] = road.get('offense_road')
        merged['road_off_diff'] = road.get('offense_diff')
        merged['road_def_home'] = road.get('defense_home')
        merged['road_def_road'] = road.get('defense_road')
        merged['road_def_diff'] = road.get('defense_diff')
        provenance.append('pdf_p57_58')

    # --- External bundle: Torvik ratings (authoritative values) ---
    torvik = external.get('torvik', {}).get(team_id, {})
    if torvik:
        merged['torvik_adjoe'] = torvik.get('torvik_adjoe')
        merged['torvik_adjde'] = torvik.get('torvik_adjde')
        merged['torvik_barthag'] = torvik.get('torvik_barthag')
        merged['torvik_adjt'] = torvik.get('torvik_adjt')
        merged['torvik_sos'] = torvik.get('torvik_sos')
        merged['torvik_ncsos'] = torvik.get('torvik_ncsos')
        merged['torvik_wab_value'] = torvik.get('torvik_wab')
        merged['torvik_rank_external'] = torvik.get('torvik_rank')
        # Use external Torvik efficiency as authoritative over PDF if available
        if torvik.get('torvik_adjoe') is not None:
            merged['adj_off_eff'] = torvik['torvik_adjoe']
        if torvik.get('torvik_adjde') is not None:
            merged['adj_def_eff'] = torvik['torvik_adjde']
        if torvik.get('torvik_adjt') is not None:
            merged['poss'] = torvik['torvik_adjt']
        provenance.append('external_torvik')

    # --- External bundle: ESPN BPI (partial, top-30 have full metrics) ---
    bpi = external.get('bpi', {}).get(team_id, {})
    if bpi:
        merged['espn_bpi_value'] = bpi.get('espn_bpi')
        merged['espn_bpi_off'] = bpi.get('espn_bpi_off')
        merged['espn_bpi_def'] = bpi.get('espn_bpi_def')
        merged['espn_bpi_rank_external'] = bpi.get('espn_bpi_rank')
        merged['espn_bpi_metrics_available'] = bpi.get('espn_bpi_metrics_available', False)
        provenance.append('external_espn_bpi')

    # --- External bundle: DraftKings futures ---
    futures = external.get('futures', {}).get(team_id, {})
    if futures:
        merged['dk_title_american'] = futures.get('dk_title_american')
        merged['dk_title_implied_prob'] = futures.get('dk_title_implied_prob')
        merged['dk_make_ff_implied_prob'] = futures.get('dk_make_final_four_implied_prob')
        merged['dk_elite_eight_implied_prob'] = futures.get('dk_elite_eight_implied_prob')
        merged['dk_sweet_sixteen_implied_prob'] = futures.get('dk_sweet_sixteen_implied_prob')
        merged['dk_next_game_implied_prob'] = futures.get('dk_next_game_implied_prob')
        provenance.append('external_dk_futures')

    # --- External bundle: Injuries (media snapshot) ---
    injuries = external.get('injuries', {}).get(team_id, [])
    if injuries:
        merged['injury_flags'] = injuries
        merged['has_injury_concern'] = any(
            inj['status'] in ('out', 'out_indefinitely', 'questionable_or_day_to_day')
            for inj in injuries
        )
        provenance.append('external_injuries')

    merged['provenance'] = provenance
    return merged


def main():
    ensure_dirs()
    logger.info("Starting merge and normalize...")

    entity_map = load_entity_map()
    resolver = EntityResolver()

    # Load all source data
    bracket = load_bracket()
    rankings = load_rankings()
    schedule = load_schedule_lines()
    s_curve = load_s_curve()
    ats = load_ats_records()
    road_splits_data = load_road_splits()
    external = load_external_bundle(resolver)

    logger.info(f"Loaded: bracket={len(bracket)}, rankings={len(rankings)}, "
                f"schedule={len(schedule)}, s_curve={len(s_curve)}, "
                f"ats={len(ats)}, road_splits={len(road_splits_data)}, "
                f"torvik={len(external.get('torvik', {}))}, "
                f"bpi={len(external.get('bpi', {}))}, "
                f"injuries={len(external.get('injuries', {}))}")

    # Merge for each team
    merged_teams = []
    join_failures = []

    for team_entry in entity_map['teams']:
        team_id = team_entry['team_id']
        team_page = load_team_page(team_id)

        if team_page is None:
            logger.warning(f"No team page JSON for {team_id}")
            join_failures.append(team_id)

        merged = merge_team(
            team_id, bracket, rankings, team_page, schedule,
            s_curve, ats, road_splits_data, external, team_entry
        )
        merged_teams.append(merged)

    # Validate
    if len(merged_teams) != 68:
        logger.warning(f"Expected 68 merged teams, got {len(merged_teams)}")

    ids = [t['team_id'] for t in merged_teams]
    dups = set(x for x in ids if ids.count(x) > 1)
    if dups:
        logger.error(f"Duplicate team_ids in merge: {dups}")

    if join_failures:
        logger.warning(f"Join failures (no team page): {join_failures}")

    # Cross-validate rankings
    cross_val_issues = 0
    for team in merged_teams:
        header_ranks = team.get('header_rankings', {})
        if header_ranks:
            for sys_name in ['bpi', 'em', 'kpi', 'net', 'pom', 'sor']:
                p910_val = team.get(f'rank_{sys_name}')
                header_val = header_ranks.get(sys_name)
                if p910_val and header_val and p910_val != header_val:
                    logger.warning(f"[{team['team_id']}] Rank mismatch for {sys_name}: "
                                   f"p9-10={p910_val}, header={header_val}")
                    cross_val_issues += 1

    # Write output
    out_path = project_path('data', 'raw', 'teams_merged.jsonl')
    write_jsonl(merged_teams, out_path)

    logger.info(f"Stage 6 complete. Output: {out_path}. Teams: {len(merged_teams)}. "
                f"Join failures: {len(join_failures)}. Cross-val issues: {cross_val_issues}.")


if __name__ == "__main__":
    main()
