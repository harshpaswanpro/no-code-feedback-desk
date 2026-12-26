# No-code feedback desk

> **One sprint. What do you fix first?** The problems rivals leave waiting. Five fixes cover 47% of the unmet need.

**Customers of six no-code tools filed 987 public reports in a year. If you ran a rival tool and had one two-week sprint, what should you fix first?**

Real feedback, sorted, ranked and turned into user stories a team can start on.

### [▶ Start the sprint](https://harshpaswanpro.github.io/no-code-feedback-desk/) · [Open the full desk](https://harshpaswanpro.github.io/no-code-feedback-desk/tool/)

[![A giant phone on a building site, with tiny workers who repair its app](assets/site.jpg)](https://harshpaswanpro.github.io/no-code-feedback-desk/)

Eight faults on a giant phone, and 21 points of work. Tiny workers fix what you choose. The numbers come from the full tool behind it:

[![Finding faults in the broken app, then fixing them](assets/phone.gif)](https://harshpaswanpro.github.io/no-code-feedback-desk/tool/)

The phone app on the page is broken in 17 ways, all of them reported by real customers. Tap it to find the faults. Then spend 21 points of work and watch it heal. The full tool is one file, [`docs/tool/index.html`](docs/tool/index.html), so it also works offline.

## The answer

**Not the loudest problems. Fix the ones rivals leave waiting.**

| Fix in this sprint | Customers | Not fixed after 30 days | Effort (my guess) |
|---|---|---|---|
| Text broken in other languages | 20 | 57% | 3 points |
| Dates that come out wrong | 15 | 75% | 3 |
| Filters that miss or ignore records | 30 | 55% | 5 |
| People can't sign in | 13 | 71% | 5 |
| Files that won't upload or open | 24 | 58% | 5 |

These five fill a 21-point sprint and cover **47% of the unmet need** across all 17 problems.

The two loudest problems, linked fields (47 customers) and updates that break apps (39), stay out. They are big jobs, and rivals already fix about 6 in 10 of those reports within a month.

![Share of customers against share left waiting](assets/loud_or_neglected.png)

Each of the 17 problems has a user story, acceptance criteria, edge cases, a success measure and links to the real reports:

- [`results/backlog.xlsx`](results/backlog.xlsx): ranking, stories and all 329 pieces of evidence
- [`results/jira_import.csv`](results/jira_import.csv): the same stories, ready for Jira's CSV import

## The trap I nearly fell into

Of the year's 2,837 reports, GitHub tags only 829 as written by staff. The other 2,007 look like user feedback. **More than half of them are not from customers:** 786 come from people who write the product's code, many of them staff whose membership is private, and 230 from people who file reports faster than any normal user.

![Who wrote the year's reports](assets/who_wrote.png)

Counting them would rank the teams' own to-do lists. So a report counts only if its writer has never contributed code to the product and never filed more than three reports in one month.

## How sure is it?

- **Who counts as a customer:** allowing only two reports a month, or one, gives the same five problems.
- **Luck and effort guesses:** I repeated the ranking 2,000 times with customers drawn at random and every effort guess changed.

| Problem | In the sprint |
|---|---|
| Text broken in other languages | 77% of repeats |
| Filters | 75% |
| Dates | 73% |
| Sign-in | 67% |
| Files | 64% |
| Exports | 52% |
| Linked fields | 27% |

**The first three are good bets. Files and exports are close**, so an engineer's estimate should decide between them.

- **Reports I missed:** I read 150 random reports that matched no problem. Five of them should have.

## What I would do next

1. Ask engineers to replace my effort guesses. That could change the order more than anything else here.
2. Compare with your own support tickets. These six tools attract technical users who host the software themselves.
3. Call five customers about dates and languages before writing code.

## What is real and what is assumed

| Real | Assumed (change it in [`config.yml`](config.yml)) |
|---|---|
| 7,933 public GitHub reports on Appsmith, Baserow, Budibase, NocoBase, NocoDB and ToolJet, December 2024 to November 2026 | Effort points |
| Dates, outcomes and links of every report | 21 points in a sprint |
| 527 suggested matches, each read and answered yes or no in [`data/review.csv`](data/review.csv) | "Unmet" means not fixed after 30 days |
| | The rule for who is a customer |

**Limits**

- Only titles were read, not the full text of the reports.
- One reader sorted them. A second reader would disagree on some.
- The groups are small: 5 to 47 customers each. That is why the ranking was repeated 2,000 times.
- People who complain on GitHub are not typical customers. Those who gave up quietly are missing.
- The customer rule drops some real customers, such as those who also fixed a bug.
- Three products supply most of the reports, so every product is given equal weight.

## How it works

1. `scripts/fetch_issues.py` collects the reports from GitHub's public search. No names are stored.
2. `feedback.py` checks the data, keeps customers' reports and suggests a problem from the words in each title. The run stops if any suggestion has not been read.
3. `rank.py` multiplies the share of customers who report a problem by the share of reports left waiting, then finds the set worth most that fits in the sprint.
4. `backlog.py` joins the ranking to the stories in [`stories.yml`](stories.yml) and writes the Excel and Jira files.
5. `site.py` writes the page. The browser plans with the same rule, so changing an effort guess there plans again.

## Run it

```
pip install -e ".[dev]"
feedbackdesk run
pytest
```

`feedbackdesk run` takes about 10 seconds. After collecting newer reports, `feedbackdesk review` lists the ones nobody has read yet.

With Docker: `docker build -t feedbackdesk . && docker run feedbackdesk`

The tests cover the data checks, the customer rule, the ranking, the Excel and Jira files and the finished page. One fails if the published results stop matching the code.

## Credits

Reports come from the public GitHub pages of the six products. Details are in [`data/README.md`](data/README.md). Code: [MIT](LICENSE).

An independent project, not connected to these products or to any other no-code company.

**[See all my projects](https://harshpaswanpro.github.io/)** in one room.

## The 3D place

The entrance page is written with three.js. Its code is in `web/`. Build it with `npm install && npm run build`.
