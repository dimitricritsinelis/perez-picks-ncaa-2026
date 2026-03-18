"""Logging configuration. Each script gets a structured logger."""

import logging
import os
import sys

_configured = False


def setup_logging(stage_name, log_dir=None):
    """Set up logging for a pipeline stage.

    Args:
        stage_name: Name of the stage (e.g., "01_extract_bracket")
        log_dir: Directory for log file. Defaults to data/raw/
    """
    global _configured
    if _configured:
        return logging.getLogger(stage_name)

    if log_dir is None:
        log_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'raw')
    os.makedirs(log_dir, exist_ok=True)

    log_path = os.path.join(log_dir, 'pipeline.log')

    fmt = f"[{stage_name}] [%(levelname)s] %(message)s"

    # Console handler
    console = logging.StreamHandler(sys.stdout)
    console.setLevel(logging.INFO)
    console.setFormatter(logging.Formatter(fmt))

    # File handler (append mode so all stages share one log)
    file_handler = logging.FileHandler(log_path, mode='a', encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(logging.Formatter(f"%(asctime)s {fmt}"))

    root = logging.getLogger()
    root.setLevel(logging.DEBUG)
    root.addHandler(console)
    root.addHandler(file_handler)

    _configured = True
    return logging.getLogger(stage_name)
