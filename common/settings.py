"""Loads config.yaml once for the whole project."""
from pathlib import Path

import yaml

ROOT = Path(__file__).parent.parent
SETTINGS = yaml.safe_load((ROOT / "config.yaml").read_text())
