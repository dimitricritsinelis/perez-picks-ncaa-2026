#!/usr/bin/env python3
"""Stage 7: Engineer features (7a-7k).

Computes derived scores, percentiles, and composite metrics for all 68 teams.
Outputs data/raw/teams_engineered.jsonl.
"""

import os
import sys
import re
import math
import bisect
from statistics import median

sys.path.insert(0, os.path.dirname(__file__))
from common.io_utils import ensure_dirs, read_jsonl, write_jsonl, project_path, load_config
from common.logging_config import setup_logging
from common.validation_helpers import safe_float, safe_int

logger = setup_logging("07_engineer_features")


def percentile_of(value, population, higher_is_better=True):
    """Compute percentile of value within population. Returns 0-1."""
    if value is None or not population:
        return None
    clean = sorted([v for v in population if v is not None])
    if not clean:
        return None
    pos = bisect.bisect_left(clean, value)
    pct = pos / len(clean)
    return pct if higher_is_better else (1 - pct)


def compute_population_stats(teams):
    """Compute population-level stats for percentile calculations."""
    stats = {}

    # Collect values for each key metric
    fields = {
        'adj_off_eff': [t.get('adj_off_eff') for t in teams],
        'adj_def_eff': [t.get('adj_def_eff') for t in teams],
        'poss': [t.get('poss') for t in teams],
        'turnover_pct': [t.get('turnover_pct') for t in teams],
        'force_to_pct': [t.get('force_to_pct') for t in teams],
        'off_reb_pct': [t.get('off_reb_pct') for t in teams],
        'opp_oreb_pct': [t.get('opp_oreb_pct') for t in teams],
    }

    # Shooting fields
    for side in ['offense', 'defense']:
        for metric in ['efg_pct', 'ft_pct', 'two_pt_pct', 'three_pt_pct', 'fta_fga_pct', 'three_pa_fga_pct']:
            key = f'shooting_{side}_{metric}'
            fields[key] = [t.get(key) for t in teams]

    stats['populations'] = {k: sorted([v for v in vals if v is not None]) for k, vals in fields.items()}
    return stats


# --- 7a: Predictive Consensus Score ---

def compute_predictive_consensus(team):
    """Compute predictive consensus score from ranking systems."""
    rank_fields = ['rank_bpi', 'rank_em', 'rank_kpi', 'rank_net', 'rank_pom',
                   'rank_sor', 'rank_tr', 'rank_wab_t', 'rank_wab_n', 'rank_avg']

    percentiles = []
    for field in rank_fields:
        rank = team.get(field)
        if rank is not None:
            # Rankings from pages 9-10 are national (1-364), not tournament-only.
            # Use percentile among all D1 teams (~364).
            # rank_avg is a float average, use same basis.
            total_teams = 364
            pct = max(0, 1 - (rank / total_teams))
            percentiles.append(pct)

    if not percentiles:
        return None, None, 0, None

    score = median(percentiles)
    pct = round(score * 100, 1)
    count = len(percentiles)
    spread = round(max(percentiles) - min(percentiles), 3)

    return score, pct, count, spread


# --- 7b: Market Power Score ---

def moneyline_to_prob(ml):
    """Convert American moneyline to implied probability."""
    if ml is None:
        return None
    if ml < 0:
        return abs(ml) / (abs(ml) + 100)
    else:
        return 100 / (ml + 100)


def devig_multiplicative(prob_a, prob_b):
    """De-vig using simple multiplicative method: divide each by the total.

    Reliable for all moneyline ranges including extreme values.
    Returns (fair_prob_a, fair_prob_b).
    """
    if prob_a is None or prob_b is None:
        return None, None

    total = prob_a + prob_b
    if total == 0:
        return None, None
    if total <= 1.0:
        return prob_a, prob_b

    return prob_a / total, prob_b / total


