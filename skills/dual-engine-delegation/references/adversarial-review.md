# Adversarial review before a push

This is a recommended quality practice before a push to a pull-request branch. The destination project's declared review gates decide what is required: follow them, and do not present this review as an extra rule of that project. A rejected lane that is saved to a `record/*` branch does not need it, because nobody will merge that branch.

The reviewer's job is to find the reason this should not be pushed. An agreeable review adds cost and no information.

## What the reviewer gets

1. The original goal and the acceptance checks.
2. The base and the exact candidate revision.
3. The diff, the raw results, and the commands.

Leave out the writer's conclusion. Ask for it only after the first findings are written.

## What to look for

| Trap | Question | Small example |
|---|---|---|
| Unverified assumption | Which sentence would sink this if it were false? Who checked it? | "The API returns sorted rows", from memory |
| Check, then act | Can the state change between the check and the action? | Test that a file is absent, then write it. Two workers both pass the test |
| Shallow freeze or copy | Is nested data still shared and mutable? | A frozen settings object whose inner list is edited by a caller |
| Unequal comparison | Did cache, order, load, or input favor one side? | The candidate always ran second, on a warm cache |
| Partial parity | Were errors and side effects compared, or only the happy output? | Same rows, but a failed row is now dropped in silence |
| Edge input | Empty, one, very large, duplicate, non-English text, wrong type? | An average of zero items |
| Interrupted run | What is left after a stop halfway? Is a retry safe? | Half the files moved, and the retry fails on the first |
| Unbounded loop | What stops it if the condition is never met? | Retry until green, with no limit |
| Weak test | Would the test fail without the fix? | An assertion that is always true |

## Verdict

```markdown
Revision: <exact revision>
Verdict: accept | revise | cannot judge
Findings:
1. <file and line>: <input or state> leads to <wrong result>. Severity: <blocks | should fix | note>
Not checked: <list>
```

- A finding needs a concrete failing case. "This feels risky" is a question, not a finding.
- "Accept" with an empty "Not checked" list is rarely true.
- The writer fixes or answers each finding. The reviewer confirms on the new revision.
- If both repeat the same positions for a second round, a person decides.

Review is not a replacement for tests, and an accepted review is not approval to merge.
