import pandas as pd
import pytest

from feedbackdesk import feedback


def save(tmp_path, rows):
    path = tmp_path / "issues.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    return path


@pytest.mark.parametrize(
    ("rows", "message"),
    [
        ([{}, {}], "same report twice"),
        ([{"title": " "}], "without a title"),
        ([{"outcome": "maybe"}], "unknown outcome"),
        ([{"closed": "2026-02-01", "outcome": "completed"}], "closed before"),
    ],
)
def test_bad_data_is_refused(tmp_path, report, rows, message):
    with pytest.raises(feedback.DataError, match=message):
        feedback.load(save(tmp_path, [report(**r) for r in rows]))


def test_a_missing_column_is_named(tmp_path, report):
    row = report()
    del row["link"]
    with pytest.raises(feedback.DataError, match="link"):
        feedback.load(save(tmp_path, [row]))


@pytest.mark.parametrize(
    ("changed", "who"),
    [
        ({}, "customer"),
        ({"link": "bot"}, "bot"),
        ({"link": "member"}, "known staff"),
        ({"link": "contributor"}, "contributes code"),
        ({"title": "[Task]: Add a button"}, "internal task"),
        ({"title": "Fixes for redis cypress spec"}, "internal task"),
        ({"title": "Task board shows no cards"}, "internal task"),
        ({"title": "The task board shows no cards"}, "customer"),
    ],
)
def test_who_wrote_it(cfg, report, frame, changed, who):
    assert feedback.mark_writers(frame([report(**changed)]), cfg["customer"]).tolist() == [who]


def test_a_writer_with_many_reports_in_one_month_is_not_a_customer(cfg, report, frame):
    busy = [report(number=n, writer=1) for n in range(4)]
    steady = [report(number=10 + n, writer=2, created=f"2026-0{n + 1}-05") for n in range(4)]
    who = feedback.mark_writers(frame(busy + steady), cfg["customer"])
    assert who[:4].eq("reports too often").all() and who[4:].eq("customer").all()


def test_only_the_chosen_year_counts(cfg, report, frame):
    rows = [report(number=n, writer=n, created=d) for n, d in enumerate(["2025-11-21", "2025-11-22", "2026-11-21", "2026-11-22"])]
    assert feedback.customers_only(frame(rows), cfg)["number"].tolist() == [1, 2]


@pytest.mark.parametrize(
    ("title", "problem"),
    [
        ("Date picker saves the wrong date", "dates"),
        ("CSV import skips rows", "imports"),
        ("LDAP sign-in fails", "signin"),
        ("无法导出", "exports"),
        ("Update silently ignored", "silent"),
    ],
)
def test_words_find_the_problem(cfg, report, frame, title, problem):
    assert problem in feedback.suggest(frame([report(title=title)]), cfg["problems"])["problem"].tolist()


def test_unread_suggestions_stop_the_run(cfg, report, frame):
    customers = frame([report(title="CSV import skips rows")])
    nothing = pd.DataFrame(columns=["product", "number", "problem", "fits"]).astype({"number": int})
    with pytest.raises(feedback.DataError, match="no answer"):
        feedback.confirmed(customers, nothing, cfg["problems"])


def test_only_reports_answered_yes_are_kept(cfg, report, frame):
    customers = frame([report(number=1, title="CSV import skips rows"), report(number=2, title="CSV import skips rows")])
    answers = feedback.suggest(customers, cfg["problems"]).assign(fits=lambda d: ["yes" if n == 1 else "no" for n in d["number"]])
    assert feedback.confirmed(customers, answers, cfg["problems"])["number"].unique().tolist() == [1]
