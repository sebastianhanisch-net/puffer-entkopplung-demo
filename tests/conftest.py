"""Gemeinsame Helfer. Die Mini-Instanzen der Rekursion (drei Stücke, von Hand gerechnet) stehen in test_linie.py."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


@pytest.fixture(scope="session")
def daten():
    return json.loads((ROOT / "precomputed.json").read_text(encoding="utf-8"))
