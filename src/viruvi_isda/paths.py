"""Project artifact locations; service endpoints are read from .env."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = ROOT / "data/synthetic_150"
