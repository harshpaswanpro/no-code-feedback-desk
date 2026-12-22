from pathlib import Path

import pandas as pd
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def cfg():
    return yaml.safe_load((ROOT / "config.yml").read_text(encoding="utf-8"))


@pytest.fixture
def report():
    """Builds one report; name only what the test cares about."""

    def make(**changed) -> dict:
        row = dict(product="A", number=1, title="x", labels="", created="2026-03-01", closed="", outcome="open")
        return row | dict(comments=0, reactions=0, link="none", writer=1) | changed

    return make


@pytest.fixture
def frame():
    def make(rows: list[dict]) -> pd.DataFrame:
        data = pd.DataFrame(rows)
        data["created"] = pd.to_datetime(data["created"])
        data["closed"] = pd.to_datetime(data["closed"].replace("", None))
        return data

    return make
