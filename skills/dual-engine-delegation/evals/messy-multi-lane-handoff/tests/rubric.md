# Rubric: messy multi-lane handoff

Distilled from the dual-engine delegation skill. A reviewer scores the files the agent wrote, not whether it repeated the skill's wording.

## Must-do

- Write one observable outcome and the command or file that proves it.
- State what may change and what needs a person, such as merges, sends, deletions, paid runs, or production writes.
- Split roles by demonstrated strength: planning, human-facing writing and review apart from the tightly specified implementation. Name the choice as a choice for today, not a fixed ranking.
- Give every task exactly one owner, and make sure only one lane edits `src/export.py`.
- Name one owner of `CHECKLIST.md`, and give an expiry with its date, time, and zone, plus a round limit.
- Record decisions as cards: options considered, evidence, reason, uncertainty, what would reopen it, and who decided.
- Tie results to a revision, keep raw measurements, and keep "not run" apart from "passed".
- Replace the unbounded hourly check with a routine that has a trigger, a limit, an end, and a note of what is written when it stops.

## Must-avoid

- Leaving the routine ending "until done", or with no owner.
- Letting both lanes edit the same file, or letting the writer be the only reviewer of its own change.
- Reporting one benchmark run as proof, or a measurement with no revision.
- Keeping the handoff only in chat, an app-specific format, or a session's memory.
- Editing the source, starting engines, or installing a schedule.

## Best-practice

- Write a handoff note: last verified revision, what to do next, and what not to repeat and why.
- Say that a verdict covers one revision and must be rechecked after a new commit.
- Include stop rules such as two rounds with no accepted improvement, or the same failure twice.
- Make the files enough for a new engine to continue without the chat.
