# Benefits-first stories

Use this shape for an update, a pull-request summary, or a short report. The reader is somebody who was not there.

## Four sentences

1. **Benefit:** what is better now, and for whom?
2. **Proof:** what did you check, out of how many?
3. **Open:** what is not done, not tested, or got worse?
4. **Next:** who needs to do what?

## Before and after

> **Before:** "Refactored the export module to use a shared formatter instance and added parity harness coverage. CI is green."

> **After:** "Large exports now finish in 105 seconds instead of 120. The files are identical in all 12 test cases. Exports above one million rows are not tested yet. Next: a maintainer reviews the draft."

Both are synthetic. The second needs no background, and it is easier to challenge.

## Make it simple without making it false

- Name the person who benefits before the component that changed.
- Use one number with its unit and its comparison. "12.5% faster" needs "on what?"
- Replace a project word with what it does. If you must keep it, explain it once.
- Tell it in order: what was wrong, what changed, what happened.
- Say "we do not know yet" where that is true. It makes the rest believable.
- Do not promise a benefit that nobody measured. "Should be faster" is a plan.

## Check before sending

1. Could a new colleague repeat the point after one reading?
2. Is the bad news in the first four sentences?
3. Can every number be traced to a source?
4. Does the reader know whether they must act?

An agent drafts. A person sends.
