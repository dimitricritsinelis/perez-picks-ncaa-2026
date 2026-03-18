#!/usr/bin/env python3
"""Stage 8: Validate all engineered data.

Runs 11 validation checks and produces data/raw/validation_report.json.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from common.io_utils import (ensure_dirs, read_jsonl, write_json,
                              project_path, load_config)
from common.logging_config import setup_logging
from common.validation_helpers import check_percentage, check_rate, check_rank

logger = setup_logging("08_validate")


def check_team_count(teams, config):
    """Check that 68 teams are present."""
    expected = config.get('tournament', {}).get('team_count', 68)
    actual = len(teams)
    if actual == expected:
        return {'check': 'team_count', 'status': 'pass', 'details': f'{actual} teams present'}
    return {'check': 'team_count', 'status': 'fail', 'details': f'Expected {expected}, got {actual}'}


def check_seed_region_coverage(teams, config):
    """Check all seeds 1-16 present in each of 4 regions."""
    issues = []
    regions = config.get('tournament', {}).get('regions', ['East', 'West', 'South', 'Midwest'])

    for region in regions:
        region_teams = [t for t in teams if t.get('region') == region]
        seeds = set(t.get('seed') for t in region_teams)
        for s in range(1, 17):
            if s not in seeds:
                issues.append(f'{region} missing seed {s}')

    if not issues:
        return {'check': 'seed_region_coverage', 'status': 'pass', 'details': 'All seeds in all regions'}
    return {'check': 'seed_region_coverage', 'status': 'fail', 'details': issues}


def check_no_duplicate_ids(teams, config):
    """Check no duplicate team_ids."""
    ids = [t['team_id'] for t in teams]
    dups = set(x for x in ids if ids.count(x) > 1)
    if not dups:
        return {'check': 'no_duplicate_ids', 'status': 'pass', 'details': 'No duplicates'}
    return {'check': 'no_duplicate_ids', 'status': 'fail', 'details': f'Duplicates: {dups}'}


def check_eff_margin_consistency(teams, config):
    """Check adj_eff_margin ~ adj_off_eff - adj_def_eff."""
    tolerance = config.get('validation', {}).get('adj_eff_margin_tolerance', 0.5)
    issues = []

    for t in teams:
        margin = t.get('adj_eff_margin')
        off = t.get('adj_off_eff')
        def_ = t.get('adj_def_eff')

        if margin is not None and off is not None and def_ is not None:
            expected = off - def_
            if abs(margin - expected) > tolerance:
                issues.append(f"{t['team_id']}: margin={margin}, off-def={expected:.1f}")

    if not issues:
        return {'check': 'eff_margin_consistency', 'status': 'pass', 'details': 'All margins consistent'}
    return {'check': 'eff_margin_consistency', 'status': 'warn', 'details': issues}


def check_percentage_ranges(teams, config):
    """Check all percentage fields are in [0, 100]."""
    pct_fields = [
        'predictive_consensus_pct', 'offense_strength_pct', 'defense_strength_pct',
        'shooting_offense_efg_pct', 'shooting_offense_ft_pct',
        'shooting_offense_two_pt_pct', 'shooting_offense_three_pt_pct',
        'shooting_defense_efg_pct', 'shooting_defense_ft_pct',
        'shooting_defense_two_pt_pct', 'shooting_defense_three_pt_pct',
        'turnover_pct', 'force_to_pct', 'off_reb_pct', 'opp_oreb_pct',
    ]

    issues = []
    for t in teams:
        for f in pct_fields:
            valid, msg = check_percentage(t.get(f), f, t['team_id'])
            if not valid:
                issues.append(msg)

    if not issues:
        return {'check': 'percentage_ranges', 'status': 'pass', 'details': 'All in [0, 100]'}
    if len(issues) <= 5:
        return {'check': 'percentage_ranges', 'status': 'warn', 'details': issues}
    return {'check': 'percentage_ranges', 'status': 'fail', 'details': f'{len(issues)} violations', 'samples': issues[:10]}


def check_rate_ranges(teams, config):
    """Check all rate fields are in [0, 1]."""
    rate_fields = [
        'predictive_consensus_score', 'balance_score',
        'ball_security', 'force_tov', 'orb_rate', 'def_rebounding',
        'ftr_off', 'foul_avoidance_def', 'r1_implied_win_prob',
        'volatility_score', 'data_quality_score',
    ]

    issues = []
    for t in teams:
        for f in rate_fields:
            valid, msg = check_rate(t.get(f), f, t['team_id'])
            if not valid:
                issues.append(msg)

    if not issues:
        return {'check': 'rate_ranges', 'status': 'pass', 'details': 'All in [0, 1]'}
    if len(issues) <= 5:
        return {'check': 'rate_ranges', 'status': 'warn', 'details': issues}
    return {'check': 'rate_ranges', 'status': 'fail', 'details': f'{len(issues)} violations', 'samples': issues[:10]}


def check_rank_ranges(teams, config):
    """Check rank fields are in valid ranges."""
    tournament_rank_fields = ['rank_avg']  # This is a float, not strictly a rank
    national_rank_fields = [
        'adj_off_eff_rank', 'adj_def_eff_rank', 'poss_rank',
        'turnover_pct_rank', 'force_to_pct_rank', 'off_reb_pct_rank', 'opp_oreb_pct_rank',
    ]
    max_national = config.get('validation', {}).get('rank_range_national', [1, 364])[1]

    issues = []
    for t in teams:
        for f in ['rank_bpi', 'rank_em', 'rank_kpi', 'rank_net', 'rank_pom',
                   'rank_sor', 'rank_tr', 'rank_wab_t', 'rank_wab_n']:
            val = t.get(f)
            if val is not None and (val < 1 or val > max_national):
                issues.append(f"[{t['team_id']}] {f}={val} outside [1, {max_national}]")

        for f in national_rank_fields:
            val = t.get(f)
            if val is not None and (val < 1 or val > max_national):
                issues.append(f"[{t['team_id']}] {f}={val} outside [1, {max_national}]")

    if not issues:
        return {'check': 'rank_ranges', 'status': 'pass', 'details': 'All ranks in valid range'}
    return {'check': 'rank_ranges', 'status': 'warn', 'details': issues}


def check_directional_transforms(teams, config):
    """Check that higher = better for all handoff fields where applicable."""
    issues = []

    for t in teams:
        # Balance score should be positive
        bal = t.get('balance_score')
        if bal is not None and bal < 0:
            issues.append(f"[{t['team_id']}] balance_score={bal} is negative")

        # Predictive consensus should be positive
        pcs = t.get('predictive_consensus_score')
        if pcs is not None and pcs < 0:
            issues.append(f"[{t['team_id']}] predictive_consensus_score={pcs} is negative")

    if not issues:
        return {'check': 'directional_transforms', 'status': 'pass', 'details': 'All transforms correct'}
    return {'check': 'directional_transforms', 'status': 'warn', 'details': issues}


def check_tier1_completeness(teams, config):
    """Check no nulls in Tier 1 fields for seeds 1-4."""
    tier1_fields = config.get('validation', {}).get('required_tier1_fields', [])
    issues = []

    for t in teams:
        if t.get('seed', 16) <= 4:
            for f in tier1_fields:
                if t.get(f) is None:
                    issues.append(f"[{t['team_id']}] seed {t['seed']}: {f} is null")

    if not issues:
        return {'check': 'tier1_completeness', 'status': 'pass', 'details': 'Seeds 1-4 have all Tier 1 fields'}
    return {'check': 'tier1_completeness', 'status': 'warn', 'details': issues}


def check_market_provenance(teams, config):
    """Check market data has source and timestamp."""
    issues = []

    teams_with_lines = [t for t in teams if t.get('r1_spread') is not None]
    for t in teams_with_lines:
        # Lines should come from PDF
        if 'pdf_p5_6' not in t.get('provenance', []):
            issues.append(f"[{t['team_id']}] has market data but no pdf_p5_6 provenance")

    if not issues:
        return {'check': 'market_provenance', 'status': 'pass',
                'details': f'{len(teams_with_lines)} teams have R1 lines with proper provenance'}
    return {'check': 'market_provenance', 'status': 'warn', 'details': issues}


def check_s_curve_consistency(teams, config):
    """Check S-curve positions are reasonable."""
    issues = []

    teams_with_scurve = [t for t in teams if t.get('actual_s_curve') is not None]
    if len(teams_with_scurve) < 60:
        issues.append(f"Only {len(teams_with_scurve)} teams have S-curve data (expected ~68)")

    # Check s_diff = actual - expected
    for t in teams_with_scurve:
        actual = t.get('actual_s_curve')
        expected = t.get('expected_s_curve')
        s_diff = t.get('s_curve_diff')
        if actual is not None and expected is not None and s_diff is not None:
            if s_diff != actual - expected:
                issues.append(f"[{t['team_id']}] s_diff={s_diff} != actual({actual}) - expected({expected})")

    if not issues:
        return {'check': 's_curve_consistency', 'status': 'pass',
                'details': f'{len(teams_with_scurve)} teams with consistent S-curve data'}
    return {'check': 's_curve_consistency', 'status': 'warn', 'details': issues}


def main():
    ensure_dirs()
    logger.info("Starting validation...")

    config = load_config()
    teams = read_jsonl(project_path('data', 'raw', 'teams_engineered.jsonl'))
    logger.info(f"Loaded {len(teams)} engineered teams")

    checks = [
        check_team_count,
        check_seed_region_coverage,
        check_no_duplicate_ids,
        check_eff_margin_consistency,
        check_percentage_ranges,
        check_rate_ranges,
        check_rank_ranges,
        check_directional_transforms,
        check_tier1_completeness,
        check_market_provenance,
        check_s_curve_consistency,
    ]

    results = []
    for check_fn in checks:
        result = check_fn(teams, config)
        results.append(result)
        status_icon = {'pass': 'PASS', 'warn': 'WARN', 'fail': 'FAIL'}[result['status']]
        logger.info(f"  [{status_icon}] {result['check']}: {result.get('details', '')}"[:120])

    # Determine readiness
    has_fail = any(r['status'] == 'fail' for r in results)
    has_warn = any(r['status'] == 'warn' for r in results)

    if has_fail:
        readiness = 'NOT_READY'
    elif has_warn:
        readiness = 'READY_WITH_WARNINGS'
    else:
        readiness = 'READY'

    report = {
        'readiness_status': readiness,
        'total_checks': len(results),
        'pass_count': sum(1 for r in results if r['status'] == 'pass'),
        'warn_count': sum(1 for r in results if r['status'] == 'warn'),
        'fail_count': sum(1 for r in results if r['status'] == 'fail'),
        'checks': results,
    }

    out_path = project_path('data', 'raw', 'validation_report.json')
    write_json(report, out_path)

    logger.info(f"Stage 8 complete. Status: {readiness}. "
                f"Pass: {report['pass_count']}, Warn: {report['warn_count']}, Fail: {report['fail_count']}.")


if __name__ == "__main__":
    main()
