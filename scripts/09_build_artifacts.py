#!/usr/bin/env python3
"""Stage 9: Build output artifacts.

Generates 6 artifacts in data/output/:
1. source_manifest.json
2. field_dictionary.json
3. teams_master.jsonl
4. decision_config.json
5. validation_report.json
6. prompt2_handoff.json
"""

import os
import sys
import shutil
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(__file__))
from common.io_utils import (ensure_dirs, read_json, read_jsonl, write_json,
                              write_jsonl, project_path, load_config)
from common.logging_config import setup_logging

logger = setup_logging("09_build_artifacts")


def build_source_manifest():
    """Build source_manifest.json listing all sources used."""
    sources = [
        {
            "source_id": "pdf_tournament_guide",
            "filename": "2026 NCAA Tournament Guide.pdf",
            "type": "pdf",
            "author": "Matt Eisenberg (@Matteise)",
            "upstream": ["Bart Torvik", "KenPom", "ESPN BPI", "EvanMiya",
                         "NCAA NET", "KPI", "Strength of Record", "VSIN/DraftKings"],
            "pages_used": {
                "bracket": [3, 59],
                "rankings": [9, 10],
                "team_pages": "62-200",
                "schedule_lines": [5, 6],
                "s_curve": [11],
                "ats_records": [54],
                "road_splits": [57, 58],
                "stat_leaders": "12-17"
            },
            "pages_excluded": "18-53 (historical trends), 201-246 (conference standings)",
            "status": "used"
        },
        {
            "source_id": "entity_map",
            "filename": "entity_map.json",
            "type": "json",
            "description": "Pre-built canonical team identity map with aliases and PDF page numbers",
            "status": "used"
        },
        {
            "source_id": "config",
            "filename": "config.yaml",
            "type": "yaml",
            "description": "Pipeline configuration: tier weights, thresholds, validation rules",
            "status": "used"
        }
    ]

    # Check for external CSVs
    ext_dir = project_path('data', 'external')
    if os.path.exists(ext_dir):
        for f in os.listdir(ext_dir):
            if f.endswith('.csv'):
                sources.append({
                    "source_id": f"external_{f}",
                    "filename": f"data/external/{f}",
                    "type": "csv",
                    "status": "used"
                })

    return {
        "extraction_timestamp": datetime.now(timezone.utc).isoformat(),
        "sources": sources,
        "rejected_sources": [
            {"type": "web_api", "reason": "Network egress restricted to package registries only"},
            {"type": "historical_trends", "reason": "Tier 4 / Excluded from decision-driving features (pages 18-53)"},
        ]
    }


