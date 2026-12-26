# Worked example (synthetic): one week with a redesign and three agents

The maintainer, the project and all numbers are invented.

## Monday, 08:30: the outcome and the anti-vision

**Outcome:** by Friday, one large customer file exports correctly with the new design.

**Anti-vision:** "Friday, 17:00. The design is a document nobody tried. Three agents changed the export folder. I answered 60 messages."

| Failure | Early check |
|---|---|
| Nobody tried the design | One small file goes through by Tuesday |
| Three agents in one folder | One writer for `export/`, and it is me |
| Messages ate the day | Messages at 12:00 and 16:00 only |

## Monday's plan

**Three hours, 08:45 to 11:45: redesign the export.** By the end: the data flow on one page, and one failing test for the smallest case.

**Three urgent items, need the maintainer:**

1. Roll back yesterday's release, or fix it forward? An agent has listed the three affected cases and recommends a rollback.
2. Answer a contributor who has waited four days.
3. Approve the wording of a public notice. An agent drafted it. The maintainer sends it.

**Three maintenance items, go to agents:**

| Item | May change | Done when | Stop at |
|---|---|---|---|
| Update two test libraries | `requirements-dev.txt`, branch `deps/*` | All tests pass; draft opened | 12:00 |
| Sort new issues | Labels only | Each new issue has one label | 11:00 |
| Find broken links in the docs | Nothing; report only | A list with file and line | 11:00 |

## What happened

- 09:40: the library agent finds that one update needs a newer language version. That is a decision, so it writes the question with a safe default (skip that library) and finishes the other one. It does not interrupt.
- 11:45: the page exists. The failing test does not. The maintainer cuts scope: the test moves to Tuesday's block, and it is written down.
- 12:00: seven minutes for the agents' questions, all in one place.

## Wednesday: a short day

A family appointment leaves 90 minutes. The plan becomes one block, one urgent item, and one maintenance item. The rest moves to Thursday on purpose, not by accident.

## Friday: the weekly review

| Lane | Result | Next |
|---|---|---|
| Redesign | The small file works; the large file fails on memory | Next week's hard project |
| Test libraries | One updated, one skipped | Archived; the question is carried forward |
| Issue labels | 14 of 14 labeled | Archived |
| Broken links | 9 found, 9 fixed | Archived; the check now runs before each release |

- **Unresolved:** raise the minimum language version? Owner: the maintainer. By Wednesday. Default: no change.
- **Lesson:** "Try one real large file on day one." It goes into the design checklist.

## What the maintainer tells people

> Small exports work with the new design, and the output matches the old one in all 8 test files. The large customer file still runs out of memory, so nothing is released. Next week is only about that file.

The week missed its outcome. The report says so in its second sentence, and the next step is clear.
