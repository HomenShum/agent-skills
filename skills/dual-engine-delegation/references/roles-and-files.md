# Roles and files

## Roles

The named engines are illustrations of a split, not an availability claim, a ranking, or a default.

| Role | Strength it needs | Illustrative engine |
|---|---|---|
| Planner, human-facing writer, pre-push reviewer | Holds the whole picture, questions premises, writes clearly | Codex Astra |
| Implementation worker | Stays inside a tight specification over many edits | Claude Opus |
| Interactive lane coordinator | Runs several lanes with a person nearby | Claude Code Duet |
| Second advisor for risky design or research | Cross-examines a consequential decision | Fable |

How to choose for your own work:

1. Read what each host offers today. A model named in an old file may be gone.
2. Look at your last few results of this kind. Which engine finished without rework?
3. If you have no record, give both the same small task and compare the outputs.
4. Write the choice and its date in `CHECKLIST.md`. Revisit it when a role fails twice.

Do not let the planner and the reviewer be one session. If only one engine is available, use a fresh session that gets the goal, the diff, and the evidence, but not the writer's explanation.

## Where the files live

Put them in one folder that the project already allows, for example `work/<task>/`. Keep them out of a public repository if they mention private work. One session owns `CHECKLIST.md`. Workers report through their own result file, so two writers never edit the same page.

## CHECKLIST.md template

```markdown
# <Outcome in one sentence>

Owner of this file: <role>. Expires: <date, time, zone>. Rounds: <used> of <limit>.

## Done when
- [ ] <command or file, and the expected result>

## May change / ask first
- May change: <folders, branch pattern>
- Ask a person: <merge, send, delete, paid run, production write>

## Tasks
| Id | Task | Owner (one) | Branch and worktree | Status | Evidence | Next action |
|---|---|---|---|---|---|---|

Status is one of: not started, running, blocked, in review, done, dropped.

## Handoff note
Last verified revision: <revision>. Do next: <one step>. Do not repeat: <approach that failed, and why>.
```

## DECISION_CARDS.md template

```markdown
## D<number>: <decision in one sentence> (<date>)
- Options considered: <a>, <b>, change nothing
- Evidence: <link to a result file or source>
- Why: <reason>
- Not sure about: <uncertainty>
- Reopen if: <observable condition>
- Decided by: <person or role>
```

Do not edit an old card. Add a new one that names the card it replaces.

## Result file shape

Synthetic values:

```json
{
  "synthetic": true,
  "task_id": "export-01",
  "owner_role": "implementation-worker",
  "base_revision": "example-base",
  "candidate_revision": "example-candidate",
  "status": "in review",
  "measurements": {"unit": "s", "baseline": [122, 118, 121, 119, 120], "candidate": [105, 103, 106, 104, 105]},
  "checks": [
    {"name": "output-parity", "verdict": "passed", "evidence": "evidence/parity.txt"},
    {"name": "large-file", "verdict": "not run", "evidence": null}
  ],
  "remaining": ["Independent review", "Large-file check"]
}
```

- Use `null` for a missing number. Zero is a measurement.
- Verdicts are `passed`, `failed`, `blocked`, or `not run`. Never fold "not run" into "passed".
- Keep every raw observation, not only the average.
- When `candidate_revision` changes, the old checks no longer count for it.
