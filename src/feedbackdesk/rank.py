"""Rank the problems, fill one sprint, and check how much of the answer is luck."""

import numpy as np
import pandas as pd


def still_waiting(reports: pd.DataFrame, days: int) -> pd.Series:
    """True when the report was not fixed within `days`. Closing it as "not planned" is not a fix.

    Duplicates are left empty: their answer sits in another report.
    """
    fixed = (reports["outcome"] == "completed") & ((reports["closed"] - reports["created"]).dt.days <= days)
    return (~fixed).astype("boolean").mask(reports["outcome"] == "duplicate")


class Desk:
    """Customers by problems, one row per customer, so every count is a count of people."""

    def __init__(self, customers: pd.DataFrame, hits: pd.DataFrame, cfg: dict):
        self.cfg, self.problems = cfg, list(cfg["problems"])
        self.effort = np.array([p["effort"] for p in cfg["problems"].values()], dtype=float)
        self.people = customers[["product", "writer"]].drop_duplicates().reset_index(drop=True)
        self.products = sorted(self.people["product"].unique())
        self.hits = hits.assign(waiting=still_waiting(hits, cfg["waiting_days"]))
        row = {w: i for i, w in enumerate(self.people["writer"])}
        self.asked, self.reports, self.waiting = (np.zeros((len(row), len(self.problems))) for _ in range(3))
        for h in self.hits.itertuples():
            i, j = row[h.writer], self.problems.index(h.problem)
            self.asked[i, j] = 1
            if h.waiting is not pd.NA:
                self.reports[i, j] += 1
                self.waiting[i, j] += h.waiting

    def measure(self, weight: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
        """Share of customers with each problem (every product counts equally), and share of reports left waiting."""
        weight = np.ones(len(self.people)) if weight is None else weight
        shares = []
        for product in self.products:
            w = weight * (self.people["product"] == product).to_numpy()
            shares.append(w @ self.asked / w.sum())
        reports = weight @ self.reports
        waiting = np.divide(weight @ self.waiting, reports, out=np.zeros(len(self.problems)), where=reports > 0)
        return np.mean(shares, axis=0), waiting

    def table(self) -> pd.DataFrame:
        share, waiting = self.measure()
        by_product = self.hits.groupby("problem")["product"].nunique()
        out = pd.DataFrame(
            {
                "problem": self.problems,
                "name": [p["name"] for p in self.cfg["problems"].values()],
                "people": self.asked.sum(axis=0).astype(int),
                "reports": [int((self.hits["problem"] == p).sum()) for p in self.problems],
                "products": [int(by_product.get(p, 0)) for p in self.problems],
                "share": share,
                "waiting": waiting,
                "unmet": share * waiting,
                "effort": self.effort.astype(int),
            }
        )
        out["per_point"] = out["unmet"] / out["effort"]
        out["in_sprint"] = fill(out["unmet"].to_numpy(), self.effort, self.cfg["sprint_points"])
        return out.sort_values("per_point", ascending=False, kind="stable").reset_index(drop=True)

    def repeat(self) -> pd.DataFrame:
        """How often each problem makes the sprint when customers are resampled and every effort guess is off."""
        rng = np.random.default_rng(self.cfg["seed"])
        groups = [np.flatnonzero(self.people["product"] == p) for p in self.products]
        picked = np.zeros((self.cfg["runs"], len(self.problems)), dtype=bool)
        for run in picked:
            weight = np.zeros(len(self.people))
            for g in groups:
                weight[g] = rng.multinomial(len(g), np.full(len(g), 1 / len(g)))
            share, waiting = self.measure(weight)
            effort = np.maximum(1, np.round(self.effort * np.exp(rng.normal(0, 0.4, len(self.effort)))))
            run[:] = fill(share * waiting, effort, self.cfg["sprint_points"])
        return pd.DataFrame({"problem": self.problems, "sprint_share": picked.mean(axis=0)})


def fill(value: np.ndarray, effort: np.ndarray, points: int) -> np.ndarray:
    """The set of problems worth most that still fits in the sprint (exact, by dynamic programming)."""
    best = np.zeros(points + 1)
    taken = np.zeros((len(value), points + 1), dtype=bool)
    for i, (v, e) in enumerate(zip(value, effort.astype(int), strict=True)):
        if e > points or v <= 0:
            continue
        gain = best[: points + 1 - e] + v
        better = gain > best[e:]
        taken[i, e:] = better
        best[e:] = np.where(better, gain, best[e:])
    chosen, left = np.zeros(len(value), dtype=bool), points
    for i in range(len(value) - 1, -1, -1):
        if taken[i, left]:
            chosen[i], left = True, left - int(effort[i])
    return chosen
