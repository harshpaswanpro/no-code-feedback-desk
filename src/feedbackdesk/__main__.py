"""feedbackdesk run        rebuild results/, assets/ and docs/tool/index.html from data/
feedbackdesk review     list suggested reports that nobody has read yet, in results/to_read.csv"""

import argparse
import json
import logging
import sys
from pathlib import Path

import pandas as pd
import yaml

from . import backlog, charts, feedback, rank, site

log = logging.getLogger("feedbackdesk")


def read_inputs(root: Path) -> tuple[dict, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    cfg = yaml.safe_load((root / "config.yml").read_text(encoding="utf-8"))
    data = feedback.load(root / "data" / "issues.csv")
    return cfg, data, feedback.customers_only(data, cfg), pd.read_csv(root / "data" / "review.csv")


def review(root: Path) -> int:
    cfg, _, customers, answers = read_inputs(root)
    todo = feedback.suggest(customers, cfg["problems"]).merge(answers, on=[*feedback.KEY, "problem"], how="left")
    todo = todo[todo["fits"].isna()].merge(customers[[*feedback.KEY, "title"]], on=feedback.KEY)
    (root / "results").mkdir(exist_ok=True)
    todo.to_csv(root / "results" / "to_read.csv", index=False, lineterminator="\n")
    log.info("%s reports to read: fill in `fits` with yes or no and add them to data/review.csv", len(todo))
    return len(todo)


def run(root: Path) -> dict:
    cfg, data, customers, answers = read_inputs(root)
    stories = backlog.load_stories(root / "stories.yml", cfg["problems"])
    hits = feedback.confirmed(customers, answers, cfg["problems"])
    desk = rank.Desk(customers, hits, cfg)
    table = desk.table().merge(desk.repeat(), on="problem")
    log.info("%s reports, %s from customers, %s confirmed", len(data), len(customers), len(hits))

    year = data[data["created"].between(pd.Timestamp(cfg["window"]["start"]), pd.Timestamp(cfg["window"]["end"]))]
    funnel = feedback.mark_writers(data, cfg["customer"]).loc[year.index].value_counts()
    strict = {}
    for limit in (2, 1):
        fewer = {**cfg, "customer": {**cfg["customer"], "most_reports_a_month": limit}}
        some = feedback.customers_only(data, fewer)
        strict[str(limit)] = sorted(
            rank.Desk(some, feedback.confirmed(some, answers, cfg["problems"]), fewer).table().query("in_sprint")["problem"]
        )
    summary = {
        "collected": len(data),
        "in_the_year": len(year),
        "tagged_user_by_github": int((~year["link"].isin([*feedback.STAFF, "bot"])).sum()),
        "funnel": {k: int(v) for k, v in funnel.items()},
        "customers": int(customers["writer"].nunique()),
        "suggested": len(feedback.suggest(customers, cfg["problems"])),
        "confirmed": len(hits),
        "customers_with_a_listed_problem": int(hits["writer"].nunique()),
        "sprint": list(table.loc[table["in_sprint"], "problem"]),
        "sprint_points": int(table.loc[table["in_sprint"], "effort"].sum()),
        "loudest": table.sort_values("people", ascending=False)["problem"].iloc[0],
        "sprint_if_customers_report_at_most": strict,
        "in_sprint_share": {r.problem: round(r.sprint_share, 4) for r in table.itertuples()},
    }

    proof = backlog.evidence(desk.hits, cfg["products"])
    results = root / "results"
    backlog.write(results, table, stories, proof)
    table.round(6).to_csv(results / "ranking.csv", index=False, lineterminator="\n")
    (results / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    charts.draw(root / "assets", summary, table)
    site.write_page(root / "docs" / "tool" / "index.html", site.page_data(table, stories, proof, summary, cfg))
    log.info("next sprint: %s", ", ".join(table.loc[table["in_sprint"], "name"]))
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="feedbackdesk", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["run", "review"])
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        {"run": run, "review": review}[args.command](args.root)
    except (FileNotFoundError, ValueError) as error:
        log.error("%s", error)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
