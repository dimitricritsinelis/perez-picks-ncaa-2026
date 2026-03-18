#!/usr/bin/env python3
"""Stage 5: Extract supplementary tables.

- S-Curve positioning (page 11) -> s_curve.json
- ATS records (page 54) -> ats_records.json
- Road splits (pages 57-58) -> road_splits.json
- Stat leaders (pages 12-17) -> stat_leaders.json
"""

import os
import sys
import re

sys.path.insert(0, os.path.dirname(__file__))
from common.pdf_reader import PDFReader
from common.entity_resolver import EntityResolver
from common.io_utils import ensure_dirs, write_json, project_path
from common.logging_config import setup_logging
from common.validation_helpers import safe_float, safe_int

logger = setup_logging("05_extract_supplementary")


def extract_s_curve(pdf, resolver):
    """Extract S-Curve from page 11.

    Cell-per-line format with two interleaved columns:
    team1, s-diff1, exp1, act1, team2, s-diff2, exp2, act2, ...
    """
    text = pdf.get_page_text(11)
    lines = [l.strip() for l in text.split('\n') if l.strip()]
    entries = []

    # Skip headers and metadata
    skip = {'TEAM', 'S-DIFF', 'EXP', 'ACT'}
    skip_contains = ['S-Curve', 'S-Diff', 'Expected', 'Finding', 'Over', 'Under',
                     '@', '"', 'ERROR', 'Teams with']

    data_lines = []
    for line in lines:
        if line in skip:
            continue
        if any(s in line for s in skip_contains):
            continue
        data_lines.append(line)

    # Consume: team_name, s_diff, exp, act (repeated)
    # Two columns are interleaved: left_team, left_vals..., right_team, right_vals...
    i = 0
    while i < len(data_lines) - 3:
        raw_name = data_lines[i]
        # Check if this is a team name (not a number)
        if re.match(r'^-?\d+$', raw_name):
            i += 1
            continue

        team_id = resolver.resolve(raw_name)
        if team_id is None:
            i += 1
            continue

        s_diff = safe_int(data_lines[i + 1])
        exp = safe_int(data_lines[i + 2])
        act = safe_int(data_lines[i + 3])

        if s_diff is not None and exp is not None and act is not None:
            entries.append({
                'team_id': team_id,
                'team_name': resolver.get_team(team_id)['team_name'],
                's_diff': s_diff,
                'expected_s_curve': exp,
                'actual_s_curve': act,
            })
            i += 4
        else:
            i += 1

    # Deduplicate (two columns may produce duplicates)
    seen = set()
    deduped = []
    for e in entries:
        if e['team_id'] not in seen:
            seen.add(e['team_id'])
            deduped.append(e)
    entries = deduped

    logger.info(f"S-Curve: extracted {len(entries)} teams")
    return {
        "meta": {"source": "pdf_page_11", "team_count": len(entries)},
        "entries": entries
    }


