"""Runs the real data once and checks the files people will open."""

import json
import re
import shutil
from pathlib import Path

import pandas as pd
import pytest
from openpyxl import load_workbook

from feedbackdesk.__main__ import main, review, run

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    root = tmp_path_factory.mktemp("build")
    shutil.copytree(ROOT / "data", root / "data")
    for name in ("config.yml", "stories.yml"):
        shutil.copy(ROOT / name, root)
    return root, run(root)


def test_published_results_match_the_code(built):
    _, summary = built
    saved = json.loads((ROOT / "results" / "summary.json").read_text(encoding="utf-8"))
    assert saved == json.loads(json.dumps(summary))


def test_every_report_is_accounted_for(built):
    _, summary = built
    assert sum(summary["funnel"].values()) == summary["in_the_year"]
    assert summary["funnel"]["customer"] < summary["tagged_user_by_github"] / 2


def test_the_sprint_does_not_depend_on_who_counts_as_a_customer(built):
    _, summary = built
    assert all(picks == sorted(summary["sprint"]) for picks in summary["sprint_if_customers_report_at_most"].values())


def test_every_suggestion_has_been_read(built):
    root, _ = built
    assert review(root) == 0


def test_backlog_opens_in_excel_and_jira(built):
    root, summary = built
    book = load_workbook(root / "results" / "backlog.xlsx")
    assert book.sheetnames == ["Ranking", "User stories", "Evidence"]
    assert book["Evidence"].max_row == summary["confirmed"] + 1
    assert not [c for line in book["Evidence"].iter_rows() for c in line if c.data_type == "f"]
    jira = pd.read_csv(root / "results" / "jira_import.csv")
    assert (jira["Priority"] == "High").sum() == len(summary["sprint"])
    assert jira["Description"].str.contains("Acceptance criteria").all() and jira["Description"].str.contains("https://github.com/").all()


def test_page_is_one_file_with_valid_data(built):
    root, summary = built
    page = (root / "docs" / "tool" / "index.html").read_text(encoding="utf-8")
    data = json.loads(re.search(r"const D=(.*);\n", page).group(1))
    assert len(data["problems"]) == 17 and data["funnel"] == summary["funnel"]
    assert not re.search(r"<(script|link(?! rel=\"canonical\")|img)[^>]+(src|href)=", page)
    for problem in data["problems"]:
        assert re.search(rf"\b{problem['key']}:\(\)=>", page), f"the phone has no fault for {problem['key']}"


def test_missing_data_gives_a_clean_error(tmp_path):
    shutil.copy(ROOT / "config.yml", tmp_path)
    assert main(["run", "--root", str(tmp_path)]) == 1
