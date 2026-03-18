#!/usr/bin/env python3
"""Stage 1: Extract bracket structure from PDF pages 3 and 59.

Outputs data/raw/bracket.json with all 68 teams, seeds, regions, and First Four info.
"""

import os
import sys
import re

sys.path.insert(0, os.path.dirname(__file__))
from common.pdf_reader import PDFReader
from common.entity_resolver import EntityResolver
from common.io_utils import ensure_dirs, write_json, project_path
from common.logging_config import setup_logging

logger = setup_logging("01_extract_bracket")


def parse_page59(text, resolver):
    """Parse the region listing from page 59."""
    teams = []
    current_region = None

    lines = [l.strip() for l in text.split('\n') if l.strip()]

    i = 0
    while i < len(lines):
        line = lines[i]

        # Detect region headers
        if 'Region' in line:
            for region in ['East', 'West', 'South', 'Midwest']:
                if region in line:
                    current_region = region
                    break
            i += 1
            continue

        # Detect seed number (standalone digit line)
        if re.match(r'^\d{1,2}$', line) and current_region:
            seed = int(line)
            # Next line(s) should be team name(s)
            i += 1
            if i < len(lines):
                team_line = lines[i]

                # Check for First Four notation: "N.C. State / Texas"
                if '/' in team_line:
                    parts = [p.strip() for p in team_line.split('/')]
                    for part in parts:
                        team_id = resolver.resolve(part)
                        if team_id:
                            team_info = resolver.get_team(team_id)
                            teams.append({
                                "team_id": team_id,
                                "team_name": team_info["team_name"],
                                "seed": seed,
                                "region": current_region,
                                "play_in_flag": True,
                                "play_in_group": f"{current_region}_{seed}",
                                "play_in_opponent": team_info.get("play_in_opponent"),
                                "source": "pdf_p59"
                            })
                        else:
                            logger.error(f"Could not resolve play-in team: '{part}'")
                else:
                    team_id = resolver.resolve(team_line)
                    if team_id:
                        team_info = resolver.get_team(team_id)
                        teams.append({
                            "team_id": team_id,
                            "team_name": team_info["team_name"],
                            "seed": seed,
                            "region": current_region,
                            "play_in_flag": team_info.get("play_in_flag", False),
                            "play_in_group": team_info.get("play_in_group"),
                            "play_in_opponent": team_info.get("play_in_opponent"),
                            "source": "pdf_p59"
                        })
                    else:
                        logger.error(f"Could not resolve team: '{team_line}' (seed {seed}, {current_region})")
        i += 1

    return teams


def validate_bracket(teams, resolver):
    """Validate the extracted bracket."""
    issues = []

    # Check total count
    if len(teams) != 68:
        issues.append(f"Expected 68 teams, got {len(teams)}")

    # Check region coverage
    for region in ['East', 'West', 'South', 'Midwest']:
        region_teams = [t for t in teams if t['region'] == region]
        seeds = sorted([t['seed'] for t in region_teams])
        # Each region should have seeds 1-16 (with play-in duplicates at 11 or 16)
        unique_seeds = set(seeds)
        for s in range(1, 17):
            if s not in unique_seeds:
                issues.append(f"{region}: missing seed {s}")

    # Check for duplicates
    ids = [t['team_id'] for t in teams]
    dups = set(x for x in ids if ids.count(x) > 1)
    if dups:
        issues.append(f"Duplicate team_ids: {dups}")

    # Check play-in games
    play_in_teams = [t for t in teams if t['play_in_flag']]
    if len(play_in_teams) != 8:
        issues.append(f"Expected 8 play-in teams, got {len(play_in_teams)}")

    # Cross-validate against entity_map
    expected_ids = set(resolver.all_team_ids())
    found_ids = set(t['team_id'] for t in teams)
    missing = expected_ids - found_ids
    extra = found_ids - expected_ids
    if missing:
        issues.append(f"Missing from entity_map: {missing}")
    if extra:
        issues.append(f"Extra teams not in entity_map: {extra}")

    return issues


def main():
    ensure_dirs()
    logger.info("Starting bracket extraction...")

    pdf = PDFReader()
    resolver = EntityResolver()

    # Parse page 59 (primary source for bracket structure)
    text59 = pdf.get_page_text(59)
    teams = parse_page59(text59, resolver)

    # Validate
    issues = validate_bracket(teams, resolver)
    if issues:
        for issue in issues:
            logger.warning(f"Validation: {issue}")
    else:
        logger.info("Bracket validation passed: 68 teams, all seeds and regions present.")

    # Build output
    first_four = resolver.get_first_four()
    output = {
        "meta": {
            "source": "pdf_page_59",
            "cross_reference": "pdf_page_3",
            "team_count": len(teams),
            "play_in_count": len([t for t in teams if t['play_in_flag']]),
            "validation_issues": issues
        },
        "first_four": first_four,
        "teams": teams
    }

    out_path = project_path('data', 'raw', 'bracket.json')
    write_json(output, out_path)

    pdf.close()
    logger.info(f"Stage 1 complete. Output: {out_path}. Teams: {len(teams)}. Warnings: {len(issues)}.")


if __name__ == "__main__":
    main()
