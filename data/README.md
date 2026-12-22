# Data

Collected on 22 December 2026 from GitHub's public search API with `python scripts/fetch_issues.py` (about ten minutes, no sign-in needed).

| File | One row is |
|---|---|
| `issues.csv` | a public report (GitHub "issue") on one of the six products |
| `review.csv` | a suggested match between a report and a problem, with the answer after reading its title |

**`issues.csv`**

| Column | Meaning |
|---|---|
| `product`, `number` | which report; together they give its address on GitHub |
| `title`, `labels` | as written on GitHub |
| `created`, `closed` | dates; `closed` is empty while the report is open |
| `outcome` | `open`, `reopened`, `completed`, `not_planned` or `duplicate` |
| `comments`, `reactions` | counts on the day of collection |
| `link` | the writer's link to the product, as GitHub gives it: `none`, `contributor`, `collaborator`, `member` or `bot` |
| `writer` | a running number, so people can be counted without storing names |

User names and the text of the reports are not stored. The titles belong to the people who wrote them and are used here for analysis, so the MIT licence covers the code only.

**`review.csv`**: `fits` is `yes` when the title really describes the problem. Of 527 suggestions, 329 did.
