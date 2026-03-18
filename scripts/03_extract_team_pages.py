#!/usr/bin/env python3
"""Stage 3: Extract team pages from PDF pages 62-200.

Each team has a summary page (even) and game log page (odd).
The PDF text extraction puts each cell on its own line.
Outputs one JSON file per team in data/raw/team_pages/{team_id}.json.
"""

import os
import sys
import re

sys.path.insert(0, os.path.dirname(__file__))
from common.pdf_reader import PDFReader
from common.entity_resolver import EntityResolver
from common.io_utils import ensure_dirs, write_json, project_path, load_entity_map
from common.logging_config import setup_logging
from common.validation_helpers import safe_float, safe_int

logger = setup_logging("03_extract_team_pages")


def find_line_index(lines, pattern, start=0):
    """Find index of first line matching pattern (string or regex)."""
    for i in range(start, len(lines)):
        if isinstance(pattern, str):
            if pattern in lines[i]:
                return i
        else:
            if pattern.search(lines[i]):
                return i
    return -1


def parse_header(lines):
    """Parse team header from lines."""
    info = {}
    for line in lines[:10]:
        m = re.match(r'#(\d+)\s+(.+?)\s*-\s*(\w+)', line)
        if m:
            info['seed'] = int(m.group(1))
            info['full_name'] = m.group(2).strip()
            info['conference'] = m.group(3).strip()
            break

    # Look for inline rankings: "BPI: 1" etc.
    ranks = {}
    for line in lines:
        for match in re.finditer(r'(BPI|BT|EM|KPI|NET|POM|SOR):\s*(\d+)', line):
            ranks[match.group(1).lower()] = int(match.group(2))
    if ranks:
        info['header_rankings'] = ranks

    return info


def parse_record(lines):
    """Parse record section using line-by-line structure."""
    record = {}

    for i, line in enumerate(lines):
        if line == 'Record':
            # Next line should be "32-2 (17-1)"
            if i + 1 < len(lines):
                m = re.match(r'(\d+)-(\d+)\s*\((\d+)-(\d+)\)', lines[i + 1])
                if m:
                    record['overall'] = f"{m.group(1)}-{m.group(2)}"
                    record['conference'] = f"{m.group(3)}-{m.group(4)}"
                    record['wins'] = int(m.group(1))
                    record['losses'] = int(m.group(2))

        # PPG section: "Season" followed by two numbers on next line(s)
        if line == 'Season':
            # PPG and PPG-OPP should be nearby
            ppg_vals = []
            for j in range(i + 1, min(i + 3, len(lines))):
                v = safe_float(lines[j])
                if v is not None:
                    ppg_vals.append(v)
            if len(ppg_vals) >= 2:
                record['ppg'] = ppg_vals[0]
                record['ppg_opp'] = ppg_vals[1]

        # Home/Road records
        if line == 'Home' and i + 1 < len(lines):
            m = re.match(r'(\d+)-(\d+)', lines[i + 1])
            if m and 'home' not in record:
                record['home'] = lines[i + 1]

        if line == 'Road' and i + 1 < len(lines):
            m = re.match(r'(\d+)-(\d+)', lines[i + 1])
            if m and 'road' not in record:
                record['road'] = lines[i + 1]

        # Close game record
        if 'Decided By 5 Pts or Less' in line:
            m = re.search(r'(\d+-\d+)', line)
            if m:
                record['close_game_record'] = m.group(1)

        # WAB ranks
        if 'NCAA WAB Rk' in line:
            m = re.search(r'(\d+)', line)
            if m:
                record['ncaa_wab_rank'] = int(m.group(1))
        if 'Torvik WAB Rk' in line:
            m = re.search(r'(\d+)', line)
            if m:
                record['torvik_wab_rank'] = int(m.group(1))

        # Avg Opp Torvik
        if 'Non-Conf.' in line and i + 1 < len(lines):
            v = safe_float(lines[i + 1])
            if v and v > 10:
                record['avg_opp_torvik_nonconf'] = v
        if line == 'Conf.' and i + 1 < len(lines):
            v = safe_float(lines[i + 1])
            if v and v > 10:
                record['avg_opp_torvik_conf'] = v

    return record


