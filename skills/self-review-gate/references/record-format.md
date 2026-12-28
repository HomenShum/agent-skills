# Gate record

One JSON object per action, with no duplicate fields. Fields the checker reads:

| Field | Tier | Meaning |
|---|---|---|
| `action` | all | One line: what you are about to do. |
| `tier` | all | 0, 1, or 2, as you sorted it. |
| `reversible` | all | `true` only when a recorded command undoes it fully. |
| `categories` | all | Owner-only tags, if any. Any tag forces Tier 2. |
| `revert` | 0, 1 | The exact command or steps that undo the action. |
| `tip` | 1 | Commit SHA the checks and review ran on. |
| `blast_radius` | 1 | What else it could break, and the one fact it is safe because of. |
| `checks` | 1 | List of `{command, exit_code, observed, revision}`. `exit_code` must be the integer 0 and `revision` must equal `tip`. |
| `review` | 1 | `{kind, author_is_reviewer, saw_author_reasoning, revision, evidence, verdict, findings}`. `verdict` must be `PASS` on this tip. `evidence` must be a saved file that says `Reviewed revision: <tip>`, names no other revision, has no more `Finding:` lines than `findings` entries, and ends with a line reading only `PASS`. `findings` is required, empty when there were none. |
| `review.findings` | 1 | List of `{title, disposition, evidence}`; disposition is fixed, rejected, duplicate, or unresolved. |
| `post_verify` | after acting | One check object, or a list, run against the landed result. A failure returns `revert` whatever else the record says. |
| `evidence` | optional | Pointer for the log row; defaults to `review.evidence`. |

`categories` is a list of strings. An unknown tag blocks, so a typo cannot slip past. Owner-only categories: external-send, shared-merge, secret, paid-over-cap, delete-user-data, kill-process, infra-restart, answer-key, force-push, skip-checks, permission-change.

## Bounded release record

Release requires tier 1 and every ordinary check/reviewer requirement, plus
`--release` and the `release` object below. A record containing `release` is
checked even without the flag. The helper intentionally does not infer release
intent from free text. Existing nonrelease records still work; callers must
explicitly choose this mode for a release. There is no automatic release action.

Add these fields (all required; unexpected fields block). Evidence strings are
nonempty single-line local handles or source references whose authenticity and
scope the host/reviewer checks **before** constructing the record.

| Field | Meaning |
|---|---|
| `kind`, `visibility` | Only `public-docs` + `public`, or `owner-private-static` + `owner-only`. The latter requires actual verified owner-only access and no widening, not a private label in the app itself. |
| `destination`, `authorization_evidence` | Stable exact repository/ref or site identity, plus scoped owner authorization receipt. |
| `base`, `observed_base`, `observed_head`, `candidate_tree`, `ref_evidence` | Full lowercase 40-character Git SHAs (not abbreviated): reviewed base and composition tree, freshly fetched destination base and head. Observed base must equal base; observed head must equal top-level `tip`. Ref receipt should bind the destination, observed time, and composition calculation. SHA-256 Git repos and non-Git release representations are outside this narrow gate. |
| `trigger_inventory_complete`, `automatic_effect`, `trigger_evidence` | `true` and `verified-non-mutating` only. Review source and effective workflow triggers, reusable workflows, CI settings and host integrations for the release and proposed rollback before making the assertion. Unknown or mutating automatic effects (including provider commands using deploy keys) are outside this gate even if a separate owner-approved route might be possible. Ordinary read-only conformance/security CI can qualify. No hidden provider runtime, deployment, exposure or new access grants. |
| `max_incremental_cents`, `approved_cap_cents`, `cost_evidence` | Integer cents, both nonnegative, bound <= cap (including triggered jobs/builds, linked fees, retries and any authorized rollback). Unknown, absent, boolean, fractional or over-cap values block. A zero claim needs evidence, not an assumption that public GitHub is always free. |
| `private_material`, `privacy_evidence` | `verified-none` only, from outgoing diff/assets review including private media, secrets, unrelated data and linked evidence. Applies even to owner-private site publication. Unknown/incomplete blocks. |
| `review_sha256` | Lowercase full SHA256 of local independent reviewer output within the packet. This is integrity, not a signature or proof of author identity. |
| `landed` | Only when top-level `post_verify` exists: `{revision, observed_revision, tree, destination, visibility, evidence, rollback}` from actual readback. `revision` is a full landed source commit SHA (deployment source identity needs actual host evidence); fresh `observed_revision` must equal it. Tree/scope must match reviewed candidate, and every post check must have an integer exit code and bind to landed revision. `rollback` may be null for a passing post check; an observed failed check requires the exact structured rollback receipt below before emitting `revert`. Missing, stale, malformed or mismatched readback, verification or authority is a BLOCKED/manual incident, not a rollback command. |

A rollback receipt is `{authorized, revision, tree, destination, visibility, action, evidence}`. `authorized` must be `true`; revision/tree/destination/visibility must equal the current landed readback; `action` must match the top-level `revert` steps exactly; evidence must refer to the actual scoped rollback authorization, including trigger/cost impact. A valid record with an exact landed nonzero exit can emit `revert`; it still does not grant permission or execute anything. Re-read destination and check rollback scope/authority immediately before performing the separately authorized operation. A moved target, wrong tree/scope, stale check, missing authority or malformed result requires manual incident investigation; do not apply the legacy nonrelease automatic-revert convention. Legacy nonrelease behavior is unchanged.

Independent reviewer file requires the original final `PASS` and one exact line for each value, with no conflicting duplicate lines:

```text
Reviewed revision: <full 40-char tip>
Reviewed release base: <full 40-char base>
Reviewed release tree: <full 40-char prospective composition tree>
Reviewed release destination: <exact destination>
Reviewed release visibility: <public or owner-only>
PASS
```

An evidence-only gate cannot verify that the destination is still current,
that CI inventory is complete, or that the declared budget is authorized.
Read refs and settings immediately before the action; use destination-level
expected-head guards and recheck the base, stop on any change. Post-action
verification binds actual landed evidence, not candidate-only checks. Do not
submit a fabricated receipt to pass. A missing release record is not a pass
with `--release`. `--rerun` is deliberately unsupported in release mode to
avoid executing arbitrary commands from a record; perform appropriate approved
checks independently and record their results.

### Fictional regression scenarios

- Public docs-only candidate: reviewed two-file handoff standard, current base/head and exact composed tree, confirmed read-only CI, bounded cost, no private material. Eligible with the normal review gate.
- Owner-private static editor candidate: reviewed source tree and actual owner-only delivery scope, local-only synthetic media, no provider auto-deploy/inference hooks. Eligible if those assertions are backed by current evidence and post-readback is available.
- A synthetic pagination proof adjusts a package script that triggers production deployment under a configured key: HOLD, even when all offline unit tests pass. An apparent local-only finance reviewer change has unknown CI callback cost: HOLD. A base dependency update requires review of the new composition; a previously green tip is not sufficient.

These examples are fictional workflow patterns, not claims of release readiness
for any particular repository or service.
