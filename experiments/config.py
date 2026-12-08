"""Resolve experiment configuration relative to the repository, not the shell cwd."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_config(path):
    """Return the absolute config path and its JSON object."""
    path = (ROOT / path).resolve()
    config = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(config, dict):
        raise ValueError(f"Configuration must be a JSON object: {path}")
    return path, config
