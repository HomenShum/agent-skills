# Guardrails and time boxes

## Anti-vision

A goal says where to go. An anti-vision says which end you refuse. It is easier to check, because failure is usually more concrete than success.

Synthetic example:

> It is Friday at 17:00. Seven tasks are open. Three agents have edited the same files. The main project has no working case. Two reports give different numbers, and nobody knows which is current.

Turn each sentence into an early check:

| Failure | Early check | When |
|---|---|---|
| Seven open tasks | At most one hard project and three agent lanes are open | Every morning |
| Agents edit the same files | One writer for each file or branch | Before each launch |
| No working case | One small case works from start to end | By Tuesday |
| Conflicting numbers | One results file, with revision and date | At each update |
| Forgotten decisions | Decision, date, and reason are written down | The same day |

Choose no more than five. A long list of guardrails is its own kind of mess.

## Against slow disorder

Shared work decays without anybody doing anything wrong: branches age, notes repeat each other, and routines outlive their purpose. Give each new thing an end when you create it:

- a branch gets an owner and a date to finish or drop it;
- a routine gets an expiry;
- a document gets one place where the current version lives.

## Gap check before work starts

| Question | If the answer is no |
|---|---|
| Can "done" be tested? | Write the test or the example first |
| Is the input here, and did somebody open it? | Get it before you plan around it |
| Does access work today? | Try one harmless read |
| Is it clear who decides? | Name one person |
| Has somebody already done this? | Search for 10 minutes |
| Do we know what would make us stop? | Write the stop rule |

Ten minutes here is cheaper than a stalled night run.

## Time boxes

Parkinson's Law is an observation about people and offices, not a law of nature. Use it as a planning habit: a smaller box forces the question of what really matters.

```markdown
Owner: | Deliverable (one): | Input:
Start: | End: | Rounds, for an agent loop: at most <n>
Check at the end:
Stop early if:
```

- Set a box from how long similar work took, then make it a little tighter. A box at half the usual time only produces rework.
- Plan in waves: 60 to 90 minutes, a check, then a decision about the next wave.
- An agent does not extend its own box.
- When a box ends without a result, write what you learned. That is the input for the next one.
- If the check itself does not fit into the box, the box is wrong.
