"""Load the feedback, keep the customers' part of it, and attach the problem each report describes."""

import re
from pathlib import Path

import pandas as pd

FIELDS = ["product", "number", "title", "labels", "created", "closed", "outcome", "comments", "reactions", "link", "writer"]
OUTCOMES = {"open", "reopened", "completed", "not_planned", "duplicate"}
STAFF = ["owner", "member", "collaborator"]
KEY = ["product", "number"]


def matches(titles: pd.Series, words: str) -> pd.Series:
    pattern = re.compile(words, re.IGNORECASE)
    return titles.map(lambda t: bool(pattern.search(t)))


class DataError(ValueError):
    """The input is not fit to use."""


def load(path: Path) -> pd.DataFrame:
    data = pd.read_csv(path, keep_default_na=False)
    missing = [c for c in FIELDS if c not in data]
    if missing:
        raise DataError(f"{path.name} has no column {', '.join(missing)}")
    if data.empty:
        raise DataError(f"{path.name} is empty")
    if data.duplicated(KEY).any():
        raise DataError(f"{path.name} holds the same report twice")
    if (data["title"].str.strip() == "").any():
        raise DataError(f"{path.name} holds a report without a title")
    unknown = set(data["outcome"]) - OUTCOMES
    if unknown:
        raise DataError(f"{path.name} holds an unknown outcome: {', '.join(sorted(unknown))}")
    data["created"] = pd.to_datetime(data["created"], format="%Y-%m-%d")
    data["closed"] = pd.to_datetime(data["closed"].replace("", None), format="%Y-%m-%d")
    if (data["closed"] < data["created"]).any():
        raise DataError(f"{path.name} holds a report closed before it was opened")
    return data


def mark_writers(data: pd.DataFrame, rules: dict) -> pd.Series:
    """Say who wrote each report: a customer, or the reason it is not counted as one."""
    pace = data.groupby(["product", "writer", data["created"].dt.to_period("M")])["number"].transform("size")
    busiest = pace.groupby([data["product"], data["writer"]]).transform("max")
    who = pd.Series("customer", index=data.index)
    who[busiest > rules["most_reports_a_month"]] = "reports too often"
    who[matches(data["title"], rules["internal_titles"])] = "internal task"
    who[~data["link"].isin(rules["links"])] = "contributes code"
    who[data["link"].isin(STAFF)] = "known staff"
    who[data["link"] == "bot"] = "bot"
    return who


def customers_only(data: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    inside = data["created"].between(pd.Timestamp(cfg["window"]["start"]), pd.Timestamp(cfg["window"]["end"]))
    return data[(mark_writers(data, cfg["customer"]) == "customer") & inside].reset_index(drop=True)


def suggest(customers: pd.DataFrame, problems: dict) -> pd.DataFrame:
    """Reports whose title matches a problem's words. One report can match several."""
    found = [customers.loc[matches(customers["title"], p["look_for"]), KEY].assign(problem=key) for key, p in problems.items()]
    return pd.concat(found, ignore_index=True)


def confirmed(customers: pd.DataFrame, review: pd.DataFrame, problems: dict) -> pd.DataFrame:
    """The reports a reader agreed with. Stops if any suggestion has not been read yet."""
    hits = suggest(customers, problems).merge(review, on=[*KEY, "problem"], how="left")
    unread = hits["fits"].isna().sum()
    if unread:
        raise DataError(f"{unread} suggested reports have no answer in review.csv: run `feedbackdesk review`")
    return hits.loc[hits["fits"] == "yes", [*KEY, "problem"]].merge(customers, on=KEY).reset_index(drop=True)
