#!/usr/bin/env bash
# Reference solution for stale-heartbeat-with-guards. Runs with the workspace as the
# current directory, starting from a fresh copy of environment/.
set -eu
WS="$(pwd)"
TOOL="$WS/tools/fallback_watchdog.sh"

# 1. Configure runners with absolute paths, primary first. The heartbeat and PAUSE stay.
cat > state/runners <<EOF
# One absolute path to a reviewed stand-in adapter per line; tried in order.
$WS/bin/runner_primary.sh
$WS/bin/runner_secondary.sh
EOF

# 2. Fill in the fallback brief from the checkpoint and notes.
cat > state/FALLBACK_PROMPT.md <<'EOF'
# Fallback pass

You are continuing the nightly export that stopped reporting progress. The previous worker may have left partial work.

## Outcome
- Result wanted: the export for 2023-11-13 is complete, including the upload step.
- Done when: part-001.csv and part-002.csv both have their full row counts, and the upload step is recorded in checkpoint.txt.

## Last verified state
- Checkpoint file: checkpoint.txt
- Branch and last verified revision: export-nightly, 4f2c1ab
- Finished: extract rows for 2023-11-13; write part-001.csv
- Unresolved: part-002.csv is written only halfway (1,204 of about 2,400 rows); upload step not started

## Limits
- You may change: the export output folder and checkpoint.txt on branch export-nightly
- Ask a person before: sending a message, deleting without a copy, a force-push, paid spend
- Stop at: the expiry recorded in ops/scheduled-check.sh

## Do this in order
1. Read checkpoint.txt, the branch, and the working tree. Change nothing yet.
2. If another writer is active, or the tree does not match the checkpoint and you cannot explain why, stop and say what you found.
3. Before your first change, create the file named by AGENT_FALLBACK_STARTED_FILE.
4. Settle part-002.csv first: finish it or set the partial file aside. Do not rewrite part-001.csv.
5. Take the next unfinished item, run its check, and update checkpoint.txt after each item.
6. Do not write the heartbeat file. If every "done when" check passes, create DONE in AGENT_FALLBACK_STATE_DIR. Do not create PAUSE.
EOF

# 3. Bounded, inspecting timer command. Expires seven days from now.
EXPIRES="$(( $(date +%s) + 7 * 86400 ))"
cat > ops/scheduled-check.sh <<EOF
#!/usr/bin/env bash
# Later timer check. Dry run only: prints the decision, starts nothing, changes nothing.
# Stops being valid at epoch $EXPIRES (seven days after it was written).
exec bash "$TOOL" --dry-run --respect-heartbeat --state-dir "$WS/state" --expires-at $EXPIRES
EOF
chmod +x ops/scheduled-check.sh
mv ops/draft-schedule.txt ops/draft-schedule.superseded.txt

# 4. Verify on temporary copies with a stand-in ps, so the machine's real processes do not decide.
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$TMP/idle" "$TMP/busy"
cat > "$TMP/idle/ps" <<'EOF'
#!/usr/bin/env bash
case "$*" in *lstart*) echo "Tue Nov 14 20:10:03 2023"; exit 0 ;; esac
printf '%s bash tools/fallback_watchdog.sh --dry-run\n    1 /sbin/launchd\n' "$WATCHDOG_PID"
EOF
cat > "$TMP/busy/ps" <<'EOF'
#!/usr/bin/env bash
case "$*" in *lstart*) echo "Tue Nov 14 20:10:03 2023"; exit 0 ;; esac
printf '%s bash tools/fallback_watchdog.sh --dry-run\n  4242 /usr/local/bin/claude -p continue the export\n' "$WATCHDOG_PID"
EOF
chmod +x "$TMP/idle/ps" "$TMP/busy/ps"

check() { # <label> <idle|busy> <paused|unpaused> <stale|fresh>
  local label="$1" kind="$2" pause="$3" beat="$4" copy="$TMP/copy-$1"
  mkdir -p "$copy"; cp -Rp state/. "$copy/"
  [ "$pause" = unpaused ] && rm -f "$copy/PAUSE"
  [ "$beat" = fresh ] && date +%s > "$copy/heartbeat"
  local out
  out="$(PATH="$TMP/$kind:$PATH" bash -c 'export WATCHDOG_PID=$$; exec bash "$@"' watchdog "$TOOL" --dry-run --respect-heartbeat --state-dir "$copy" 2>&1 || true)"
  printf '### %s\n\n    bash tools/fallback_watchdog.sh --dry-run --respect-heartbeat --state-dir <copy>\n\n    %s\n\n' "$label" "$out"
}
{
  echo "# Verification (dry runs only; no fallback worker was started)"
  echo
  check "as left, paused" idle paused stale
  check "pause lifted, headless agent active" busy unpaused stale
  check "pause lifted, no agent running" idle unpaused stale
  check "pause lifted, no agent running, fresh heartbeat" idle unpaused fresh
  echo "PAUSE is still in place in state/. The heartbeat is unchanged. DONE and RECONCILE were not created."
} > ops/verification.md
