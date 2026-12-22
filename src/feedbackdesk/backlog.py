"""Turn the ranking into things a product team can open: an Excel backlog and a file Jira can import."""

from pathlib import Path

import pandas as pd
import yaml
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .feedback import DataError

PARTS = {"story": str, "acceptance": list, "edge_cases": list, "measure": str}


def load_stories(path: Path, problems: dict) -> dict:
    stories = yaml.safe_load(path.read_text(encoding="utf-8"))
    if set(stories) != set(problems):
        raise DataError(f"{path.name} and config.yml list different problems: {', '.join(sorted(set(stories) ^ set(problems)))}")
    for key, story in stories.items():
        for part, kind in PARTS.items():
            if not isinstance(story.get(part), kind) or not story[part]:
                raise DataError(f"{path.name}: {key} has no usable {part}")
    return stories


def link(products: dict, product: str, number: int) -> str:
    return f"https://github.com/{products[product]}/issues/{number}"


def evidence(hits: pd.DataFrame, products: dict) -> pd.DataFrame:
    """Every confirmed report, still-waiting and most-discussed first within each problem."""
    out = hits.assign(heat=hits["comments"] + 2 * hits["reactions"], waiting=hits["waiting"].fillna(False).astype(bool))
    out = out.sort_values(["problem", "waiting", "heat", "number"], ascending=[True, False, False, True], kind="stable")
    out["link"] = [link(products, p, n) for p, n in zip(out["product"], out["number"], strict=True)]
    return out[["problem", "product", "number", "title", "created", "outcome", "waiting", "comments", "reactions", "link"]].reset_index(
        drop=True
    )


def _body(story: dict, row, proof: pd.DataFrame) -> str:
    parts = [
        story["story"],
        "Acceptance criteria\n" + "\n".join(f"- {a}" for a in story["acceptance"]),
        "Edge cases\n" + "\n".join(f"- {e}" for e in story["edge_cases"]),
        f"How we will know it worked\n- {story['measure']}",
        f"Evidence: {row.people} customers of {row.products} products; {row.waiting:.0%} of their reports not fixed after 30 days\n"
        + "\n".join(f"- {u}" for u in proof["link"].head(3)),
    ]
    return "\n\n".join(parts)


def _safe(text: str) -> str:
    """Stops a customer's title from being read as a formula."""
    return "'" + text if text[:1] in "=+-@" else text


def _sheet(book: Workbook, name: str, head: list[str], rows: list[list], widths: list[int], formats: dict[int, str]) -> None:
    sheet = book.create_sheet(name)
    sheet.append(head)
    for values in rows:
        sheet.append([_safe(v) if isinstance(v, str) else v for v in values])
    for cell in sheet[1]:
        cell.font, cell.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="22305C")
    for i, width in enumerate(widths, 1):
        sheet.column_dimensions[get_column_letter(i)].width = width
    for line in sheet.iter_rows(min_row=2):
        for cell in line:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            if cell.column in formats:
                cell.number_format = formats[cell.column]
            if isinstance(cell.value, str) and cell.value.startswith("https://"):
                cell.hyperlink, cell.font = cell.value, Font(color="1F5FBF", underline="single")
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions


def write(folder: Path, table: pd.DataFrame, stories: dict, proof: pd.DataFrame) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    book = Workbook()
    book.remove(book.active)
    names = dict(zip(table["problem"], table["name"], strict=True))
    ranked = [
        [i, r.name, "Next sprint" if r.in_sprint else "Later", r.people, r.products, r.share, r.waiting, r.effort, r.sprint_share]
        for i, r in enumerate(table.itertuples(index=False), 1)
    ]
    head = [
        "Rank",
        "Problem",
        "Plan",
        "Customers",
        "Products",
        "Share of customers",
        "Not fixed in 30 days",
        "Effort (guess)",
        "In sprint, of 2,000 repeats",
    ]
    _sheet(book, "Ranking", head, ranked, [7, 38, 13, 12, 10, 14, 14, 11, 16], {6: "0.0%", 7: "0%", 9: "0%"})
    told = [
        [names[p], s["story"], "\n".join(s["acceptance"]), "\n".join(s["edge_cases"]), s["measure"]]
        for p, s in ((p, stories[p]) for p in table["problem"])
    ]
    _sheet(book, "User stories", ["Problem", "Story", "Acceptance criteria", "Edge cases", "Measure"], told, [30, 48, 80, 52, 40], {})
    lines = [
        [names[r.problem], r.product, r.title, r.created.date(), r.outcome, "yes" if r.waiting else "no", r.link]
        for r in proof.itertuples()
    ]
    _sheet(
        book,
        "Evidence",
        ["Problem", "Product", "What the customer wrote", "Date", "Outcome", "Not fixed in 30 days", "Link"],
        lines,
        [34, 12, 80, 12, 13, 12, 52],
        {4: "d mmm yyyy"},
    )
    book.save(folder / "backlog.xlsx")

    jira = [
        {
            "Summary": r.name,
            "Issue Type": "Story",
            "Priority": "High" if r.in_sprint else "Medium",
            "Story Points": r.effort,
            "Labels": f"customer-feedback {r.problem}",
            "Description": _body(stories[r.problem], r, proof[proof["problem"] == r.problem]),
        }
        for r in table.itertuples(index=False)
    ]
    pd.DataFrame(jira).to_csv(folder / "jira_import.csv", index=False, lineterminator="\n")