def build_field_dictionary():
    """Build field_dictionary.json with canonical field definitions."""
    fields = {
        # Identifiers
        "team_id": {"tier": "identifier", "type": "string", "description": "Canonical team identifier"},
        "team_name": {"tier": "identifier", "type": "string", "description": "Display name"},
        "seed": {"tier": "identifier", "type": "int", "range": "1-16", "description": "Tournament seed"},
        "region": {"tier": "identifier", "type": "string", "description": "Tournament region"},
        "conference": {"tier": "identifier", "type": "string", "description": "Conference affiliation"},
        "play_in_flag": {"tier": "identifier", "type": "bool", "description": "First Four participant"},
        "record": {"tier": "identifier", "type": "string", "description": "Season record (W-L)"},

        # Tier 1
        "predictive_consensus_score": {"tier": 1, "type": "float", "range": "0-1", "higher_is_better": True,
            "formula": "median(percentile for each ranking system)", "components": "BPI,EM,KPI,NET,POM,SOR,TR,WAB-T,WAB-N,AVG"},
        "predictive_consensus_pct": {"tier": 1, "type": "float", "range": "0-100", "higher_is_better": True,
            "formula": "predictive_consensus_score * 100"},
        "adj_off_eff": {"tier": 1, "type": "float", "range": "90-140", "higher_is_better": True,
            "description": "Adjusted offensive efficiency (points per 100 possessions)"},
        "adj_def_eff": {"tier": 1, "type": "float", "range": "80-130", "higher_is_better": False,
            "description": "Adjusted defensive efficiency (lower = better)"},
        "adj_eff_margin": {"tier": 1, "type": "float", "higher_is_better": True,
            "formula": "adj_off_eff - adj_def_eff"},
        "balance_score": {"tier": 1, "type": "float", "range": "0-1", "higher_is_better": True,
            "formula": "min(offense_strength_pct, defense_strength_pct)"},
        "r1_implied_win_prob": {"tier": 1, "type": "float", "range": "0-1", "higher_is_better": True,
            "formula": "de-vigged moneyline probability for R1 matchup"},
        "market_power_score": {"tier": 1, "type": "float", "range": "0-1", "higher_is_better": True,
            "description": "Null without futures data. Only R1 implied prob available."},

        # Tier 2
        "efg_off": {"tier": 2, "type": "float", "range": "0-100", "higher_is_better": True,
            "description": "Effective FG% offense"},
        "efg_def": {"tier": 2, "type": "float", "range": "0-100", "higher_is_better": False,
            "description": "Effective FG% defense (lower = better)"},
        "ball_security": {"tier": 2, "type": "float", "range": "0-1", "higher_is_better": True,
            "formula": "1 - turnover_pct/100"},
        "force_tov": {"tier": 2, "type": "float", "range": "0-1", "higher_is_better": True,
            "formula": "force_to_pct/100"},
        "orb_rate": {"tier": 2, "type": "float", "range": "0-1", "higher_is_better": True,
            "formula": "off_reb_pct/100"},
        "def_rebounding": {"tier": 2, "type": "float", "range": "0-1", "higher_is_better": True,
            "formula": "1 - opp_oreb_pct/100"},
        "ftr_off": {"tier": 2, "type": "float", "range": "0-1", "higher_is_better": True,
            "formula": "fta_fga_pct/100"},
        "foul_avoidance_def": {"tier": 2, "type": "float", "range": "0-1", "higher_is_better": True,
            "formula": "1 - opp_fta_fga_pct/100"},

        # Tier 3
        "three_pa_rate_off": {"tier": 3, "type": "float", "description": "3PA/FGA% offense"},
        "three_pa_rate_def": {"tier": 3, "type": "float", "description": "3PA/FGA% defense"},
        "tempo": {"tier": 3, "type": "float", "description": "Possessions per game"},
        "pct_pts_paint_off": {"tier": 3, "type": "float", "description": "% of points in paint (offense)"},
        "pct_pts_fastbreak_off": {"tier": 3, "type": "float", "description": "% of points from fast break (offense)"},
        "s_curve_diff": {"tier": 3, "type": "int", "description": "S-Curve positioning difference (positive = underseeded)"},
        "underseeded_flag": {"tier": 3, "type": "bool"},
        "overseeded_flag": {"tier": 3, "type": "bool"},

        # Tier 4
        "experience_index": {"tier": 4, "type": "float", "range": "1-5", "higher_is_better": True,
            "formula": "MPG-weighted average of year (FR=1..GR=5)"},
        "minutes_concentration": {"tier": 4, "type": "float", "range": "0-1",
            "description": "Top 3 players' MPG share"},
        "close_game_record": {"tier": 4, "type": "string"},
        "home_road_off_diff": {"tier": 4, "type": "float"},
        "home_road_def_diff": {"tier": 4, "type": "float"},

        # Derived
        "title_candidate_score": {"tier": "derived", "type": "float", "range": "0-1",
            "formula": "weighted(predictive, balance, defense, market)"},
        "deep_run_score": {"tier": "derived", "type": "float", "range": "0-1"},
        "volatility_score": {"tier": "derived", "type": "float", "range": "0-1",
            "description": "Higher = more volatile"},
        "favorite_fragility_score": {"tier": "derived", "type": "float", "range": "0-1",
            "description": "Seeds 1-6 only. Higher = more fragile."},

        # Quality
        "data_quality_score": {"tier": "quality", "type": "float", "range": "0-1"},
        "missing_critical_count": {"tier": "quality", "type": "int"},
        "uncertainty_flags": {"tier": "quality", "type": "list"},
        "provenance_summary": {"tier": "quality", "type": "list"},
    }
    return fields


def round_val(v, decimals=3):
    """Round numeric values for compact output."""
    if v is None:
        return None
    if isinstance(v, bool):
        return v
    if isinstance(v, float):
        return round(v, decimals)
    return v


