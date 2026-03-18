"""I/O utilities for reading/writing JSON, JSONL, config, and entity map."""

import json
import os
import yaml
import logging

logger = logging.getLogger(__name__)

PROJECT_ROOT = os.path.join(os.path.dirname(__file__), '..', '..')


def ensure_dirs():
    """Create all required data directories if they don't exist."""
    dirs = [
        os.path.join(PROJECT_ROOT, 'data', 'raw', 'team_pages'),
        os.path.join(PROJECT_ROOT, 'data', 'external'),
        os.path.join(PROJECT_ROOT, 'data', 'output'),
    ]
    for d in dirs:
        os.makedirs(d, exist_ok=True)


def project_path(*parts):
    """Build an absolute path relative to project root."""
    return os.path.join(PROJECT_ROOT, *parts)


def write_json(data, path, indent=2):
    """Write data as JSON file."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=indent, ensure_ascii=False)
    size = os.path.getsize(path)
    logger.info(f"Wrote {path} ({size:,} bytes)")


def read_json(path):
    """Read a JSON file. Raises FileNotFoundError with clear message."""
    if not os.path.exists(path):
        raise FileNotFoundError(f"Required file not found: {path}")
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def write_jsonl(records, path):
    """Write a list of dicts as JSONL (one JSON object per line)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    logger.info(f"Wrote {path} ({len(records)} records)")


def read_jsonl(path):
    """Read a JSONL file. Returns list of dicts."""
    if not os.path.exists(path):
        raise FileNotFoundError(f"Required file not found: {path}")
    records = []
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def load_config(config_path=None):
    """Load config.yaml."""
    path = config_path or project_path('config.yaml')
    with open(path, 'r') as f:
        return yaml.safe_load(f)


def load_entity_map(path=None):
    """Load entity_map.json."""
    path = path or project_path('entity_map.json')
    return read_json(path)
