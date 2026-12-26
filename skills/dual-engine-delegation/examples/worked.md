# Worked example (synthetic): a slow export, two engines, one bounded sweep

The tool, the revisions and every number here are invented.

## The request

"The CSV export takes two minutes for large customers. Make it faster without changing the file. Stop by 18:00."

## The setup

- **Done when:** the median export time drops by at least 10% on the sample file, and the output file is identical byte for byte.
- **May change:** `export/`, and pushes to branches named `perf/*` and `record/*`. **Ask first:** merging, or changing the file format.
- **Limits:** two workers, three rounds, expires 18:00 local time.
- **Roles:** engine A plans and reviews. Engine B implements in two separate sessions. A second session of engine A, which has not seen the plan, does the pre-push review.

## Profile and rank

| Candidate | Share of time | Risk | Order |
|---|---|---|---|
| Date formatting builds a new formatter for each row | 31% | Low | 1 |
| Rows are written one at a time | 22% | Medium: buffering changes what remains after a crash | 2 |
| Column lookup by name | 4% | Low | Not taken: it cannot save more than 4% |

## Two workers, two results

**Worker 1, formatter reuse.** Five alternating pairs, in seconds:

| Pair | Baseline | Candidate | Difference |
|---|---|---|---|
| 1 | 122 | 105 | -17 |
| 2 | 118 | 103 | -15 |
| 3 | 121 | 106 | -15 |
| 4 | 119 | 104 | -15 |
| 5 | 120 | 105 | -15 |

The median difference is -15 seconds, from a median baseline of 120: 12.5% faster. The output is identical.

**Worker 2, buffered writes.** It is 19% faster. The parity check fails: the last 40 rows are missing when the export is cancelled and resumed.

## Review

The reviewer gets the goal, both diffs, and the raw results.

- Worker 1: "The formatter is shared between threads. Two exports at once could mix time zones." The worker adds a test with two exports in different zones. The test fails, the worker keeps one formatter per export, and the test passes. The revision changed, so the five pairs run again: the median difference is -14 seconds, or 11.7%. The reviewer accepts the new revision.
- Worker 2: "Revise. Rows are lost on resume." All three rounds are used, so the lane is dropped and its reason is written on a decision card.

## The end, at 17:20

Worker 1's branch is pushed to its draft pull request as a fast-forward. An older, approved pull request in the same folder is not touched. Worker 2's work goes to `record/buffered-writes`, marked rejected and with no pull request, before its worktree is removed. The routine ends 40 minutes early, because the acceptance checks pass and no rounds remain.

> The export is about 12% faster on the sample file, and the file is identical. Buffered writes were faster still but lost rows after a cancel, so they are not included. Exports above one million rows were not measured. Next: a maintainer reviews the draft.

**What this shows:** the review caught a fault that the benchmark could not, and the handoff files held enough for either engine to continue.

**What it does not show:** that two engines beat one. No comparison was run.
