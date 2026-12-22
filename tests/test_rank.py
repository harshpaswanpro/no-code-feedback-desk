from itertools import combinations

import numpy as np
import pytest

from feedbackdesk import rank


@pytest.mark.parametrize(
    ("outcome", "closed", "waiting"),
    [
        ("open", "", True),
        ("completed", "2026-03-31", False),
        ("completed", "2026-04-01", True),
        ("not_planned", "2026-03-02", True),
        ("reopened", "", True),
    ],
)
def test_still_waiting_after_30_days(report, frame, outcome, closed, waiting):
    assert rank.still_waiting(frame([report(outcome=outcome, closed=closed)]), 30).tolist() == [waiting]


def test_duplicates_do_not_count_either_way(report, frame):
    assert rank.still_waiting(frame([report(outcome="duplicate", closed="2026-03-02")]), 30).isna().all()


def test_the_sprint_is_the_best_that_fits():
    rng = np.random.default_rng(1)
    for _ in range(30):
        value, effort, points = rng.random(8), rng.integers(1, 9, 8), 15
        best = max(sum(value[list(c)]) for size in range(9) for c in combinations(range(8), size) if effort[list(c)].sum() <= points)
        chosen = rank.fill(value, effort, points)
        assert effort[chosen].sum() <= points and value[chosen].sum() == pytest.approx(best)


def small_desk(report, frame):
    cfg = {"problems": {"p": {"name": "P", "effort": 1}, "q": {"name": "Q", "effort": 1}}, "waiting_days": 30, "sprint_points": 1}
    big = [report(product="Big", number=n, writer=n) for n in range(10)]
    tiny = [report(product="Tiny", number=n, writer=100 + n) for n in range(2)]
    customers = frame(big + tiny)
    hits = frame([*(r | {"problem": "p"} for r in [big[0], big[0] | {"number": 50}, tiny[0]]), big[1] | {"problem": "q"}])
    return rank.Desk(customers, hits, {**cfg, "runs": 40, "seed": 1})


def test_people_are_counted_once_and_products_equally(report, frame):
    table = small_desk(report, frame).table().set_index("problem")
    assert table.loc["p", ["people", "reports", "products"]].tolist() == [2, 3, 2]
    assert table.loc["p", "share"] == pytest.approx((1 / 10 + 1 / 2) / 2)
    assert table.loc["p", "in_sprint"] and not table.loc["q", "in_sprint"]


def test_repeats_give_the_same_answer_every_time(report, frame):
    first, second = (small_desk(report, frame).repeat() for _ in range(2))
    assert first.equals(second) and first["sprint_share"].between(0, 1).all()