def compute_market_power(team):
    """Compute market power score from R1 moneylines.

    Uses the favorite_team field from schedule_lines to determine
    which side this team is on, rather than guessing from seed.
    """
    ml_fav = team.get('r1_moneyline_fav')
    ml_dog = team.get('r1_moneyline_dog')

    if ml_fav is None and ml_dog is None:
        return None, "no_r1_lines"

    # If we only have one side, compute from that alone
    if ml_fav is not None and ml_dog is not None:
        prob_fav = moneyline_to_prob(ml_fav)
        prob_dog = moneyline_to_prob(ml_dog)
        fair_fav, fair_dog = devig_multiplicative(prob_fav, prob_dog)
    elif ml_fav is not None:
        # Only have favorite ML; estimate with minimal vig assumption
        raw = moneyline_to_prob(ml_fav)
        fair_fav = raw / 1.05  # assume ~5% total vig
        fair_dog = 1 - fair_fav
    else:
        raw = moneyline_to_prob(ml_dog)
        fair_dog = raw / 1.05
        fair_fav = 1 - fair_dog

    # Use the favorite_team field to determine this team's side
    fav_team = team.get('r1_favorite_team')
    team_id = team.get('team_id')

    if fav_team == team_id:
        return fair_fav, "r1_favorite"
    elif fav_team is not None:
        return fair_dog, "r1_underdog"
    else:
        # Fallback: use seed as proxy (lower seed = more likely favorite)
        seed = team.get('seed', 16)
        if seed <= 8:
            return fair_fav, "r1_favorite"
        else:
            return fair_dog, "r1_underdog"


# --- 7c: Efficiency-Derived Scores ---

def compute_efficiency_scores(team, pop_stats):
    """Compute efficiency margin, offense/defense percentiles, balance score."""
    adj_off = team.get('adj_off_eff')
    adj_def = team.get('adj_def_eff')

    result = {}

    if adj_off is not None and adj_def is not None:
        result['adj_eff_margin'] = round(adj_off - adj_def, 1)
    else:
        result['adj_eff_margin'] = None

    # Percentiles among 68 teams
    off_pop = pop_stats['populations'].get('adj_off_eff', [])
    def_pop = pop_stats['populations'].get('adj_def_eff', [])

    off_pct = percentile_of(adj_off, off_pop, higher_is_better=True)
    def_pct = percentile_of(adj_def, def_pop, higher_is_better=False)  # lower = better

    result['offense_strength_pct'] = round(off_pct * 100, 1) if off_pct is not None else None
    result['defense_strength_pct'] = round(def_pct * 100, 1) if def_pct is not None else None

    if off_pct is not None and def_pct is not None:
        result['balance_score'] = round(min(off_pct, def_pct), 3)
    else:
        result['balance_score'] = None

    return result


# --- 7d: Four Factors ---

def compute_four_factors(team):
    """Compute Four Factors directional transforms."""
    result = {}

    # eFG offense (higher = better, already directional)
    result['efg_off'] = team.get('shooting_offense_efg_pct')
    # eFG defense (lower raw = better, so we report the raw value; Prompt 2 knows direction)
    result['efg_def'] = team.get('shooting_defense_efg_pct')

    # Ball security = 1 - TO_rate/100 (lower TO = better)
    to_pct = team.get('turnover_pct')
    result['ball_security'] = round(1 - to_pct / 100, 3) if to_pct is not None else None

    # Force TO (higher = better, already directional)
    result['force_tov'] = team.get('force_to_pct')
    if result['force_tov'] is not None:
        result['force_tov'] = result['force_tov'] / 100  # convert to rate

    # ORB rate (higher = better)
    result['orb_rate'] = team.get('off_reb_pct')
    if result['orb_rate'] is not None:
        result['orb_rate'] = result['orb_rate'] / 100

    # Defensive rebounding = 1 - opp_oreb_rate (lower opp ORB = better defense)
    opp_orb = team.get('opp_oreb_pct')
    result['def_rebounding'] = round(1 - opp_orb / 100, 3) if opp_orb is not None else None

    # FTR offense (higher = better)
    result['ftr_off'] = team.get('shooting_offense_fta_fga_pct')
    if result['ftr_off'] is not None:
        result['ftr_off'] = result['ftr_off'] / 100

    # Foul avoidance = 1 - opp_FTR (lower opp FTR = better defense)
    opp_ftr = team.get('shooting_defense_fta_fga_pct')
    result['foul_avoidance_def'] = round(1 - opp_ftr / 100, 3) if opp_ftr is not None else None

    return result


# --- 7e: Volatility Score ---

