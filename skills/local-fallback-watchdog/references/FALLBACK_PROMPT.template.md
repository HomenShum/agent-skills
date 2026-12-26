# Fallback pass

You are continuing a run that stopped reporting progress. The previous worker may have left partial work. Replace every `<...>` before use.

## Outcome

- Result wanted: <one observable outcome>
- Done when: <commands or files that prove it>

## Last verified state

- Checkpoint file: <path>
- Branch and last verified revision: <branch, revision>
- Finished: <items>
- Unresolved: <failures and open questions>

## Limits

- You may change: <folders, branch pattern>
- Ask a person before: sending a message, merging, deleting without a copy, a force-push, paid spend, a production write
- Stop at: <time with zone, or budget>

## Do this in order

1. Read the checkpoint, the branch, and the working tree. Change nothing yet.
2. If another writer is active, or the tree does not match the checkpoint and you cannot explain why, stop. Exit with a failure and say what you found.
3. Before your first change or outside action, create the file named by `AGENT_FALLBACK_STARTED_FILE`.
4. Settle partial work first: finish it or undo your own scratch changes. Do not repeat a step the checkpoint marks as done.
5. Take the next unfinished item. Run its check. Update the checkpoint after each item.
6. Do not write the heartbeat file. The watchdog does that after a clean pass.
7. If every "done when" check passes, create a `DONE` file in the folder named by `AGENT_FALLBACK_STATE_DIR`, so no further pass starts. Do not create `PAUSE`: it stops you mid-step.

## Report

State what changed, the check output, what failed, what you did not do, and the next action.
