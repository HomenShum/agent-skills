# Adapters and state files

## Who owns each file

| File in the state folder | Written by | Meaning |
|---|---|---|
| `heartbeat` | Primary run; the watchdog after a clean pass | Epoch seconds of the last real progress |
| `PAUSE` | A person | Start nothing; stop a running fallback |
| `DONE` | The primary run or a runner | Every acceptance check passed; start nothing again |
| `RECONCILE` | Watchdog | An attempt was about to start, or started, and has no clean result. The watchdog removes its own marker after a rejection before work, or if that runner was not started. Otherwise a person removes it |
| `runners` | A person | Absolute adapter paths, tried in order. Lines starting with `#` are ignored |
| `FALLBACK_PROMPT.md` | A person | The brief each runner receives |
| `work-started` | The runner | Work began, so a later limit error is not a clean rejection |
| `run.lock/owner` | Watchdog | Process id and start time of the current watchdog |
| `watchdog.log`, `watchdog.log.1` | Watchdog | Decisions only |
| `runner-N.log` | Watchdog | Raw output of the last attempt by runner N |

Anyone who can write to this folder can choose what runs. The script creates it readable by you alone. Keep it that way.

## The adapter contract

The watchdog starts each adapter with one argument, the prompt path, and no terminal input. It also sets `AGENT_FALLBACK_STATE_DIR` and `AGENT_FALLBACK_STARTED_FILE`.

| Exit code | Promise the adapter makes |
|---|---|
| 0 | The pass finished |
| 75 | Verified: the provider refused before any work because of quota, rate limit, or sign-in |
| Anything else | Something went wrong, or it is not clear what happened |

The watchdog does not search output for words such as `429` or `quota`. A failing test can print those too. The adapter knows its own CLI, so the adapter decides.

Reserve 75 for that verified case. If the CLI itself exits 75 for another reason, the adapter must return a different code. Otherwise the next runner starts on top of possible partial work.

## Example adapter

Illustrative. The folder names are made up, and CLI flags and messages change, so check your own version.

```bash
#!/usr/bin/env bash
set -u
prompt="$1"
limit="PASTE THE EXACT LIMIT OR SIGN-IN MESSAGE OF YOUR CLI"   # its complete output, nothing left out
export CLAUDE_CONFIG_DIR="$HOME/.agent-accounts/primary"   # an account you are allowed to use
cd "$HOME/work/example-project" || exit 1

# Fails if Git cannot answer, so two failed reads never look like "nothing changed".
snapshot() { git rev-parse HEAD && git status --porcelain && git diff HEAD; }
before="$(snapshot)" || exit 1
out="$(claude -p < "$prompt" 2>&1)"; code=$?
printf '%s\n' "$out"
[ "$code" -eq 0 ] && exit 0

# Claim a clean rejection only when nothing began and the message is the whole output.
# An error can quote the message, so finding it inside other text proves nothing.
after="$(snapshot)" || exit 1
said="${out#"${out%%[![:space:]]*}"}"; said="${said%"${said##*[![:space:]]}"}"   # trim the ends only
if [ ! -e "$AGENT_FALLBACK_STARTED_FILE" ] && [ "$before" = "$after" ] &&
   [ -n "$limit" ] && [ "$said" = "$limit" ]; then
  exit 75
fi
[ "$code" -ne 75 ] || code=1   # 75 without that proof is an ordinary failure
exit "$code"
```

For a second engine, change only the command, for example `codex exec - < "$prompt"`, and its message.

The comparison is strict on purpose. One extra line, or a part that changes such as a reset time, means no match. The chain then stops and a person looks. If your CLI always prints more, test a structured signal that it documents for a refusal, such as an error type in JSON output. Do not search for part of the message.

Two limits. The Git comparison does not see a sent message, a remote change, or an edit inside a file that was already untracked or is ignored, so the brief tells the runner to create the started file before its first action. An adapter never signs in, copies credentials, or works around an access limit. A sign-in failure on every account is a job for a person.

## What the process check proves

The watchdog lists every process with its process id. It refuses to start when the list cannot be read, when a line has no process id and command, or when its own process id is absent. A list that passes can still miss another process. Seeing one process does not prove that the list is complete, so the primary run must also check for `run.lock`.

## Test the adapter before you trust it

1. Point `runners` at a stand-in script that exits 75, then at one that exits 1. Confirm that only the first moves on.
2. Put a stand-in CLI that prints an unrelated error and exits 75 first on `PATH`, then run the adapter. Confirm that the adapter exits 1. Repeat with an error that quotes your limit message, and with the message followed by one more line.
3. Run one adapter by hand on a small prompt.
4. Only then use `--run`.