def compute_volatility(team, config):
    """Compute volatility score."""
    thresholds = config.get('engineering', {}).get('volatility_components', {})
    three_pa_thresh = thresholds.get('three_pa_dependence_threshold', 45.0)
    ft_thresh = thresholds.get('ft_weakness_threshold', 65.0)
    to_thresh = thresholds.get('turnover_risk_threshold', 20.0)

    components = []

    # 3PA dependence
    three_pa = team.get('shooting_offense_three_pa_fga_pct')
    if three_pa is not None:
        components.append(min(three_pa / three_pa_thresh, 1.5) / 1.5)  # normalize 0-1

    # FT weakness
    ft_pct = team.get('shooting_offense_ft_pct')
    if ft_pct is not None:
        weakness = max(0, (ft_thresh - ft_pct) / ft_thresh)
        components.append(weakness)

    # Turnover risk
    to_pct = team.get('turnover_pct')
    if to_pct is not None:
        components.append(min(to_pct / to_thresh, 1.5) / 1.5)

    # Market thinness penalty
    if team.get('r1_moneyline_fav') is None:
        components.append(0.5)  # penalty for no market data

    if not components:
        return None
    return round(sum(components) / len(components), 3)


# --- 7f: S-Curve Gap ---

def compute_s_curve_gap(team, config):
    """Compute S-curve gap and flags."""
    s_diff = team.get('s_diff')
    thresholds = config.get('engineering', {}).get('s_curve_flags', {})
    under_thresh = thresholds.get('underseeded_threshold', 2)
    over_thresh = thresholds.get('overseeded_threshold', -2)

    result = {
        's_curve_diff': s_diff,
        'underseeded_flag': s_diff > under_thresh if s_diff is not None else None,
        'overseeded_flag': s_diff < over_thresh if s_diff is not None else None,
    }
    return result


# --- 7g: Title Candidate Score ---

def compute_title_candidate(team, config):
    """Compute title candidate score for seeds 1-4 and high consensus teams."""
    seed = team.get('seed', 16)
    consensus_pct = team.get('predictive_consensus_pct')

    if seed > 4 and (consensus_pct is None or consensus_pct <= 75):
        return None

    weights = config.get('engineering', {}).get('title_candidate_weights', {})
    w_pred = weights.get('predictive_consensus_pct', 0.35)
    w_bal = weights.get('balance_score', 0.25)
    w_def = weights.get('defense_strength_pct', 0.25)
    w_mkt = weights.get('market_power', 0.15)

    components = []
    total_weight = 0

    if consensus_pct is not None:
        components.append(w_pred * (consensus_pct / 100))
        total_weight += w_pred

    bal = team.get('balance_score')
    if bal is not None:
        components.append(w_bal * bal)
        total_weight += w_bal

    def_pct = team.get('defense_strength_pct')
    if def_pct is not None:
        components.append(w_def * (def_pct / 100))
        total_weight += w_def

    mkt = team.get('r1_implied_win_prob')
    if mkt is not None:
        components.append(w_mkt * mkt)
        total_weight += w_mkt

    if total_weight == 0:
        return None
    return round(sum(components) / total_weight, 3)


# --- 7h: Deep Run Score ---

def compute_deep_run(team, config):
    """Compute deep run score. Similar to title but includes road resilience."""
    weights = config.get('engineering', {}).get('deep_run_weights', {})
    w_pred = weights.get('predictive_consensus_pct', 0.30)
    w_bal = weights.get('balance_score', 0.20)
    w_def = weights.get('defense_strength_pct', 0.20)
    w_road = weights.get('road_resilience', 0.15)
    w_mkt = weights.get('market_power', 0.15)

    components = []
    total_weight = 0

    consensus_pct = team.get('predictive_consensus_pct')
    if consensus_pct is not None:
        components.append(w_pred * (consensus_pct / 100))
        total_weight += w_pred

    bal = team.get('balance_score')
    if bal is not None:
        components.append(w_bal * bal)
        total_weight += w_bal

    def_pct = team.get('defense_strength_pct')
    if def_pct is not None:
        components.append(w_def * (def_pct / 100))
        total_weight += w_def

    # Road resilience: small off_diff and small def_diff = good
    off_diff = team.get('road_off_diff')
    def_diff = team.get('road_def_diff')
    if off_diff is not None and def_diff is not None:
        # Normalize: smaller absolute difference = better road performance
        # Off: positive diff means better at home (bad for road)
        # Def: negative diff means worse at home (good for road defense)
        road_score = 1 - (abs(off_diff) + abs(def_diff)) / 30  # normalize roughly
        road_score = max(0, min(1, road_score))
        components.append(w_road * road_score)
        total_weight += w_road

    mkt = team.get('r1_implied_win_prob')
    if mkt is not None:
        components.append(w_mkt * mkt)
        total_weight += w_mkt

    if total_weight == 0:
        return None
    return round(sum(components) / total_weight, 3)


