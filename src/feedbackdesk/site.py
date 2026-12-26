"""Write docs/tool/index.html: one self-contained page with a phone app that breaks the way customers describe."""

import json
from pathlib import Path

import pandas as pd


def page_data(table: pd.DataFrame, stories: dict, proof: pd.DataFrame, summary: dict, cfg: dict) -> dict:
    problems = []
    for r in table.itertuples(index=False):
        said = proof[proof["problem"] == r.problem]
        problems.append(
            {
                "key": r.problem,
                "name": r.name,
                "people": r.people,
                "products": r.products,
                "waiting": round(r.waiting, 4),
                "unmet": round(r.unmet, 6),
                "effort": r.effort,
                "sure": round(r.sprint_share, 4),
                "said": [[s.product, s.title, s.link, bool(s.waiting)] for s in said.head(6).itertuples()],
                **{k: stories[r.problem][k] for k in ("story", "acceptance", "edge_cases", "measure")},
            }
        )
    return {"points": cfg["sprint_points"], "days": cfg["waiting_days"], "problems": problems, "funnel": summary["funnel"]}


def write_page(out: Path, data: dict) -> None:
    template = Path(__file__).with_name("phone_template.html").read_text(encoding="utf-8")
    if template.count("/*DATA*/null") != 1:
        raise ValueError("the page template has no single data slot")
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(template.replace("/*DATA*/null", text), encoding="utf-8", newline="\n")
