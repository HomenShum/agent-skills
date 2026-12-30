# Autonomous lane loop

Portable adaptation of public upstream Agent Skills #44–45. Coordination guidance,
not a scheduler, router or release authority. Respect actual platform policy,
owner time/round/process/spend limits, authorized project and account pool,
privacy and destination restrictions. Never inherit employer authorization,
allowances, accounts or data. Ask before a total commitment above the owner's
threshold (for example $1 including fees, related and recurring charges).
A threshold does not grant authority for paid runs or override stricter gates.

1. Read live state and the definition of done. Split sequential dependencies
   from independent lanes, with one authorized worktree and branch per writer.
   Dispatch already-decided work when capacity is free; otherwise queue it.
2. Brief the executor on the outcome, expected and failure cases, exact
   pass/fail checks and evidence plan. Reviewers are independent and report-only;
   the builder cannot approve its own work.
3. Run relevant QA. Count each fresh independent review only if it meets the
   declared model gate and covers the current exact head; blank/errored reviews
   are no vote. A capped reviewer does not lower the gate.
4. On a finding, freeze the revision, complete both independent reviews,
   obtain two independent diagnoses, take one evidenced recommendation and
   rerun all checks and fresh reviews. Count rounds per finding. After three
   fix rounds, escalate the same open finding once to a different eligible
   engine, within existing hard limits. If that attempt still leaves it open,
   ask the owner before another engine; stop earlier at a true gate. Other
   authorized work continues.
5. Capture best authorized pre-merge proof now. Record unreachable live tests
   as blocked, not passed. Mark ready only under actual authorization and
   declared repository gates; a required blocked check cannot be waived here.
6. Draft review messages by default. Only the authorized lead publishes
   independently reviewed, sanitized evidence to the approved destination.
   Do not bypass a denied action through alternate wording, accounts or tools.
7. Review feedback returns to the fix loop. Merge only with exact current head,
   required approvals/checks, no holds, explicit owner authorization and repo
   permission. Deployment is separately authorized and live-verified.

Keep an append-only findings log: time/time zone, reviewed commit, reviewer or
test, finding, fix and revision, verified result or still open. Keep active
worker lineage with role, verified model if known and elapsed time. Report real
milestones or true blockers. Preserve original captures privately, including
source footage; never reveal credentials, private paths or unapproved exports.