def build_handoff(teams, validation_report, config):
    """Build compact columnar prompt2_handoff.json.

    Format: columns defined once, teams as arrays of values.
    Only essential decision-driving fields included (~40 fields).
    Target: ~7K tokens for the full handoff.
    """
    # Essential columns in output order. Each tuple: (output_name, source_key, round_decimals)
    COLUMNS = [
        # Identifiers
        ('team_id', 'team_id', None),
        ('name', 'team_name', None),
        ('seed', 'seed', None),
        ('region', 'region', None),
        ('conf', 'conference', None),
        ('record', 'record', None),
        ('play_in', 'play_in_flag', None),
        # Tier 1 — Predictive + Market
        ('consensus_pct', 'predictive_consensus_pct', 1),
        ('adj_oe', 'adj_off_eff', 1),
        ('adj_de', 'adj_def_eff', 1),
        ('adj_margin', 'adj_eff_margin', 1),
        ('balance', 'balance_score', 3),
        ('r1_win_prob', 'r1_implied_win_prob', 3),
        ('mkt_power', 'market_power_score', 3),
        # Tier 2 — Four Factors
        ('efg_o', 'shooting_offense_efg_pct', 1),
        ('efg_d', 'shooting_defense_efg_pct', 1),
        ('ball_sec', 'ball_security', 3),
        ('force_to', 'force_tov', 3),
        ('orb', 'orb_rate', 3),
        ('def_reb', 'def_rebounding', 3),
        ('ftr', 'ftr_off', 3),
        ('foul_avoid', 'foul_avoidance_def', 3),
        # Tier 3 — Style
        ('three_pa_rate', 'shooting_offense_three_pa_fga_pct', 1),
        ('tempo', 'poss', 1),
        ('paint_pct', 'pct_pts_paint_off', 1),
        ('s_diff', 's_curve_diff', None),
        ('underseeded', 'underseeded_flag', None),
        ('overseeded', 'overseeded_flag', None),
        # Tier 4 — Context
        ('exp_idx', 'experience_index', 2),
        ('volatility', 'volatility_score', 3),
        # Derived composites
        ('title_score', 'title_candidate_score', 3),
        ('deep_run', 'deep_run_score', 3),
        ('fragility', 'favorite_fragility_score', 3),
        # Market — DraftKings futures
        ('dk_title_prob', 'dk_title_implied_prob', 4),
        ('dk_ff_prob', 'dk_make_ff_implied_prob', 4),
        # External enrichment
        ('barthag', 'torvik_barthag', 3),
        ('sos', 'torvik_sos', 3),
        # Injury / Quality
        ('injured', 'has_injury_concern', None),
        ('injury_detail', 'injury_flags', None),
        ('quality', 'data_quality_score', 2),
        ('flags', 'uncertainty_flags', None),
    ]

    columns = [c[0] for c in COLUMNS]

    # Build team arrays
    team_arrays = []
    for team in teams:
        row = []
        for col_name, src_key, decimals in COLUMNS:
            val = team.get(src_key)
            if decimals is not None:
                val = round_val(val, decimals)
            # Compact injury_flags: just player:status pairs
            if col_name == 'injury_detail' and val:
                val = [{p['player']: p['status']} for p in val]
            # Compact uncertainty_flags: skip if empty
            if col_name == 'flags' and not val:
                val = None
            row.append(val)
        team_arrays.append(row)

    # Sort by seed then region for readability
    seed_idx = columns.index('seed')
    region_idx = columns.index('region')
    region_order = {'East': 0, 'West': 1, 'South': 2, 'Midwest': 3}
    team_arrays.sort(key=lambda r: (r[seed_idx] or 99, region_order.get(r[region_idx], 9)))

    has_futures = any(team.get('dk_title_implied_prob') is not None for team in teams)

    handoff = {
        "meta": {
            "tournament": "2026 NCAA Men's Basketball Tournament",
            "season": "2025-26",
            "extracted": datetime.now(timezone.utc).isoformat(),
            "status": validation_report.get('readiness_status', 'UNKNOWN'),
            "teams": len(team_arrays),
            "fields": len(columns),
            "format": "columnar — columns array defines field names, teams array contains value arrays in same order",
            "sources": "PDF (246-page tournament guide) + Torvik live ratings + ESPN BPI (top-30) + DraftKings futures + injury reports",
            "market_scope": "R1 lines from PDF + DraftKings futures (title/FF) for all 68 teams" if has_futures else "R1 lines from PDF only",
        },
        "global_priors": {
            "round_adjustments": config.get('decision_config', {}).get('round_adjustments', {}),
            "champion_viability": "consensus_pct>=70, balance>=0.50, defense_pct>=40. Soft filters.",
            "upset_policy": "No fixed quotas. Require composite case (consensus + market + matchup edge). Penalize volatile-only upsets.",
            "injuries": "Duke: Foster OUT (foot surgery), Ngongba questionable. TTU: Toppin OUT (ACL). Gonzaga: Huff OUT (knee). UNC: Wilson OUT (thumb).",
        },
        "decision_config": config.get('decision_config', {}),
        "columns": columns,
        "teams": team_arrays,
    }

    return handoff