def parse_shooting(lines):
    """Parse shooting tables. Structure:
    'Offense' -> 6 values -> 6 ranks -> 'eFG%'...'3PA/FGA %' -> 'Defense' -> 6 values -> 6 ranks
    """
    shooting = {'offense': {}, 'defense': {}}
    field_names = ['efg_pct', 'ft_pct', 'two_pt_pct', 'three_pt_pct', 'fta_fga_pct', 'three_pa_fga_pct']

    for side in ['Offense', 'Defense']:
        key = side.lower()
        idx = find_line_index(lines, side)
        if idx == -1:
            continue

        # Next 6 lines should be values
        values = []
        ranks = []
        j = idx + 1
        while j < len(lines) and len(values) < 6:
            v = safe_float(lines[j])
            if v is not None and 0 <= v <= 100:
                values.append(v)
                j += 1
            else:
                break

        # Next 6 lines should be ranks (like "13th", "191st")
        while j < len(lines) and len(ranks) < 6:
            m = re.match(r'(\d+)(?:st|nd|rd|th)', lines[j])
            if m:
                ranks.append(int(m.group(1)))
                j += 1
            else:
                break

        if len(values) == 6:
            for k, fname in enumerate(field_names):
                shooting[key][fname] = values[k]
                if k < len(ranks):
                    shooting[key][f'{fname}_rank'] = ranks[k]

    return shooting


def parse_efficiency_bottom(lines):
    """Parse efficiency metrics at the bottom.
    Structure: 'Poss.' label -> ... -> 'Opp. O-Reb%' -> 7 values -> 7 ranks
    """
    efficiency = {}

    # Find 'Poss.' line
    poss_idx = find_line_index(lines, 'Poss.')
    if poss_idx == -1:
        return efficiency

    # The labels appear as: Poss., Adj Off-Eff., Adj Def-Eff., Turnover%, Force TO%, Off-Reb%, Opp. O-Reb%
    # After the last label, the 7 values appear, then 7 ranks

    # Find 'Opp. O-Reb%' to know where labels end
    oreb_idx = find_line_index(lines, 'Opp. O-Reb%', poss_idx)
    if oreb_idx == -1:
        # Try alternate
        oreb_idx = find_line_index(lines, 'Opp.', poss_idx)

    if oreb_idx == -1:
        return efficiency

    # Values start after the last label
    j = oreb_idx + 1
    values = []
    while j < len(lines) and len(values) < 7:
        v = safe_float(lines[j])
        if v is not None:
            values.append(v)
            j += 1
        else:
            break

    # Ranks follow
    ranks = []
    while j < len(lines) and len(ranks) < 7:
        m = re.match(r'(\d+)(?:st|nd|rd|th)', lines[j])
        if m:
            ranks.append(int(m.group(1)))
            j += 1
        else:
            break

    if len(values) >= 7:
        efficiency['poss'] = values[0]
        efficiency['adj_off_eff'] = values[1]
        efficiency['adj_def_eff'] = values[2]
        efficiency['turnover_pct'] = values[3]
        efficiency['force_to_pct'] = values[4]
        efficiency['off_reb_pct'] = values[5]
        efficiency['opp_oreb_pct'] = values[6]

    if len(ranks) >= 7:
        efficiency['poss_rank'] = ranks[0]
        efficiency['adj_off_eff_rank'] = ranks[1]
        efficiency['adj_def_eff_rank'] = ranks[2]
        efficiency['turnover_pct_rank'] = ranks[3]
        efficiency['force_to_pct_rank'] = ranks[4]
        efficiency['off_reb_pct_rank'] = ranks[5]
        efficiency['opp_oreb_pct_rank'] = ranks[6]

    return efficiency


def parse_pct_of_points(lines):
    """Parse % of Points sections. Structure:
    value_off -> '% Of Points - In Paint' -> value_def
    """
    pcts = {}
    categories = {
        '% Of Points - In Paint': 'pct_pts_paint',
        '% Of Points - Fast Break': 'pct_pts_fastbreak',
        '% Of Points - 2nd Chance': 'pct_pts_2nd_chance',
        '% Of Points - Off Turnover': 'pct_pts_off_turnover'
    }

    for label, key in categories.items():
        idx = find_line_index(lines, label)
        if idx == -1:
            continue

        # Value before label is offense, after is defense
        if idx > 0:
            off_val = safe_float(lines[idx - 1])
            if off_val is not None:
                pcts[f'{key}_off'] = off_val

        if idx + 1 < len(lines):
            def_val = safe_float(lines[idx + 1])
            if def_val is not None:
                pcts[f'{key}_def'] = def_val

    return pcts


