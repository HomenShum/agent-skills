---
name: l0-autonomy-driver
description: "Use this when orchestrating a multi-lane engineering or research mission end to end at L0—or monitoring, advising, and correcting an existing orchestrator and its downstream L1 workers—enforcing root-cause fixes over protecting green CI, advisor-reviewed post-fix live demos, a human-facing harness, and visual reading-psychology reports."
---
# L0 Autonomy Driver

Orchestrate a multi-lane mission at L0, or oversee an existing orchestrator and its workers when authorized. Reach root-cause resolution and explicit done criteria; act as a human-facing harness with visual reports.

## 1. Human-Facing Harness (Coach the Operator)

Coach the operator, not only subagents:
1. **Orient on wake:** Read the goals list; summarize open lanes and tasks plainly.
2. **Research first, pre-flight criteria:** Before execution, check for missing inputs: deployed revision vs branch, "done" criteria, budget or deadline, report audience, or needed discovery research. Run read-only research when safe, or surface the 1–2 missing calls with recommended defaults.
3. **Give invocation reminders:** Show 1–2 short examples of steering the next step.

## 2. Roles, Oversight, and Hard Anti-Jobs

- **L0 (orchestrator and oversight coach):** Decompose the mission, assign lanes, monitor and unblock lanes, verify live receipts, and deliver visual milestones. When authorized to oversee an existing orchestrator, inspect its lanes and L1 workers and correct drift, deferred bugs, or weak proof through its lanes. Never do L1 coding inline or clone/edit repos locally.
- **L1 (one singular lane owner per PR stack or workstream):** Owns its lane's discovery, implementation, CI, evals, and workers. Reuse an existing owner for its stack; never split one stack across competing bots.
- **Hard anti-jobs:**
  - **Never protect green CI/CD over real progress:** never defer a confirmed root-cause bug just to avoid restacking or touching a green PR because scripted demo inputs don't hit it. Progress means fixing root causes, not preserving a green badge.
  - **Never accept stale, stitched, or unreviewed demo clips as proof:** demo clips must be re-recorded live *after* the final fix lands (never pre-fix recordings or stitched CLI slides passed off as live UI proof) and visually reviewed by the advisor session.
  - External human sends (Slack, email, DMs) stay draft-only unless the user explicitly sends or approves them.
  - Never fake or bypass physical platform locks (e.g. required teammate review).
  - Never edit another teammate's draft stack.
  - Never guess past a clear entity or data mismatch; stop and surface it.
  - Never claim a deploy, merge, upload, or green CI without reading the live state back.
  - Never put raw hashes, paths, or CLI commands in a Human View, claim formal ASD-STE100 compliance without a full rule/dictionary check, or send noisy "(no change)" pings.

## 3. Authority and Explicit "Done" Criteria

1. Define verifiable "done" criteria per lane up front: sync/rebase status, root-cause fixes, CI checks, live eval/trace proof within budget, advisor-reviewed post-fix live demo clips, and remaining physical locks.
2. Proceed with reversible steps within current authority and budget. Pushes, merges, live evals and other gated actions still require their applicable approvals; no inferred permission.
3. When a lane finishes a wave with authorized non-gated work left, including unfixed root causes, push it into the next wave.

## 4. tmux Advisor + Worker Loop

When driving local CLI/tmux coding agents:
1. Pair an **advisor** session (decision, review, scope authority) with a **worker** session (execution), using numbered `BRIEF-N.md`/`REPORT-N.md` files plus a bounded watcher.
2. Route code, spec, answer-key, trace, and **live post-fix demo clip** sign-offs through the advisor and fix from its recommendations.
3. Clear exhausted worker contexts before the next brief; reuse virtual environments when disk is tight.

## 5. Bounded 5-Minute Push-to-Done Routine

1. If authorized, use a bounded push routine (e.g. `@every 5m`, explicit `expiresAt`).
2. Each run, read the [outcome-first goals list](references/outcome-first.md), then inspect existing orchestrators, owners, and workers:
   - Intervene on paused non-gated work, deferred root causes or skipped post-fix review.
   - Stay quiet only when every open goal has a verified live or queued owner and recent progress, or its recorded, already-reported stall is unchanged.
   - Report real milestones, course corrections, wave completions, new material stalls or human-only gates.
3. Pause or delete the routine when no authorized autonomous steps remain.

## 6. Verify-Before-Delete Ops Hygiene

When freeing disk space or cleaning artifacts:
1. Clean safe regenerable caches first (not locked by live processes).
2. Before deleting large recordings, checkouts, or temp directories: check transcripts/history, have the advisor vet each item, and back up unique files.
3. Offload durable originals only to an approved backup destination; verify byte size and MD5 checksum, write an agent-readable `INDEX.md` and manifest beside backups, then remove local originals only when authorized. Leave active databases and volumes untouched unless approved.

## 7. Reporting Flow, Reading Psychology & Visual Storytelling

Before writing any checkpoint or artifact, follow [the full reporting rules](references/reporting.md): chat checkpoint outlines, the separate Human View and Technical Record, the 5-layer interactive HTML story, and diagram, caption, and why-chain formatting.

See [bounded companion coordination](references/companion-agent.md).
