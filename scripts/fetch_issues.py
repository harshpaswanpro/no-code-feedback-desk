"""Collect public product feedback from GitHub's search API into data/issues.csv.

No sign-in is needed, but GitHub allows only 10 searches a minute without one, so a full run takes
about ten minutes. User names and message bodies are never stored: only the title, dates, labels, counts,
how GitHub describes the writer's link to the product, and a running number in place of the name.

    python scripts/fetch_issues.py
"""

import csv
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

PRODUCTS = {
    "Appsmith": "appsmithorg/appsmith",
    "ToolJet": "ToolJet/ToolJet",
    "Budibase": "Budibase/budibase",
    "NocoDB": "nocodb/nocodb",
    "Baserow": "baserow/baserow",
    "NocoBase": "nocobase/nocobase",
}
START, END, STEP = date(2024, 12, 1), date(2026, 11, 30), 91
OUT = Path(__file__).resolve().parents[1] / "data" / "issues.csv"
FIELDS = ["product", "number", "title", "labels", "created", "closed", "outcome", "comments", "reactions", "link", "writer"]


def get(url: str) -> dict:
    """Fetch one page, waiting for the allowance to refill when GitHub asks."""
    for _ in range(6):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "feedback-desk"})
            with urllib.request.urlopen(request, timeout=30) as reply:
                return json.load(reply)
        except urllib.error.HTTPError as error:
            if error.code not in (403, 429):
                raise
            reset = int(error.headers.get("x-ratelimit-reset", time.time() + 30))
            time.sleep(max(2, min(65, reset - time.time() + 1)))
    raise RuntimeError(f"GitHub kept refusing {url}")


def row(product: str, item: dict, numbers: dict) -> dict:
    link = "BOT" if item["user"]["type"] == "Bot" else item["author_association"]
    return {
        "product": product,
        "number": item["number"],
        "title": " ".join(item["title"].split()),
        "labels": "|".join(label["name"] for label in item["labels"]),
        "created": item["created_at"][:10],
        "closed": (item["closed_at"] or "")[:10],
        "outcome": item.get("state_reason") or item["state"],
        "comments": item["comments"],
        "reactions": item["reactions"]["total_count"],
        "link": link.lower(),
        "writer": numbers.setdefault((product, item["user"]["id"]), len(numbers) + 1),
    }


def main() -> None:
    rows, numbers = {}, {}
    for product, repo in PRODUCTS.items():
        first = START
        while first <= END:
            last, page = min(first + timedelta(days=STEP - 1), END), 1
            while True:
                query = f"repo:{repo} type:issue created:{first}..{last}"
                url = "https://api.github.com/search/issues?" + urllib.parse.urlencode(
                    {"q": query, "per_page": 100, "page": page, "sort": "created", "order": "asc"}
                )
                found = get(url)
                if found["total_count"] > 1000 or found["incomplete_results"]:
                    raise RuntimeError(f"{query}: {found['total_count']} results, use a shorter STEP")
                rows.update({(product, i["number"]): row(product, i, numbers) for i in found["items"]})
                if page * 100 >= found["total_count"]:
                    break
                page += 1
            first = last + timedelta(days=1)
        print(product, sum(key[0] == product for key in rows), flush=True)
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows[key] for key in sorted(rows))


if __name__ == "__main__":
    main()