def extract_ats_records(pdf, resolver):
    """Extract ATS and O/U records from page 54.

    Cell-per-line: team, ATS W-L-T (as "W - L - T"), O/U W-L-T (as "W - L - T")
    Two columns interleaved.
    """
    text = pdf.get_page_text(54)
    lines = [l.strip() for l in text.split('\n') if l.strip()]
    entries = []

    skip = {'Team', 'ATS', 'Over/Under'}
    skip_contains = ['Against The Spread', '@', 'covers.com', '2025-2026']

    data_lines = []
    for line in lines:
        if line in skip:
            continue
        if any(s in line for s in skip_contains):
            continue
        data_lines.append(line)

    # Each team: name, then ATS record "W - L - T", then O/U record "W - L - T"
    i = 0
    while i < len(data_lines) - 2:
        raw_name = data_lines[i]
        # Skip pure numbers
        if re.match(r'^\d+$', raw_name):
            i += 1
            continue

        team_id = resolver.resolve(raw_name)
        if team_id is None:
            i += 1
            continue

        # Next two lines should be ATS and O/U records in "W - L - T" format
        ats_m = re.match(r'(\d+)\s*-\s*(\d+)\s*-\s*(\d+)', data_lines[i + 1])
        ou_m = re.match(r'(\d+)\s*-\s*(\d+)\s*-\s*(\d+)', data_lines[i + 2])

        if ats_m and ou_m:
            entries.append({
                'team_id': team_id,
                'team_name': resolver.get_team(team_id)['team_name'],
                'ats_wins': int(ats_m.group(1)),
                'ats_losses': int(ats_m.group(2)),
                'ats_ties': int(ats_m.group(3)),
                'ou_wins': int(ou_m.group(1)),
                'ou_losses': int(ou_m.group(2)),
                'ou_ties': int(ou_m.group(3)),
                'ats_record': f"{ats_m.group(1)}-{ats_m.group(2)}-{ats_m.group(3)}",
                'ou_record': f"{ou_m.group(1)}-{ou_m.group(2)}-{ou_m.group(3)}",
            })
            i += 3
        else:
            i += 1

    seen = set()
    deduped = []
    for e in entries:
        if e['team_id'] not in seen:
            seen.add(e['team_id'])
            deduped.append(e)
    entries = deduped

    logger.info(f"ATS records: extracted {len(entries)} teams")
    return {
        "meta": {
            "source": "pdf_page_54",
            "team_count": len(entries),
            "tier": "Tier 4 - context only"
        },
        "entries": entries
    }


def extract_road_splits(pdf, resolver):
    """Extract road warrior splits from pages 57-58.

    Cell-per-line: team, home_val, road_val, diff (two columns interleaved)
    Page 57: Points Scored (offensive efficiency)
    Page 58: Points Allowed (defensive efficiency)
    """
    entries = {}

    for page_num, side in [(57, 'offense'), (58, 'defense')]:
        text = pdf.get_page_text(page_num)
        lines = [l.strip() for l in text.split('\n') if l.strip()]

        skip = {'Team', 'Home', 'Road', 'Difference', 'Point Scored'}
        skip_contains = ['ROAD', 'On average', '@', 'Point']

        data_lines = []
        for line in lines:
            if line in skip:
                continue
            if any(s in line for s in skip_contains):
                continue
            data_lines.append(line)

        # Consume: team, home, road, diff
        i = 0
        while i < len(data_lines) - 3:
            raw_name = data_lines[i]
            # Skip numbers
            if re.match(r'^-?\d+\.?\d*$', raw_name):
                i += 1
                continue

            team_id = resolver.resolve(raw_name)
            if team_id is None:
                i += 1
                continue

            home = safe_float(data_lines[i + 1])
            road = safe_float(data_lines[i + 2])
            diff = safe_float(data_lines[i + 3])

            if home is not None and road is not None:
                if team_id not in entries:
                    entries[team_id] = {
                        'team_id': team_id,
                        'team_name': resolver.get_team(team_id)['team_name'],
                    }
                entries[team_id][f'{side}_home'] = home
                entries[team_id][f'{side}_road'] = road
                entries[team_id][f'{side}_diff'] = diff
                i += 4
            else:
                i += 1

    results = list(entries.values())
    logger.info(f"Road splits: extracted {len(results)} teams")
    return {
        "meta": {
            "source": "pdf_pages_57_58",
            "team_count": len(results),
            "note": "Torvik efficiency home vs road. Offense=pts scored, Defense=pts allowed."
        },
        "entries": results
    }