def add_bracket_structure(handoff):
    """Add R1 matchups and First Four structure to the handoff."""
    # Load bracket and schedule lines
    bracket = read_json(project_path('data', 'raw', 'bracket.json'))
    schedule = read_json(project_path('data', 'raw', 'schedule_lines.json'))

    # First Four
    handoff['first_four'] = bracket.get('first_four', [])

    # R1 matchups as compact columnar
    matchup_cols = ['higher_seed_team', 'lower_seed_team', 'region', 'spread', 'ml_fav', 'ml_dog', 'total', 'tbd']
    matchup_rows = []
    for m in schedule.get('matchups', []):
        # Determine region from teams in handoff
        region = None
        for t_arr in handoff['teams']:
            tid_idx = handoff['columns'].index('team_id')
            reg_idx = handoff['columns'].index('region')
            if t_arr[tid_idx] == m.get('higher_seed_team'):
                region = t_arr[reg_idx]
                break

        matchup_rows.append([
            m.get('higher_seed_team'),
            m.get('lower_seed_team'),
            region,
            m.get('spread'),
            m.get('moneyline_fav'),
            m.get('moneyline_dog'),
            m.get('total'),
            m.get('tbd', False),
        ])

    # Sort by region then seed
    region_order = {'East': 0, 'West': 1, 'South': 2, 'Midwest': 3}
    matchup_rows.sort(key=lambda r: (region_order.get(r[2], 9), abs(r[3] or 0)))

    handoff['matchup_columns'] = matchup_cols
    handoff['matchups'] = matchup_rows


def main():
    ensure_dirs()
    logger.info("Starting artifact build...")

    config = load_config()
    teams = read_jsonl(project_path('data', 'raw', 'teams_engineered.jsonl'))
    validation_report = read_json(project_path('data', 'raw', 'validation_report.json'))

    output_dir = project_path('data', 'output')
    artifacts = []

    # 1. Source manifest
    manifest = build_source_manifest()
    manifest_path = os.path.join(output_dir, 'source_manifest.json')
    write_json(manifest, manifest_path)
    artifacts.append(('source_manifest.json', os.path.getsize(manifest_path)))

    # 2. Field dictionary
    field_dict = build_field_dictionary()
    field_path = os.path.join(output_dir, 'field_dictionary.json')
    write_json(field_dict, field_path)
    artifacts.append(('field_dictionary.json', os.path.getsize(field_path)))

    # 3. Teams master (full audit)
    master_path = os.path.join(output_dir, 'teams_master.jsonl')
    write_jsonl(teams, master_path)
    artifacts.append(('teams_master.jsonl', os.path.getsize(master_path)))

    # 4. Decision config
    decision_config = config.get('decision_config', {})
    dc_path = os.path.join(output_dir, 'decision_config.json')
    write_json(decision_config, dc_path)
    artifacts.append(('decision_config.json', os.path.getsize(dc_path)))

    # 5. Validation report
    vr_path = os.path.join(output_dir, 'validation_report.json')
    write_json(validation_report, vr_path)
    artifacts.append(('validation_report.json', os.path.getsize(vr_path)))

    # 6. Prompt 2 handoff
    handoff = build_handoff(teams, validation_report, config)
    add_bracket_structure(handoff)
    handoff_path = os.path.join(output_dir, 'prompt2_handoff.json')
    write_json(handoff, handoff_path)
    artifacts.append(('prompt2_handoff.json', os.path.getsize(handoff_path)))

    # Print manifest
    logger.info("=" * 60)
    logger.info("OUTPUT MANIFEST")
    logger.info("=" * 60)
    total_size = 0
    for name, size in artifacts:
        logger.info(f"  {name:30s} {size:>10,} bytes")
        total_size += size
    logger.info(f"  {'TOTAL':30s} {total_size:>10,} bytes")
    logger.info(f"  Teams in handoff: {handoff['meta']['teams']}")
    logger.info(f"  Fields per team: {handoff['meta']['fields']}")
    logger.info(f"  Readiness: {handoff['meta']['status']}")
    logger.info("=" * 60)

    logger.info(f"Stage 9 complete. {len(artifacts)} artifacts written to {output_dir}.")


if __name__ == "__main__":
    main()
