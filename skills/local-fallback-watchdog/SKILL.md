---
name: local-fallback-watchdog
description: "Use when an unattended local agent run needs a heartbeat-based fallback with pause controls, duplicate-run prevention, bounded account or engine failover, dry-run inspection, and explicit stop conditions for uncertain or partially completed work."
---
# Local fallback watchdog

An overnight run hits its account limit at 1 a.m. Nothing notices until morning. A dead-man's switch solves this: the run writes a heartbeat while it makes progress, and a small local script acts only when the heartbeat goes stale.

Starting a second agent is easy. The script exists to refuse when the first may still be working or may have left half a change behind.

## When to use it

- Use it for a long local run with a written outcome, a checkpoint file, and one owner.
- Skip it when a person is watching, or when the host already restarts the run safely.
- It does not set up the original run, choose a model, or grant permission to use an account.

## 1. Define the heartbeat and recovery scope

- The primary run writes epoch seconds to `heartbeat` after real progress: `date +%s > heartbeat.tmp && mv heartbeat.tmp heartbeat`. A loop that writes on a timer proves only that the timer works.
- Pick a stale threshold longer than the longest honest gap between two progress points. 35 minutes is only an example.
- Tell the primary run to check for `run.lock` before it resumes, so it does not write beside a fallback.
- Tell it to create `DONE` when every acceptance check passes. Otherwise a finished run looks like a stalled one.
- Set an expiry. A watchdog with no end date becomes a hidden service.

## 2. Configure local paths and permitted runners

```sh
bash scripts/fallback_watchdog.sh --init
```

`--init` creates the state folder, the first heartbeat, and an empty `runners` file. It never starts anything and never replaces a heartbeat. A missing heartbeat is an unknown state, so the script refuses to start until you run it once.

Then add two things by hand:

1. `FALLBACK_PROMPT.md`, from [the prompt template](references/FALLBACK_PROMPT.template.md).
2. One absolute path per line in `runners`. Each is a small adapter that you wrote and reviewed, for example primary account, then secondary account, then a second engine. Use only accounts you are allowed to use. See [adapters and state files](references/configuration.md).

## 3. Inspect the dry run

```sh
bash scripts/fallback_watchdog.sh --dry-run --respect-heartbeat --stale-minutes 35
```

Dry run is the default. It prints the decision, starts nothing, and changes no file. Read it once while the heartbeat is fresh and once after it is stale.

## 4. Apply the recovery decision

`--run` applies the same decision. Add `--respect-heartbeat` to every scheduled run. Without it, `--run` is a deliberate manual start: it skips the freshness check only.

| Condition | What happens |
|---|---|
| `PAUSE` or `DONE` exists, or past `--expires-at` | Nothing starts |
| Heartbeat fresh, with `--respect-heartbeat` | Nothing starts, quietly |
| Heartbeat missing, invalid, or in the future | Stops; a person looks |
| `RECONCILE` exists | Stops; a person checks the partial work first |
| Live lock, or a headless `claude -p` or `codex exec` is active | Defers |
| Process list unreadable or incomplete | Stops; a person looks |
| Runner exits 0 in time | Heartbeat refreshed; the pass is done |
| Runner ends after the deadline, or the heartbeat write fails | Stops; `RECONCILE` stays |
| Runner exits 75: limit or sign-in rejection before any work | Next runner may start |
| Timeout, any other exit code, or a limit after work began | Stops; no other runner |

Why a timeout never moves on: the runner may have changed files. A second engine would then duplicate or overwrite that work.

`RECONCILE` is written before each start and removed only when partial work is ruled out. A crash or power loss therefore blocks the next tick instead of looking like a clean slate.

## 5. Pause, expire and inspect the log

- `touch PAUSE` in the state folder stops new starts. It also stops a running fallback at its next check.
- `watchdog.log` holds decisions only and rotates by size. `runner-N.log` holds raw runner output and can contain private text. Keep both out of a repository.
- To clear `RECONCILE`: read the checkpoint and the working tree, settle what is half done, then delete the file.
- [The launchd template](references/com.example.agent-fallback-watchdog.plist.template) is optional and starts in dry-run mode. Nothing here installs it. Render its placeholders, including the expiry, read it, and load it yourself only if you want a schedule.

## Failure modes and limits

- The lock is local to one machine and one state folder. It does not stop a cloud agent or another laptop.
- Active work is recognized only for the two named commands, run directly or through a launcher such as `node`. Extend the pattern before you add another engine.
- Interactive sessions are ignored by design. Pause the watchdog while you work by hand in the same tree.
- The exit-75 rule is only as honest as your adapter.
- If the script cannot prove a lock owner is gone, it stops.
- The tests use stand-in runners. No real account, provider, or scheduler was exercised.

Related, by name only: `unattended-run-setup`, `host-loop-guards`, `dual-engine-delegation`.

## Worked example

See the [synthetic worked example](examples/worked.md).
