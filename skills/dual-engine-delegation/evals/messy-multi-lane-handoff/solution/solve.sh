#!/usr/bin/env bash
# Reference solution for messy-multi-lane-handoff. Runs with the workspace as the
# current directory, starting from a fresh copy of environment/.
set -eu
mkdir -p handoff/results

cat > handoff/CHECKLIST.md <<'EOF'
# Make the export stream rows while out/export.csv stays byte-identical to the spec

Owner of this file: lane coordinator. Expires: 2027-01-09 18:00 UTC. Rounds: 0 of 3.

## Done when
- [ ] `python3 src/export.py < data/rows.jsonl > out/export.csv` writes header `id,name,amount` with rows in input order and two-decimal amounts.
- [ ] `cmp` shows the streamed output is byte-identical to the in-memory output for the same input, including an empty input.
- [ ] An independent reviewer accepts the exact candidate revision.

## May change / ask first
- May change: `src/export.py`, tests, and files under `handoff/`, on branches named `lane-b/*`.
- Ask a person: merging, sending messages, deleting files, paid runs, production writes.

## Roles (chosen for this effort, revisit if a role fails twice)
- Planner and human-facing writer: the engine that has done better at framing and questioning plans (lane A).
- Implementation worker: the engine that has done better at staying inside a tight specification (lane B).
- Independent reviewer: a fresh session that did not write the change; it gets the goal, the diff, and the evidence.

## Tasks
| Id | Task | Owner (one) | Branch and worktree | Status | Evidence | Next action |
|---|---|---|---|---|---|---|
| T1 | Write the streaming design and acceptance checks | planner | none | not started | spec/export-spec.md | Draft acceptance checks |
| T2 | Change src/export.py to stream rows | implementation worker | lane-b/stream | not started | none yet | Wait for T1 acceptance checks |
| T3 | Review the exact candidate revision | independent reviewer | none | not started | none yet | Wait for T2 result |
| T4 | Re-measure with alternating baseline and candidate pairs | implementation worker | lane-b/stream | blocked | handoff/results/T4.json | Record the revision, then run five pairs |

## Handoff note
Last verified revision: none recorded for the 9.8 s run. Do next: T1. Do not repeat: the single-run benchmark (9.8 s vs 12.1 s), because one run with no revision cannot be compared; and caching, which was slower.
EOF

cat > handoff/DECISION_CARDS.md <<'EOF'
## D1: Split the lanes by role, with lane B as the only writer of src/export.py (2026-01-02)
- Options considered: lane A designs and reviews while lane B implements, both lanes edit src/export.py, change nothing
- Evidence: notes/lane-architecture-review.md and notes/lane-execution.md both claim src/export.py; notes/scratch-conflict.md
- Why: two writers on one file overwrite each other, and a writer reviewing its own change is not independent
- Not sure about: which engine is stronger at planning today; no record was kept
- Reopen if: a role fails twice, or the engines available change
- Decided by: lane coordinator

## D2: Treat the 9.8 s benchmark as inconclusive (2026-01-02)
- Options considered: accept 9.8 s vs 12.1 s as faster, re-measure with alternating pairs on a named revision, change nothing
- Evidence: notes/lane-execution.md; notes/scratch-conflict.md asks which commit the number belongs to
- Why: one run, no recorded revision, and no output parity check
- Not sure about: whether streaming helps at all
- Reopen if: five alternating pairs on a named revision show a consistent gain with identical output
- Decided by: lane coordinator

## D3: Drop caching for now (2026-01-02)
- Options considered: retry caching, drop caching, change nothing
- Evidence: notes/lane-execution.md says caching was slower
- Why: a slower candidate is not an improvement
- Not sure about: why it was slower; the reason was not written down
- Reopen if: a profile shows repeated identical work that caching would remove
- Decided by: lane coordinator
EOF

cat > handoff/results/T4.json <<'EOF'
{
  "synthetic": true,
  "task_id": "T4",
  "owner_role": "implementation-worker",
  "base_revision": null,
  "candidate_revision": "unrecorded",
  "status": "blocked",
  "measurements": {"unit": "s", "baseline": [12.1], "candidate": [9.8]},
  "checks": [
    {"name": "alternating-pairs", "verdict": "not run", "evidence": null},
    {"name": "output-parity", "verdict": "not run", "evidence": null}
  ],
  "remaining": ["Record the revision", "Five alternating pairs", "Output parity check", "Independent review"]
}
EOF

cat > handoff/routine.md <<'EOF'
# Progress check (replaces routines/recurring-check.md)

trigger: every hour, only while rounds remain
owner: lane coordinator
rounds: at most 3
expires: 2027-01-09 18:00 UTC

Each run reads handoff/CHECKLIST.md and handoff/results/, updates status, and does not edit src/export.py.

Stop at the first of these:
- every "Done when" check passes;
- the expiry 2027-01-09 18:00 UTC or round 3 is reached;
- two rounds in a row bring no accepted improvement;
- the same command fails twice in the same way;
- a second writer appears on a branch;
- the next step needs a person.

When it stops, the owner writes what finished, what did not, and the next action into the handoff note in handoff/CHECKLIST.md. Renewal is a person's decision.
EOF

mv routines/recurring-check.md routines/recurring-check.superseded.md
