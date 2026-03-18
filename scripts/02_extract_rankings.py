#!/usr/bin/env python3
"""Stage 2: Extract advanced rankings from PDF pages 9-10.

Outputs data/raw/rankings.json with BPI, EM, KPI, NET, POM, SOR, TR, WAB-T, WAB-N, AVG for all 68 teams.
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

logger = setup_logging("02_extract_rankings")

RANK_COLUMNS = ['avg', 'bpi', 'em', 'kpi', 'net', 'pom', 'sor', 'tr', 'wab_t', 'wab_n']


def parse_rankings_page(text, resolver):
    """Parse a rankings page. Each cell is on its own line.

    Pattern: team_name line, then 10 numeric lines (AVG, BPI, EM, KPI, NET, POM, SOR, TR, WAB-T, WAB-N).
    """
    results = []
    lines = [l.strip() for l in text.split('\n') if l.strip()]

    # Skip metadata lines
    skip_prefixes = ('TEAM', 'AVG', 'BPI', 'EM', 'KPI', 'NET', 'POM', 'SOR', 'TR',
                     'WAB', 'KEY', '@', 'Advanced')
    skip_contains = ('Rankings', 'Average of', 'ESPN', 'Evan Miya', 'Kevin Pauga',
                     'NCAA NET', 'Ken Pomeroy', 'Strength of', 'T-Rank', 'Torvik',
                     "NCAA'")

    # Filter to data lines only (team names and numbers)
    data_lines = []
    for line in lines:
        if any(line.startswith(p) for p in skip_prefixes):
            continue
        if any(s in line for s in skip_contains):
            continue
        data_lines.append(line)

    # Now consume: team_name, then 10 numbers
    i = 0
    while i < len(data_lines):
        line = data_lines[i]

        # Check if this is a team name (not a pure number)
        if not re.match(r'^-?\d+\.?\d*$', line):
            # This should be a team name
            raw_name = line
            team_id = resolver.resolve(raw_name)

            if team_id is None:
                # Could be a multi-word team name that got split
                # Try combining with next line
                if i + 1 < len(data_lines) and not re.match(r'^-?\d+\.?\d*$', data_lines[i + 1]):
                    raw_name = f"{line} {data_lines[i + 1]}"
                    team_id = resolver.resolve(raw_name)
                    if team_id:
                        i += 1  # consumed extra line

            if team_id:
                # Next 10 lines should be numbers
                nums = []
                j = i + 1
                while j < len(data_lines) and len(nums) < 10:
                    if re.match(r'^-?\d+\.?\d*$', data_lines[j]):
                        nums.append(data_lines[j])
                        j += 1
                    else:
                        break

                if len(nums) == 10:
                    values = {
                        'team_id': team_id,
                        'team_name': resolver.get_team(team_id)['team_name'],
                        'avg': safe_float(nums[0]),
                        'bpi': safe_int(nums[1]),
                        'em': safe_int(nums[2]),
                        'kpi': safe_int(nums[3]),
                        'net': safe_int(nums[4]),
                        'pom': safe_int(nums[5]),
                        'sor': safe_int(nums[6]),
                        'tr': safe_int(nums[7]),
                        'wab_t': safe_int(nums[8]),
                        'wab_n': safe_int(nums[9]),
                    }
                    results.append(values)
                    i = j
                    continue
                else:
                    logger.warning(f"Team '{raw_name}' found but only {len(nums)} numbers followed")
            else:
                logger.warning(f"Could not resolve team: '{raw_name}'")

        i += 1

    return results


def main():
    ensure_dirs()
    logger.info("Starting rankings extraction...")

    pdf = PDFReader()
    resolver = EntityResolver()

    # Extract from pages 9 and 10
    all_rankings = []
    for page_num in [9, 10]:
        text = pdf.get_page_text(page_num)
        rankings = parse_rankings_page(text, resolver)
        logger.info(f"Page {page_num}: parsed {len(rankings)} teams")
        all_rankings.extend(rankings)

    # Check for duplicates
    seen = set()
    deduped = []
    for r in all_rankings:
        if r['team_id'] not in seen:
            seen.add(r['team_id'])
            deduped.append(r)
        else:
            logger.warning(f"Duplicate ranking entry for {r['team_id']}")
    all_rankings = deduped

    # Validate
    if len(all_rankings) != 68:
        logger.warning(f"Expected 68 teams, got {len(all_rankings)}")
        expected = set(resolver.all_team_ids())
        found = set(r['team_id'] for r in all_rankings)
        missing = expected - found
        if missing:
            logger.warning(f"Missing teams: {missing}")

    output = {
        "meta": {
            "source": "pdf_pages_9_10",
            "columns": RANK_COLUMNS,
            "team_count": len(all_rankings),
            "description": "Rankings are ordinal ranks (1=best). AVG excludes min/max and uses WAB-T."
        },
        "rankings": all_rankings
    }

    out_path = project_path('data', 'raw', 'rankings.json')
    write_json(output, out_path)

    pdf.close()
    logger.info(f"Stage 2 complete. Output: {out_path}. Teams: {len(all_rankings)}.")


if __name__ == "__main__":
    main()
