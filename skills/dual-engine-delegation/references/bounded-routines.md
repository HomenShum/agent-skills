# Bounded routines

A routine is a loop that somebody else can predict: it has a trigger, a limit, and an end. The example below is a performance sweep. The same shape works for flaky tests, dependency updates, or documentation gaps.

## The sweep

```text
1. Profile the real workload (flame graph)
2. Rank the candidates by gain and risk
3. Parallel work, one worktree and one branch each
     3a. Worker A: candidate 1        3b. Worker B: candidate 2
4. Five alternating pairs + identical output
5. Adversarial review of the exact revision (recommended)
6. Fast-forward push to a draft you own
7. Clean up, report, expire
     Reference: any failed step returns to 2, while rounds remain
```

### 1. Profile

Record the workload, the machine, the revision, and the warm-up. A flame graph shows where the processor time goes: wide frames cost the most. It does not show waiting on a network or a disk unless the profiler records that, so also compare it with wall-clock time.

### 2. Rank

| Candidate | Share of total time | Best possible gain | Risk if wrong | Order |
|---|---|---|---|---|

The best possible gain is the share itself. Removing all of a frame that takes 4% of the time cannot save more than 4%. Take high gain and low risk first. Leave a high-risk candidate for a person unless it is already authorized.

### 3. Work in parallel

- Start another worker only for a candidate that touches different files.
- Set the worker limit from the machine, not from the number of ideas.
- Do not benchmark while other workers load the same machine.

### 4. Compare

| Pair | First | Second |
|---|---|---|
| 1 | Baseline | Candidate |
| 2 | Candidate | Baseline |
| 3 | Baseline | Candidate |
| 4 | Candidate | Baseline |
| 5 | Baseline | Candidate |

Alternating the order spreads out warm caches and drift. Report every observation, the median of the paired differences, and the spread. If the differences point in both directions, call it inconclusive. Five pairs are a cheap screen, not a statistical guarantee. Use more when the gain is close to the noise.

Then check parity: same input, same output, same errors. A faster result with a different output has failed.

### 5 and 6. Review and push

The destination project's declared review gates decide which review a push needs. This routine adds no gate of its own.

Recommended before a push to a pull-request branch: an independent [adversarial review](adversarial-review.md) that accepts this exact revision. If you skip it, say so in the summary.

Keep these safe-push conditions in every case:

- you own the branch, and its pull request is still a draft;
- the remote has not moved since you last read it, so the push is a fast-forward;
- the project's own required checks are respected.

Skip any pull request that somebody already approved. Never force a push to get past a difference.

One exception: a dropped lane may be pushed to a separate `record/*` branch so that its work is not lost. Mark the last commit message as rejected, open no pull request, and push only if pushing is authorized. Otherwise keep the worktree.

### 7. Finish

Clean up with [resource hygiene](resource-hygiene.md). Write one summary: what improved and by how much, what was rejected and why, what was not measured, and the next action.

## Stop rules

Stop at the first of these:

- every acceptance check passes;
- the expiry time or the round limit is reached;
- two rounds in a row bring no accepted improvement;
- the same command fails twice in the same way;
- a second writer appears on a branch;
- the next step needs a person.

If a scheduler starts the routine, put the expiry in the schedule as well as in `CHECKLIST.md`. A routine that forgets to end keeps spending after its purpose is gone. Renewal is a person's decision.
