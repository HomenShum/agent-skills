# Worked example (synthetic): release checks on a phone

The checks, the export tool and every number here are invented. The finished file is [the template](../references/widget-template.html).

## The request

"Turn these release checks into something I can read on my phone before the 10:00 call."

The input is a list of 20 checks: 18 passed, one failed, and one did not run.

## Choosing the headline

| Candidate | Verdict |
|---|---|
| "90% passed" | Rejected. It sounds fine and hides the blocked release |
| "19 of 20 passed" | Rejected. It counts the check that never ran as a pass |
| "2 blocked" with "18 of 20 checks passed" below | Chosen. It answers the question and shows the denominator |

## The four cards

Each card follows the [card schema](../references/card-schema.md): **Antecedent** (what happened & why) → **Action** (what was done) → **Advancement** (what changed & what's next).

| Card | Antecedent: What happened & why | Action: What was done | Advancement: What changed & what's next |
|---|---|---|---|
| Outcome | Yesterday six checks were blocked, so the release was on hold | Four of the six were fixed overnight | 18 of 20 pass; two still block the release, so it stays on hold |
| Evidence | The release owner needs results for the candidate revision before the 10:00 call | Checks ran on `example-candidate` and passing results were saved | 18 saved results apply to that revision; two checks remain |
| Exceptions | The export dropped a column; the phone check did not run | An export fix was prepared; the phone check needs a person with a phone | One failed and one unknown result remain; test the export fix, then run the phone check |
| Decision | One export check failed and one phone check has no result | The export fix was prepared | Hold the release; the release owner runs the export test, then the phone check, today |

Each card can be copied onto a handwritten journal page as three stacked sections under a date and topic. That preserves the chain of cause and effect instead of leaving only a list of completed tasks.

## Checking it

```text
$ python3 scripts/check_widget.py references/widget-template.html
0 structural defects. Swipe, layout and the truth of each number still need a person.
```

Then a person opens it on a phone, swipes through four cards, and compares 18, 1 and 1 with the source list.

## The stale state

The source time is 09:40 and the threshold is 60 minutes. A reader who opens the file at 11:00 sees "Stale: 1 h old" in the warning color. The headline is still there, but nobody mistakes it for the current state.

## A bad version, for contrast

The first draft put a green "All systems go" on the tile, because the failed check was "being looked at". The deck had nine cards, and the decision sat on the ninth. The rewrite moved the blocked count to the tile and cut the deck to four cards.