def extract_stat_leaders(pdf, resolver):
    """Extract team stat leader tables from pages 13-17.

    Cell-per-line format. Team stat entries appear as:
    rank) team_name value (national_rank)
    But in cell-per-line: "1)", team_name, value, "(rank)"

    This is Tier 3 data for percentile anchoring. Best-effort extraction.
    """
    categories = {}
    current_category = None
    current_entries = []

    for page_num in range(13, 18):  # Pages 13-17 have team stats
        text = pdf.get_page_text(page_num)
        lines = [l.strip() for l in text.split('\n') if l.strip()]

        i = 0
        while i < len(lines):
            line = lines[i]

            # Category detection
            if 'Tempo' in line and 'NCAA' not in line:
                if current_category and current_entries:
                    categories[current_category] = current_entries
                current_category = 'tempo'
                current_entries = []
            elif 'Points Per Game' in line and 'NCAA' not in line:
                if current_category and current_entries:
                    categories[current_category] = current_entries
                current_category = 'ppg'
                current_entries = []
            elif 'Adjusted Offensive' in line:
                if current_category and current_entries:
                    categories[current_category] = current_entries
                current_category = 'adj_off_eff'
                current_entries = []
            elif 'Adjusted Defensive' in line:
                if current_category and current_entries:
                    categories[current_category] = current_entries
                current_category = 'adj_def_eff'
                current_entries = []
            elif line == '2PT FG%':
                if current_category and current_entries:
                    categories[current_category] = current_entries
                current_category = 'two_pt_fg_pct'
                current_entries = []
            elif line == '3PT FG%':
                if current_category and current_entries:
                    categories[current_category] = current_entries
                current_category = 'three_pt_fg_pct'
                current_entries = []

            # Entry detection: "rank)" followed by team name, then value with nat rank
            rank_m = re.match(r'^(\d+)\)$', line)
            if rank_m and current_category and i + 2 < len(lines):
                rank = int(rank_m.group(1))
                team_raw = lines[i + 1]
                value_line = lines[i + 2]

                # Value might be like "73.1 (4)" or "73.1"
                val_m = re.match(r'(\d+\.?\d*%?)\s*\((\d+)\)', value_line)
                if val_m:
                    value = safe_float(val_m.group(1).replace('%', ''))
                    nat_rank = safe_int(val_m.group(2))
                else:
                    value = safe_float(value_line.replace('%', ''))
                    nat_rank = None

                team_id = resolver.resolve(team_raw)
                current_entries.append({
                    'rank': rank,
                    'team_id': team_id,
                    'team_name_raw': team_raw,
                    'value': value,
                    'national_rank': nat_rank,
                })
                i += 3
                continue

            i += 1

    # Save last category
    if current_category and current_entries:
        categories[current_category] = current_entries

    logger.info(f"Stat leaders: extracted {len(categories)} categories")
    for cat, entries_list in categories.items():
        logger.info(f"  {cat}: {len(entries_list)} entries")

    return {
        "meta": {
            "source": "pdf_pages_13_17",
            "categories_count": len(categories),
            "note": "Team stat rankings. Top 8 and bottom 8 per category typically shown."
        },
        "categories": categories
    }


def main():
    ensure_dirs()
    logger.info("Starting supplementary extraction...")

    pdf = PDFReader()
    resolver = EntityResolver()

    # Extract all four supplementary tables
    s_curve = extract_s_curve(pdf, resolver)
    ats_records = extract_ats_records(pdf, resolver)
    road_splits = extract_road_splits(pdf, resolver)
    stat_leaders = extract_stat_leaders(pdf, resolver)

    # Write outputs
    write_json(s_curve, project_path('data', 'raw', 's_curve.json'))
    write_json(ats_records, project_path('data', 'raw', 'ats_records.json'))
    write_json(road_splits, project_path('data', 'raw', 'road_splits.json'))
    write_json(stat_leaders, project_path('data', 'raw', 'stat_leaders.json'))

    pdf.close()

    total_teams = s_curve['meta']['team_count']
    logger.info(f"Stage 5 complete. S-curve: {s_curve['meta']['team_count']}, "
                f"ATS: {ats_records['meta']['team_count']}, "
                f"Road splits: {road_splits['meta']['team_count']}, "
                f"Stat leaders: {stat_leaders['meta']['categories_count']} categories.")


if __name__ == "__main__":
    main()
