"""Paths and settings shared by every step."""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
BRONZE = ROOT / "data" / "bronze"
POWER_BI = ROOT / "data" / "power_bi"
DATABASE = ROOT / "data" / "deliveries.duckdb"
SQL = ROOT / "sql"
RESULTS = ROOT / "results"
IMAGES = ROOT / "images"


def load_rules():
    with open(ROOT / "quality_rules.yaml", encoding="utf-8") as file:
        return yaml.safe_load(file)["rules"]
