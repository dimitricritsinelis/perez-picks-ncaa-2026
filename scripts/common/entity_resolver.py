"""Entity resolver. Maps any team name string from the PDF to a canonical team_id."""

import json
import os
import re
import difflib
import logging

logger = logging.getLogger(__name__)

DEFAULT_ENTITY_MAP = os.path.join(os.path.dirname(__file__), '..', '..', 'entity_map.json')


class EntityResolver:
    def __init__(self, entity_map_path=None):
        path = entity_map_path or DEFAULT_ENTITY_MAP
        with open(path, 'r') as f:
            data = json.load(f)

        self.teams = {t['team_id']: t for t in data['teams']}
        self.meta = data.get('_meta', {})

        # Build alias lookup: normalized alias -> team_id
        self._alias_map = {}
        for team in data['teams']:
            tid = team['team_id']
            # Add all explicit aliases
            for alias in team.get('aliases', []):
                self._alias_map[self._normalize(alias)] = tid
            # Also add team_name, full_name, team_id
            self._alias_map[self._normalize(team['team_name'])] = tid
            self._alias_map[self._normalize(team['full_name'])] = tid
            self._alias_map[self._normalize(tid)] = tid

        # Add common PDF abbreviations not in aliases
        self._add_extra_aliases()

        # Cache all normalized names for fuzzy matching
        self._all_normalized = list(self._alias_map.keys())

    def _normalize(self, name):
        """Normalize a team name for matching: lowercase, strip punctuation, collapse whitespace."""
        s = name.lower().strip()
        s = s.replace("'", "").replace("'", "").replace("`", "")
        s = s.replace(".", "").replace(",", "")
        s = re.sub(r'\s+', ' ', s)
        return s

    def _add_extra_aliases(self):
        """Add known PDF abbreviations and typos."""
        extras = {
            # Common stat leader abbreviations (pages 12-17)
            'tt': 'texas_tech',
            'smc': 'saint_marys',
            'cal bap': 'cal_baptist',
            'pv a&m': 'prairie_view',
            'pv am': 'prairie_view',
            'pvamu': 'prairie_view',
            'n dakota st': 'north_dakota_state',
            'ndsu': 'north_dakota_state',
            'n iowa': 'northern_iowa',
            'uni': 'northern_iowa',
            'mich st': 'michigan_state',
            'mich': 'michigan',
            'ohio st': 'ohio_state',
            'osu': 'ohio_state',
            'iowa st': 'iowa_state',
            'isu': 'iowa_state',
            'utah st': 'utah_state',
            'tenn st': 'tennessee_state',
            'tenn': 'tennessee',
            'wright st': 'wright_state',
            'kennesaw st': 'kennesaw_state',
            'n carolina': 'north_carolina',
            'unc': 'north_carolina',
            's florida': 'south_florida',
            'usf': 'south_florida',
            'st johns': 'st_johns',
            'saint johns': 'st_johns',
            'sju': 'st_johns',
            'st louis': 'saint_louis',
            'slu': 'saint_louis',
            'st marys': 'saint_marys',
            'saint marys': 'saint_marys',
            'ku': 'kansas',
            'uga': 'georgia',
            'uk': 'kentucky',
            'uf': 'florida',
            'uh': 'houston',
            'uva': 'virginia',
            'tamu': 'texas_am',
            'texas am': 'texas_am',
            'bama': 'alabama',
            'mizzou': 'missouri',
            'vandy': 'vanderbilt',
            'zags': 'gonzaga',
            'gonzaga': 'gonzaga',
            'nova': 'villanova',
            'cbu': 'cal_baptist',
            'california baptist': 'cal_baptist',
            'miami oh': 'miami_oh',
            'miami ohio': 'miami_oh',
            'miami fl': 'miami_fl',
            'conn': 'uconn',
            'connecticut': 'uconn',
            'nc st': 'nc_state',
            'north carolina state': 'nc_state',
            'brigham young': 'byu',
            'long island': 'liu',
            'long island university': 'liu',
            'penn': 'penn',
            'pennsylvania': 'penn',
            'hawaii': 'hawaii',
            'hawai i': 'hawaii',
            # Known PDF typos
            'vilanova': 'villanova',
            'lousville': 'louisville',
            'tennesse st': 'tennessee_state',
        }
        for alias, tid in extras.items():
            normalized = self._normalize(alias)
            if normalized not in self._alias_map:
                self._alias_map[normalized] = tid

    def resolve(self, raw_name):
        """Resolve a raw team name to canonical team_id.

        Returns team_id string or None. Logs warnings for fuzzy matches and failures.
        """
        if not raw_name or not raw_name.strip():
            return None

        normalized = self._normalize(raw_name)

        # Exact match
        if normalized in self._alias_map:
            return self._alias_map[normalized]

        # Try without trailing suffixes like "Wildcats", "Bulldogs" etc.
        words = normalized.split()
        if len(words) > 1:
            # Try progressively shorter prefixes
            for i in range(len(words) - 1, 0, -1):
                prefix = ' '.join(words[:i])
                if prefix in self._alias_map:
                    return self._alias_map[prefix]

        # Fuzzy match fallback
        matches = difflib.get_close_matches(normalized, self._all_normalized, n=1, cutoff=0.75)
        if matches:
            tid = self._alias_map[matches[0]]
            logger.warning(f"Fuzzy match: '{raw_name}' -> '{matches[0]}' -> {tid}")
            return tid

        logger.warning(f"Could not resolve team name: '{raw_name}'")
        return None

    def get_team(self, team_id):
        """Get full team entry by team_id."""
        return self.teams.get(team_id)

    def all_team_ids(self):
        """Return list of all canonical team_ids."""
        return list(self.teams.keys())

    def get_first_four(self):
        """Return First Four game info from meta."""
        return self.meta.get('first_four_games', [])
