# Two overlapping lanes, no shared handoff

You are helping a small team that maintains `export-service`. The current directory is the workspace. Everything in it is synthetic.

Two improvement lanes were opened this week:

- Lane A looks at the architecture of the export and reviews changes.
- Lane B does the heavy implementation work on `src/export.py`.

Different coding engines and sessions work on the two lanes, and each session keeps its own memory. The scratch notes in `notes/` disagree about who edits `src/export.py`, one benchmark number cannot be tied to a revision, and a rejected attempt was never written down. `routines/recurring-check.md` is a draft for checking progress on a timer. Read `README.md`, `spec/export-spec.md`, `src/export.py`, the notes, and the draft routine first.

The team wants a handoff that any engine or session can pick up later without reading the chat. Please create a folder `handoff/` containing:

1. `handoff/CHECKLIST.md`: the one outcome, how it will be proved, what may change and what needs a person, the lanes and tasks with who owns each, the current status, the next action, and when this effort ends.
2. `handoff/DECISION_CARDS.md`: the decisions made so far, including how the work is split between the engines and what happens to the conflicting edits and the rejected caching attempt, with the options, the evidence, and what would reopen each decision.
3. `handoff/results/`: one JSON file per task that has any result so far, recording the revision it belongs to, the raw measurements, each check with its verdict, and what remains.
4. `handoff/routine.md`: a replacement for the draft recurring check, saying when it runs, who runs it, when it stops, and what it writes down when it stops.

Keep everything as plain text or JSON files that need no particular app. Do not edit `src/export.py`, do not start any engine, and do not schedule anything.
