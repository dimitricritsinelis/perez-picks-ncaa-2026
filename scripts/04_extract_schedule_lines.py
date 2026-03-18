#!/usr/bin/env python3
"""Stage 4: Extract schedule and betting lines from PDF pages 5-6.

Cell-per-line format. Each matchup block is:
  time, channel, seed1, seed2, team1, team2, spread, ml1, ml2, total

Some matchups are TBD (First Four winners) and have no lines.
Some matchups have the higher seed as the underdog (positive spread).

Outputs data/raw/schedule_lines.json with R1 matchups, spreads, moneylines, and totals.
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

logger = setup_logging("04_extract_schedule_lines")


def is_time(s):
    """Check if a string looks like a time (e.g., '9:15 AM', '12:15 PM')."""
    return bool(re.match(r'\d{1,2}:\d{2}\s*(AM|PM)', s))


def is_channel(s):
    """Check if a string is a TV channel."""
    return s in ('CBS', 'TNT', 'TBS', 'truTV')


def is_seed(s):
    """Check if a string is a valid seed number."""
    return bool(re.match(r'^\d{1,2}$', s)) and 1 <= int(s) <= 16


def is_spread(s):
    """Check if a string looks like a spread (e.g., '-2.5', '+3.5', '-29.5')."""
    return bool(re.match(r'^[+-]?\d+\.?\d*$', s)) and abs(safe_float(s) or 999) < 50


def is_moneyline(s):
    """Check if a string looks like a moneyline (large negative or positive int)."""
    m = re.match(r'^([+-]?\d+)$', s)
    if not m:
        return False
    v = int(m.group(1))
    return abs(v) >= 100


def is_total(s):
    """Check if a string looks like an O/U total (e.g., '146', '153.5')."""
    v = safe_float(s)
    return v is not None and 100 < v < 250


def parse_matchups(pages_text, resolver):
    """Parse matchups from pages 5-6 using cell-per-line structure.

    Known structure per matchup:
      time (e.g. "9:15 AM")
      channel (e.g. "CBS")
      seed1 (e.g. "8")
      seed2 (e.g. "9")
      team1 name
      team2 name (or "Team1/Team2" for TBD play-in)
      spread (e.g. "-2.5" or "+2.5")
      moneyline1 (e.g. "-142")
      moneyline2 (e.g. "+120")
      total (e.g. "146")

    TBD matchups (First Four) stop after team2 with no lines.
    """
    matchups = []
    seen = set()

    for page_text in pages_text:
        lines = [l.strip() for l in page_text.split('\n') if l.strip()]

        i = 0
        while i < len(lines):
            # Look for time+channel pattern to start a matchup block
            if is_time(lines[i]):
                # Next should be channel
                j = i + 1
                if j < len(lines) and is_channel(lines[j]):
                    j += 1

                # Next two should be seeds
                if j + 1 < len(lines) and is_seed(lines[j]) and is_seed(lines[j + 1]):
                    seed1 = int(lines[j])
                    seed2 = int(lines[j + 1])
                    j += 2

                    # Next two should be team names
                    if j + 1 < len(lines):
                        team1_raw = lines[j]
                        team2_raw = lines[j + 1]
                        j += 2

                        # Check for TBD (play-in notation)
                        is_tbd = '/' in team1_raw or '/' in team2_raw

                        # Try to read spread, moneylines, total
                        spread = None
                        ml1 = None
                        ml2 = None
                        total = None

                        if not is_tbd and j < len(lines) and is_spread(lines[j]):
                            spread = safe_float(lines[j])
                            j += 1

                            if j < len(lines) and is_moneyline(lines[j]):
                                ml1 = safe_int(lines[j])
                                j += 1

                            if j < len(lines) and is_moneyline(lines[j]):
                                ml2 = safe_int(lines[j])
                                j += 1

                            if j < len(lines) and is_total(lines[j]):
                                total = safe_float(lines[j])
                                j += 1

                        # Resolve teams
                        team1_id = None if '/' in team1_raw else resolver.resolve(team1_raw)
                        team2_id = None if '/' in team2_raw else resolver.resolve(team2_raw)

                        # Determine favorite from spread sign
                        # The spread is always from team1's perspective in the PDF:
                        # Negative spread = team1 is favorite
                        # Positive spread = team1 is underdog (team2 is favorite)
                        if spread is not None:
                            if spread <= 0:
                                # team1 is favorite
                                favorite_id = team1_id
                                underdog_id = team2_id
                                fav_spread = spread  # already negative
                                ml_fav = ml1
                                ml_dog = ml2
                            else:
                                # team2 is favorite (team1 has positive spread)
                                favorite_id = team2_id
                                underdog_id = team1_id
                                fav_spread = -spread  # convert to negative (favorite perspective)
                                ml_fav = ml2  # swap moneylines
                                ml_dog = ml1
                        else:
                            fav_spread = None
                            ml_fav = None
                            ml_dog = None

                        higher_seed = min(seed1, seed2)
                        lower_seed = max(seed1, seed2)

                        matchup_key = f"{seed1}v{seed2}_{team1_raw}"
                        if matchup_key not in seen:
                            seen.add(matchup_key)
                            matchups.append({
                                'higher_seed_num': higher_seed,
                                'lower_seed_num': lower_seed,
                                'higher_seed_team': team1_id if seed1 <= seed2 else team2_id,
                                'lower_seed_team': team2_id if seed1 <= seed2 else team1_id,
                                'higher_seed_name': team1_raw if seed1 <= seed2 else team2_raw,
                                'lower_seed_name': team2_raw if seed1 <= seed2 else team1_raw,
                                'spread': fav_spread,
                                'moneyline_fav': ml_fav,
                                'moneyline_dog': ml_dog,
                                'total': total,
                                'favorite_team': favorite_id,
                                'tbd': is_tbd,
                                'source': 'pdf_vsin_draftkings',
                                'market_timestamp': 'pre_tournament_print'
                            })

                        i = j
                        continue

            i += 1

    return matchups


def main():
    ensure_dirs()
    logger.info("Starting schedule/lines extraction...")

    pdf = PDFReader()
    resolver = EntityResolver()

    pages_text = pdf.get_page_range_text(5, 6)
    matchups = parse_matchups(pages_text, resolver)

    tbd_count = len([m for m in matchups if m.get('tbd')])
    with_lines = len([m for m in matchups if m.get('spread') is not None])
    with_ml = len([m for m in matchups if m.get('moneyline_fav') is not None and m.get('moneyline_dog') is not None])

    # Validate specific matchups
    for m in matchups:
        tid = m.get('higher_seed_team') or m.get('lower_seed_team')
        if tid in ('clemson', 'iowa'):
            logger.info(f"Clemson/Iowa: spread={m['spread']}, ml_fav={m['moneyline_fav']}, ml_dog={m['moneyline_dog']}, fav={m.get('favorite_team')}")
        if tid in ('villanova', 'utah_state'):
            logger.info(f"Villanova/Utah St: spread={m['spread']}, ml_fav={m['moneyline_fav']}, ml_dog={m['moneyline_dog']}, fav={m.get('favorite_team')}")

    output = {
        "meta": {
            "source": "pdf_pages_5_6",
            "spreads_as_of": "Monday, 6:30 AM PT - VSIN - DraftKings",
            "total_matchups": len(matchups),
            "matchups_with_lines": with_lines,
            "matchups_with_both_ml": with_ml,
            "matchups_tbd": tbd_count,
            "note": "Spreads are from favorite perspective (negative). Lines for First Four winners are TBD."
        },
        "matchups": matchups
    }

    out_path = project_path('data', 'raw', 'schedule_lines.json')
    write_json(output, out_path)

    pdf.close()
    logger.info(f"Stage 4 complete. Output: {out_path}. Matchups: {len(matchups)} ({with_lines} with lines, {with_ml} with both MLs, {tbd_count} TBD).")


if __name__ == "__main__":
    main()
