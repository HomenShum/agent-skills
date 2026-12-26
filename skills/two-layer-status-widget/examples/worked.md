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

| Card | Takeaway | Support |
|---|---|---|
| Outcome | Two checks still block the release | Six were blocked yesterday; four were fixed |
| Evidence | Passed on the named revision | 18 saved results for `example-candidate` |
| Exceptions | One failed, one has no result | The export dropped a column; the phone check did not run |
| Decision | Hold the release until both are clear | Release owner, today: export test, then phone check |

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