# --- 7i: Favorite Fragility Score ---

def compute_fragility(team, config):
    """Compute favorite fragility score for seeds 1-6 only."""
    seed = team.get('seed', 16)
    if seed > 6:
        return None

    weights = config.get('engineering', {}).get('fragility_weights', {})
    w_def = weights.get('weak_defense_vs_seed', 0.30)
    w_vol = weights.get('high_volatility', 0.25)
    w_over = weights.get('overseeded', 0.25)
    w_bal = weights.get('low_balance', 0.20)

    components = []
    total_weight = 0

    # Weak defense relative to seed expectation
    # For a 1-seed, defense_strength_pct should be high. If it's low, that's fragile.
    def_pct = team.get('defense_strength_pct')
    if def_pct is not None:
        # Expected defense pct for seed: seed 1 expects ~90+, seed 6 expects ~60+
        expected = 100 - (seed - 1) * 8
        weakness = max(0, (expected - def_pct) / 100)
        components.append(w_def * weakness)
        total_weight += w_def

    # High volatility
    vol = team.get('volatility_score')
    if vol is not None:
        components.append(w_vol * vol)
        total_weight += w_vol

    # Overseeded
    if team.get('overseeded_flag'):
        components.append(w_over * 1.0)
    else:
        s_diff = team.get('s_curve_diff')
        if s_diff is not None:
            over_score = max(0, -s_diff / 5)
            components.append(w_over * over_score)
    total_weight += w_over

    # Low balance
    bal = team.get('balance_score')
    if bal is not None:
        components.append(w_bal * (1 - bal))
        total_weight += w_bal

    if total_weight == 0:
        return None
    return round(sum(components) / total_weight, 3)


# --- 7j: Experience and Roster Metrics ---

def compute_experience(team):
    """Compute experience index, minutes concentration, and average height."""
    players = team.get('players', [])
    if not players:
        return None, None, None

    year_map = {'FR': 1, 'SO': 2, 'JR': 3, 'SR': 4, 'GR': 5}

    # MPG-weighted experience
    total_mpg = 0
    weighted_exp = 0
    for p in players:
        mpg = p.get('mpg', 0)
        year = year_map.get(p.get('year'), 2)
        total_mpg += mpg
        weighted_exp += mpg * year

    experience_index = round(weighted_exp / total_mpg, 2) if total_mpg > 0 else None

    # Minutes concentration: top 3 players' MPG / total MPG
    sorted_by_mpg = sorted(players, key=lambda p: p.get('mpg', 0), reverse=True)
    top3_mpg = sum(p.get('mpg', 0) for p in sorted_by_mpg[:3])
    minutes_concentration = round(top3_mpg / total_mpg, 3) if total_mpg > 0 else None

    # Average height (MPG-weighted)
    total_height_weight = 0
    total_weight = 0
    for p in players:
        height_str = p.get('height')
        mpg = p.get('mpg', 0)
        if height_str and mpg > 0:
            m = re.match(r"(\d+)'(\d+)\"?", height_str)
            if m:
                inches = int(m.group(1)) * 12 + int(m.group(2))
                total_height_weight += inches * mpg
                total_weight += mpg

    avg_height = round(total_height_weight / total_weight, 1) if total_weight > 0 else None

    return experience_index, minutes_concentration, avg_height


# --- 7k: Data Quality Score ---

def compute_data_quality(team, config):
    """Compute data quality score based on non-null critical fields."""
    tier1_fields = config.get('validation', {}).get('required_tier1_fields', [])
    tier2_fields = config.get('validation', {}).get('required_tier2_fields', [])

    all_critical = tier1_fields + tier2_fields
    present = sum(1 for f in all_critical if team.get(f) is not None)
    total = len(all_critical)

    score = round(present / total, 3) if total > 0 else 0
    missing = [f for f in tier1_fields if team.get(f) is None]

    return score, len(missing), missing


