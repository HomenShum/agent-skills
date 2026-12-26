---
name: dual-engine-delegation
description: "Use when splitting a bounded task across complementary coding engines, transferring work between hosts through plain files, or coordinating parallel implementation and independent review with explicit ownership, evidence, stop conditions, and an expiry."
---
# Dual-engine delegation

A maintainer wants a slow export fixed. One engine is good at reading a profile and questioning a plan. Another is good at making a tightly specified change. Each session keeps its own memory, so the reasons get lost at every handoff, two workers edit one branch, and nobody can say which benchmark belongs to which revision.

This skill keeps the task in plain files, so any engine can pick it up, and it puts a limit on every loop.

## When to use it

- Use it when at least two engines, hosts, or accounts will touch one outcome.
- Skip it for a task that one session can finish and check by itself. A handoff has a cost.
- It does not grant permission to push, spend, or send. It does not choose a model for you.

## 1. Define one outcome and its limits

Write these before any worker starts:

1. The observable result, and the command or file that proves it.
2. What may change: folders, branch pattern, test environments.
3. What needs a person: merges, sends, deletions, paid runs, production writes.
4. The limits: number of rounds, number of workers, and an expiry time with its zone.

## 2. Assign roles from demonstrated strengths

Split by role, then pick an engine for each role from what it has done well on similar work and what is available today.

| Role | Job |
|---|---|
| Planner and writer | Frames the problem, writes acceptance, explains the result to people |
| Implementation worker | Makes one tightly specified change and collects evidence |
| Lane coordinator | Runs independent lanes side by side and surfaces conflicts |
| Independent reviewer (recommended) | Tries to break the change before it is pushed |

Independent means a session that did not write the change. One engine may hold several other roles. Named examples and how to re-check a split are in [roles and files](references/roles-and-files.md).

## 3. Write the portable handoff

Keep the state in files that need no particular app:

| File | Holds |
|---|---|
| `CHECKLIST.md` | Outcome, acceptance checks, tasks with one owner each, status, next action, expiry |
| `DECISION_CARDS.md` | Each decision, the options, the evidence, and what would reopen it |
| `results/<task-id>.json` | Revision, raw measurements, checks with verdicts, what remains |
| One Git worktree per writer | Isolated folder, named branch, known base |

Test the handoff: could a new engine continue from these files alone, without the chat? If not, a fact is missing. Templates are in [roles and files](references/roles-and-files.md).

## 4. Run bounded parallel work

1. Measure first. For performance work, profile the real workload before you name a cause.
2. Rank the candidates by expected gain and by risk.
3. Give each worker one candidate, one worktree, and one branch.
4. Compare fairly: alternate baseline and candidate in pairs, and check that the outputs are identical.
5. Send the exact revision to review.
6. Record the outcome, clean up, and let the routine expire.

"No candidate helped" is a valid result. The full loop, with stop rules, is in [bounded routines](references/bounded-routines.md).

## 5. Verify before advancing

The destination project's declared review gates decide what is required. This skill adds none. Recommended before a pull-request push: a separate reviewer reads the goal, the diff, and the evidence, and looks for:

- a fact that was assumed and never checked;
- a gap between checking a state and acting on it (time of check to time of use);
- a shallow freeze or copy, where nested data can still change;
- a comparison that favors one side;
- edge cases: empty, huge, repeated, concurrent, interrupted.

A verdict covers one revision. Recheck whatever a new commit touches. Update only the draft branches that you own. Leave approved pull requests alone, because a new push can cancel the approval. Use fast-forward pushes, and if the remote has moved, stop. See [adversarial review](references/adversarial-review.md).

## 6. Manage capacity and finish

- Rank the lanes. When disk, memory, or load gets tight, pause the lowest lane first.
- A dropped lane may go to a separate branch named `record/*`, marked rejected, with no pull request, if you may push. Otherwise keep its worktree.
- Remove a worktree only after its work is pushed, its tree is clean, and no process uses it. See [resource hygiene](references/resource-hygiene.md).
- Optional: learn from public discussions with a deduplicated log and a small test before adopting anything. See [community monitoring](references/community-monitoring.md).
- At expiry, stop. Write what was finished, what was not, and the next action. Do not extend the routine yourself.

## Limits

- These files coordinate. They are not a lock, and nothing here enforces an owner, a budget, or an expiry.
- A second engine is not automatically an independent one. If it reads the first one's conclusion before the evidence, it tends to agree.
- No cross-engine run was measured for this skill. Whether a split helps your work is something to test.

Related, by name only: `one-writer-handoff`, `budget-aware-routing`, `unattended-run-setup`, `proof-before-review`, `l0-autonomy-driver`.

## Worked example

See the [synthetic worked example](examples/worked.md).