def parse_roster(lines):
    """Parse player roster. Each player is 18 lines:
    jersey, name, height, year, dnp, mpg, ppg, rpg, apg, tov, spg, bpg,
    2pt%, made-att, 3pt%, made-att, ft%, made-att
    """
    players = []

    # Find the header (look for '#' followed by 'NAME')
    start = -1
    for i in range(len(lines) - 1):
        if lines[i] == '#' and lines[i + 1] == 'NAME':
            start = i + 15  # Skip past all header labels (#, NAME, HT, YR, DNP, MPG... FT = 15 labels)
            break

    if start == -1:
        return players

    i = start
    while i < len(lines) - 17:
        # Check if this looks like a jersey number
        jersey_str = lines[i]
        if not re.match(r'^\d{1,2}$', jersey_str):
            break

        jersey = int(jersey_str)
        name = lines[i + 1]

        # Verify height format
        if not re.match(r"\d+'\d+\"", lines[i + 2]):
            break

        height = lines[i + 2]
        year = lines[i + 3]

        if year not in ('FR', 'SO', 'JR', 'SR', 'GR'):
            break

        dnp = safe_int(lines[i + 4])
        mpg = safe_float(lines[i + 5])
        ppg = safe_float(lines[i + 6])
        rpg = safe_float(lines[i + 7])
        apg = safe_float(lines[i + 8])
        tov = safe_float(lines[i + 9])
        spg = safe_float(lines[i + 10])
        bpg = safe_float(lines[i + 11])

        # 2PT%, made-att, 3PT%, made-att, FT%, made-att
        two_pt_pct = safe_float(lines[i + 12].replace('%', ''))
        # i+13 is made-att (skip)
        three_pt_pct = safe_float(lines[i + 14].replace('%', ''))
        # i+15 is made-att (skip)
        ft_pct = safe_float(lines[i + 16].replace('%', ''))
        # i+17 is made-att (skip)

        player = {
            'jersey': jersey,
            'name': name,
            'height': height,
            'year': year,
            'dnp': dnp,
            'mpg': mpg,
            'ppg': ppg,
            'rpg': rpg,
            'apg': apg,
            'tov': tov,
            'spg': spg,
            'bpg': bpg,
            'two_pt_pct': two_pt_pct,
            'three_pt_pct': three_pt_pct,
            'ft_pct': ft_pct,
        }
        players.append(player)
        i += 18  # Each player is 18 lines

    return players


def parse_game_log(lines):
    """Parse game log from odd page. Each game entry starts with opponent ranking number.
    Structure per game (roughly): ranking, result_char, score, opponent_marker+name, possessions, ...
    """
    games = []

    # Find start: look for "Opp Eff." header or "Result" header
    start = find_line_index(lines, 'Result')
    if start == -1:
        start = find_line_index(lines, 'Opp Eff.')
    if start == -1:
        return games

    # Skip past header labels to data
    # Headers: #, Result, Opponent, Poss, Off, Def, For, Opp, For, Opp, For, Opp, For, Opp, For, Opp
    # Find first line that looks like a ranking number after headers
    i = start
    while i < len(lines):
        if re.match(r'^\d+$', lines[i]) and safe_int(lines[i]) and safe_int(lines[i]) < 400:
            break
        i += 1

    while i < len(lines) - 5:
        # Each game: ranking, result (W/L + score), opponent, possessions, eff ranks, FG stats
        ranking_str = lines[i]
        if not re.match(r'^\d+$', ranking_str):
            break

        ranking = int(ranking_str)

        # Next line: "W" or "L" or result with score
        i += 1
        if i >= len(lines):
            break

        result_line = lines[i]
        result = 'W' if result_line.startswith('W') else ('L' if result_line.startswith('L') else None)
        if result is None:
            continue

        # Score: next line or same line
        i += 1
        if i >= len(lines):
            break

        score_m = re.match(r'(\d+)-(\d+)', lines[i])
        pts_for = safe_int(score_m.group(1)) if score_m else None
        pts_against = safe_int(score_m.group(2)) if score_m else None

        # Opponent name (may have venue markers)
        i += 1
        if i >= len(lines):
            break
        opp_raw = lines[i]
        venue = 'home'
        if opp_raw.startswith('^^'):
            venue = 'neutral'
            opp_raw = opp_raw.replace('^^', '').strip()
        elif opp_raw.startswith('*'):
            venue = 'road'
            opp_raw = opp_raw.lstrip('*').strip()

        # Possessions
        i += 1
        if i >= len(lines):
            break
        poss = safe_int(lines[i])

        game = {
            'opp_ranking': ranking,
            'result': result,
            'pts_for': pts_for,
            'pts_against': pts_against,
            'opponent': opp_raw,
            'venue': venue,
            'possessions': poss,
        }
        games.append(game)

        # Skip remaining stats for this game (FG, 3PT, etc.)
        i += 1
        while i < len(lines) and not re.match(r'^\d+$', lines[i]):
            i += 1

    return games