def main():
    ensure_dirs()
    logger.info("Starting feature engineering...")

    config = load_config()
    teams = read_jsonl(project_path('data', 'raw', 'teams_merged.jsonl'))
    logger.info(f"Loaded {len(teams)} merged teams")

    # Compute population stats first
    pop_stats = compute_population_stats(teams)

    # Phase 1: Compute independent features for each team
    for team in teams:
        # 7a: Predictive consensus
        score, pct, count, spread = compute_predictive_consensus(team)
        team['predictive_consensus_score'] = score
        team['predictive_consensus_pct'] = pct
        team['consensus_component_count'] = count
        team['consensus_max_min_spread'] = spread

        # 7b: Market power
        win_prob, mkt_role = compute_market_power(team)
        team['r1_implied_win_prob'] = win_prob
        team['market_role'] = mkt_role

        # Market power score from DraftKings futures (title implied prob)
        dk_title_prob = team.get('dk_title_implied_prob')
        if dk_title_prob is not None:
            # Normalize to 0-1 scale relative to tournament field
            # Title implied probs range from ~0.0005 (long shots) to ~0.22 (favorites)
            # Use log scale for better discrimination: log(prob) mapped to 0-1
            import math
            log_prob = math.log(max(dk_title_prob, 1e-6))
            # log(0.0005) ~ -7.6, log(0.22) ~ -1.5 => range ~6.1
            market_power = max(0, min(1, (log_prob + 7.6) / 6.1))
            team['market_power_score'] = round(market_power, 4)
            team['market_data_quality'] = 'futures_available'
        else:
            team['market_power_score'] = None
            team['market_data_quality'] = 'limited_r1_only'

        # 7c: Efficiency scores
        eff_scores = compute_efficiency_scores(team, pop_stats)
        team.update(eff_scores)

        # 7d: Four Factors
        four_factors = compute_four_factors(team)
        team.update(four_factors)

        # 7e: Volatility
        team['volatility_score'] = compute_volatility(team, config)

        # 7f: S-Curve gap
        s_curve = compute_s_curve_gap(team, config)
        team.update(s_curve)

        # 7j: Experience and roster
        exp_idx, min_conc, avg_ht = compute_experience(team)
        team['experience_index'] = exp_idx
        team['minutes_concentration'] = min_conc
        team['avg_height_inches'] = avg_ht

    # Phase 2: Compute features that depend on Phase 1 results
    for team in teams:
        # 7g: Title candidate score
        team['title_candidate_score'] = compute_title_candidate(team, config)

        # 7h: Deep run score
        team['deep_run_score'] = compute_deep_run(team, config)

        # 7i: Favorite fragility
        team['favorite_fragility_score'] = compute_fragility(team, config)

        # 7k: Data quality
        dq_score, missing_count, missing_fields = compute_data_quality(team, config)
        team['data_quality_score'] = dq_score
        team['missing_critical_count'] = missing_count
        team['missing_critical_fields'] = missing_fields

        # Uncertainty flags
        flags = []
        if team.get('r1_moneyline_fav') is None and team.get('r1_moneyline_dog') is None:
            flags.append('no_r1_lines')
        if team.get('r1_implied_win_prob') is None:
            flags.append('no_market_data')
        if team.get('adj_off_eff') is None:
            flags.append('no_efficiency_data')
        if team.get('market_data_quality') == 'limited_r1_only':
            flags.append('no_futures_data')
        team['uncertainty_flags'] = flags

    # Write output
    out_path = project_path('data', 'raw', 'teams_engineered.jsonl')
    write_jsonl(teams, out_path)

    # Summary
    title_candidates = [t for t in teams if t.get('title_candidate_score') is not None]
    high_fragility = [t for t in teams if (t.get('favorite_fragility_score') or 0) > 0.5]
    underseeded = [t for t in teams if t.get('underseeded_flag')]

    logger.info(f"Stage 7 complete. Output: {out_path}. Teams: {len(teams)}.")
    logger.info(f"  Title candidates: {len(title_candidates)}")
    logger.info(f"  High fragility (>0.5): {[t['team_id'] for t in high_fragility]}")
    logger.info(f"  Underseeded: {[t['team_id'] for t in underseeded]}")


if __name__ == "__main__":
    main()
