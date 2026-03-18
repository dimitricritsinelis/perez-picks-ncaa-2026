"""Validation helpers. Reusable range checks, null auditing, type validators."""

import logging

logger = logging.getLogger(__name__)


def check_range(value, low, high, field_name, team_id=None):
    """Check if a value is within [low, high]. Returns (valid, message)."""
    if value is None:
        return True, None  # null is handled separately
    try:
        v = float(value)
    except (TypeError, ValueError):
        msg = f"{field_name}={value} is not numeric"
        if team_id:
            msg = f"[{team_id}] {msg}"
        return False, msg
    if v < low or v > high:
        msg = f"{field_name}={v} outside [{low}, {high}]"
        if team_id:
            msg = f"[{team_id}] {msg}"
        return False, msg
    return True, None


def check_percentage(value, field_name, team_id=None):
    """Check if value is in [0, 100]."""
    return check_range(value, 0, 100, field_name, team_id)


def check_rate(value, field_name, team_id=None):
    """Check if value is in [0, 1]."""
    return check_range(value, 0, 1, field_name, team_id)


def check_rank(value, field_name, max_rank=68, team_id=None):
    """Check if rank is in [1, max_rank]."""
    return check_range(value, 1, max_rank, field_name, team_id)


def count_nulls(record, fields):
    """Count null fields in a record. Returns (null_count, null_field_names)."""
    null_fields = [f for f in fields if record.get(f) is None]
    return len(null_fields), null_fields


def safe_float(value, default=None):
    """Convert to float safely, returning default on failure."""
    if value is None:
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def safe_int(value, default=None):
    """Convert to int safely, returning default on failure."""
    if value is None:
        return default
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def parse_record(record_str):
    """Parse a W-L record string like '32-2' into (wins, losses)."""
    if not record_str:
        return None, None
    try:
        parts = record_str.strip().split('-')
        return int(parts[0]), int(parts[1])
    except (ValueError, IndexError):
        return None, None