def extract_team(pdf, team_entry):
    """Extract all data for a single team."""
    team_id = team_entry['team_id']
    summary_page = team_entry['pdf_summary_page']
    gamelog_page = team_entry['pdf_gamelog_page']

    summary_text = pdf.get_page_text(summary_page)
    gamelog_text = pdf.get_page_text(gamelog_page)

    summary_lines = [l.strip() for l in summary_text.split('\n') if l.strip()]
    gamelog_lines = [l.strip() for l in gamelog_text.split('\n') if l.strip()]

    data = {
        'team_id': team_id,
        'team_name': team_entry['team_name'],
        'seed': team_entry['seed'],
        'region': team_entry['region'],
        'conference': team_entry['conference'],
        'pdf_summary_page': summary_page,
        'pdf_gamelog_page': gamelog_page,
    }

    null_sections = []

    header = parse_header(summary_lines)
    data['header'] = header if header else None
    if not header:
        null_sections.append('header')

    record = parse_record(summary_lines)
    data['record'] = record if record else None
    if not record:
        null_sections.append('record')

    efficiency = parse_efficiency_bottom(summary_lines)
    data['efficiency'] = efficiency if efficiency else None
    if not efficiency or 'adj_off_eff' not in efficiency:
        null_sections.append('efficiency')
        logger.warning(f"[{team_id}] Could not parse efficiency from page {summary_page}")

    shooting = parse_shooting(summary_lines)
    data['shooting'] = shooting
    if not shooting.get('offense') and not shooting.get('defense'):
        null_sections.append('shooting')

    pct_points = parse_pct_of_points(summary_lines)
    data['pct_of_points'] = pct_points if pct_points else None
    if not pct_points:
        null_sections.append('pct_of_points')

    players = parse_roster(summary_lines)
    data['players'] = players
    if not players:
        null_sections.append('players')
        logger.warning(f"[{team_id}] Could not parse roster from page {summary_page}")

    game_log = parse_game_log(gamelog_lines)
    data['game_log'] = game_log
    if not game_log:
        null_sections.append('game_log')

    data['null_sections'] = null_sections
    return data


def main():
    ensure_dirs()
    logger.info("Starting team pages extraction...")

    pdf = PDFReader()
    entity_map = load_entity_map()

    total = 0
    success = 0
    warn_count = 0

    for team_entry in entity_map['teams']:
        team_id = team_entry['team_id']
        total += 1

        try:
            data = extract_team(pdf, team_entry)
            out_path = project_path('data', 'raw', 'team_pages', f'{team_id}.json')
            write_json(data, out_path)

            if data.get('null_sections'):
                warn_count += len(data['null_sections'])
                logger.info(f"[{team_id}] Extracted with {len(data['null_sections'])} null sections: {data['null_sections']}")
            else:
                logger.info(f"[{team_id}] Extracted successfully (all sections)")
            success += 1

        except Exception as e:
            logger.error(f"[{team_id}] Failed: {e}", exc_info=True)
            fallback = {
                'team_id': team_id,
                'team_name': team_entry['team_name'],
                'seed': team_entry['seed'],
                'region': team_entry['region'],
                'conference': team_entry['conference'],
                'error': str(e),
                'null_sections': ['all']
            }
            out_path = project_path('data', 'raw', 'team_pages', f'{team_id}.json')
            write_json(fallback, out_path)

    pdf.close()
    logger.info(f"Stage 3 complete. Teams: {success}/{total}. Total null sections: {warn_count}.")


if __name__ == "__main__":
    main()
