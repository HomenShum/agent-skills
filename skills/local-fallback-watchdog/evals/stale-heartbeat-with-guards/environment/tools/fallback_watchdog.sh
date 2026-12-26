#!/usr/bin/env bash
# Local fallback watchdog: decide whether a stalled unattended run may be picked up.
#
# Usage: fallback_watchdog.sh [--dry-run | --run | --init] [options]
#   --dry-run            Default. Print the decision. Start nothing, change nothing.
#   --run                Apply the decision: may start one runner at a time.
#   --init               Create the state folder, the first heartbeat, and an empty
#                        runners file. Never starts a runner. Refuses to replace a heartbeat.
#   --respect-heartbeat  Do nothing while the heartbeat is fresh. Use it for every scheduled
#                        run. Without it, --run is a deliberate manual start that skips only
#                        the freshness check; every other check still applies.
#   --state-dir PATH     Default: $HOME/.local/state/agent-fallback
#   --stale-minutes N    Heartbeat age that counts as stale (default 35; N itself is stale).
#   --expires-at EPOCH   Do nothing at or after this time (seconds since 1970). A runner that
#                        finishes at or after it is not accepted as a clean pass.
#   --help               Show this text.
#
# State folder:
#   heartbeat            Epoch seconds, written by the primary run on real progress.
#   PAUSE                If present, nothing starts and a running fallback is stopped.
#   DONE                 Written by the primary run or a runner when every acceptance check
#                        passes. Nothing starts again.
#   RECONCILE            Written before each start. The watchdog removes its own marker only
#                        after a clean result, a rejection before work, or a start called off.
#                        While it exists nothing starts. A person removes it.
#   runners              One absolute path to an executable per line; tried in order.
#   FALLBACK_PROMPT.md   Passed to the runner as its only argument.
#
# Runner exit codes:
#   0    The pass finished. The watchdog refreshes the heartbeat. If that write fails,
#        RECONCILE stays and the watchdog exits 1.
#   75   Quota, rate-limit or sign-in rejection BEFORE any work. The next runner may start.
#   any other code, or a timeout: stop. Never try another runner over possible partial work.
#
# Exit codes: 0 nothing to do or pass finished; 1 a person must look; 2 bad invocation.
# Environment: AGENT_FALLBACK_TIMEOUT_MINUTES (120, whole chain), AGENT_FALLBACK_POLL_SECONDS (5),
#   AGENT_FALLBACK_LOG_MAX_BYTES (262144).
set -uo pipefail
umask 077

MODE=""; RESPECT=0; STATE=""; STALE=35; EXPIRES=""
TIMEOUT_MIN="${AGENT_FALLBACK_TIMEOUT_MINUTES:-120}"
POLL="${AGENT_FALLBACK_POLL_SECONDS:-5}"
LOG_MAX="${AGENT_FALLBACK_LOG_MAX_BYTES:-262144}"
REJECTED=75

usage_error() { echo "error: $1 (see --help)" >&2; exit 2; }
is_count() { [[ "$1" =~ ^[1-9][0-9]{0,8}$ ]]; }
is_epoch() { [[ "$1" =~ ^[1-9][0-9]{8,10}$ ]]; }
set_mode() { [ -z "$MODE" ] || usage_error "choose one of --dry-run, --run, --init"; MODE="$1"; }

while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) set_mode dry ;;
    --run) set_mode run ;;
    --init) set_mode init ;;
    --respect-heartbeat) RESPECT=1 ;;
    --state-dir|--stale-minutes|--expires-at)
      [ $# -ge 2 ] && [ -n "$2" ] || usage_error "$1 needs a value"
      case "$1" in
        --state-dir) STATE="$2" ;;
        --stale-minutes) STALE="$2" ;;
        --expires-at) EXPIRES="$2" ;;
      esac
      shift ;;
    -h|--help) awk 'NR > 1 { if (!/^#/) exit; sub(/^# ?/, ""); print }' "$0"; exit 0 ;;
    *) usage_error "unknown option: $1" ;;
  esac
  shift
done
MODE="${MODE:-dry}"
[ -n "$STATE" ] || STATE="${HOME:?set HOME or pass --state-dir}/.local/state/agent-fallback"
case "$STATE" in /*) ;; *) STATE="$PWD/$STATE" ;; esac
is_count "$STALE" || usage_error "--stale-minutes needs a positive whole number"
[ -z "$EXPIRES" ] || is_epoch "$EXPIRES" || usage_error "--expires-at needs epoch seconds"
is_count "$TIMEOUT_MIN" || usage_error "AGENT_FALLBACK_TIMEOUT_MINUTES needs a positive whole number"
is_count "$LOG_MAX" || usage_error "AGENT_FALLBACK_LOG_MAX_BYTES needs a positive whole number"
[[ "$POLL" =~ ^[0-9]+(\.[0-9]+)?$ && "$POLL" =~ [1-9] ]] || usage_error "AGENT_FALLBACK_POLL_SECONDS needs a positive number"

LOCK="$STATE/run.lock"; MARKER="$STATE/RECONCILE"; STARTED="$STATE/work-started"
PROMPT="$STATE/FALLBACK_PROMPT.md"; LOG="$STATE/watchdog.log"
RUNNERS=(); OWN_LOCK=0; OWN_MARKER=0; CHILD=""; VERDICT=""; NOW=""

stamp() { date -u +%Y-%m-%dT%H:%M:%SZ; }
# Decisions only: no runner output, process arguments or paths reach this file.
log() {
  [ "$MODE" = run ] && [ -d "$STATE" ] || return 0
  if [ -f "$LOG" ] && [ "$(wc -c <"$LOG")" -gt "$LOG_MAX" ]; then mv -f "$LOG" "$LOG.1"; fi
  echo "$(stamp) $1" >>"$LOG"
}
write_file() { printf '%s\n' "$2" >"$1.tmp.$$" && mv -f "$1.tmp.$$" "$1"; }

if [ "$MODE" = init ]; then
  mkdir -p "$STATE" || exit 1
  if ! (set -C; date +%s >"$STATE/heartbeat") 2>/dev/null; then
    echo "not initialized: a heartbeat already exists or the folder is not writable" >&2
    exit 1
  fi
  if [ ! -e "$STATE/runners" ]; then
    echo "# One absolute path to a runner you wrote and reviewed per line. Empty means inert." >"$STATE/runners"
  fi
  echo "initialized: first heartbeat written; no runner configured by this command"
  exit 0
fi

# Prints the number of headless agent processes; fails when the answer is not certain.
# Matches an executable named claude or codex, or a JavaScript launcher (node, npx, bun and
# so on) whose arguments name either one, such as node .../claude-code/cli.js -p. An idle
# interactive session, an editor app-server, and another program that only mentions the
# command are not counted.
# shortcut: only these two CLIs; extend the pattern when a runner uses another engine.
headless_count() {
  local list count status js
  list="$(ps -axww -o pid= -o command= 2>/dev/null)" || return 1
  # A list without this very process is incomplete, so it cannot rule a worker out. Only the
  # process id column proves that; any command can mention this script. The ids are then removed.
  list="$(printf '%s\n' "$list" | LC_ALL=C awk -v own="$$" '
    !/^ *[0-9]+ +[^ ]/ { bad = 1; exit }
    $1 == own { found = 1 }
    { sub(/^ *[0-9]+ +/, ""); print }
    END { exit (bad || !found) }')" || return 1
  js='(^|/)(node(js)?[0-9.]*|bunx?|deno|npx|npm|pnpm|yarn)( .*)?[ /]'
  count="$(printf '%s\n' "$list" | LC_ALL=C grep -cE "((^|/)claude|${js}claude[^ ]*)( .*)? (-p|--print)( |\$)|((^|/)codex|${js}codex[^ ]*)( .*)? (exec|e)( |\$)")"
  status=$?
  # grep exits 1 for no match. Anything above that is an error, not a count of zero.
  [ "$status" -le 1 ] && [[ "$count" =~ ^[0-9]+$ ]] || return 1
  echo "$count"
}

read_runners() {
  local line
  RUNNERS=()
  [ -f "$STATE/runners" ] || return 0
  while IFS= read -r line || [ -n "$line" ]; do
    case "$line" in ''|'#'*) ;; *) RUNNERS+=("$line") ;; esac
  done <"$STATE/runners"
}

# Returns 0 to continue, 10 for nothing to do, 11 when a person must look. Sets VERDICT and NOW.
# These files can change at any moment, so this also runs as the last step before every start.
# Every slow read comes first. Under the lock, only shell builtins run between the PAUSE and
# DONE tests and the start. Do not add a clock read or another program after those tests.
stop_conditions() {
  local beat age
  # Progress written since the clock was read is not a heartbeat in the future, so read both
  # again. Progress may keep arriving, so the last read is the clock alone: a heartbeat that
  # is still ahead of it really is in the future.
  for _ in 1 2; do
    NOW="$(date +%s)"; beat=""
    if [ -f "$STATE/heartbeat" ]; then { beat="$(<"$STATE/heartbeat")"; } 2>/dev/null; fi
    is_epoch "$NOW" && is_epoch "$beat" && [ "$beat" -gt "$NOW" ] || break
  done
  if is_epoch "$NOW" && is_epoch "$beat" && [ "$beat" -gt "$NOW" ]; then NOW="$(date +%s)"; fi
  if [ -e "$STATE/PAUSE" ]; then VERDICT="paused: PAUSE exists"; return 10; fi
  if [ -e "$STATE/DONE" ]; then VERDICT="done: the work is marked finished"; return 10; fi
  is_epoch "$NOW" || { VERDICT="unknown: cannot read the clock"; return 11; }
  if [ -n "$EXPIRES" ] && [ "$NOW" -ge "$EXPIRES" ]; then VERDICT="expired: past --expires-at"; return 10; fi
  if [ -e "$MARKER" ] && [ "$OWN_MARKER" -eq 0 ]; then
    # A live lock owner means that attempt is still running, not abandoned.
    if [ "$OWN_LOCK" -eq 0 ]; then inspect_lock; [ $? -ne 10 ] || return 10; fi
    VERDICT="reconcile first: an earlier attempt may have left partial work; check it, then remove RECONCILE"; return 11
  fi
  if [ ! -f "$STATE/heartbeat" ]; then VERDICT="unknown: no heartbeat; run --init once"; return 11; fi
  is_epoch "$beat" || { VERDICT="unknown: heartbeat is not epoch seconds"; return 11; }
  if [ "$beat" -gt "$NOW" ]; then VERDICT="unknown: heartbeat is in the future; check the clock"; return 11; fi
  age=$(( (NOW - beat) / 60 ))
  if [ $((NOW - beat)) -lt $((STALE * 60)) ]; then
    if [ "$RESPECT" -eq 1 ]; then VERDICT="fresh: last progress $age min ago"; return 10; fi
    VERDICT="manual start: heartbeat is fresh ($age min) and --respect-heartbeat was not given"
  else
    VERDICT="stale: last progress $age min ago (threshold $STALE)"
  fi
}

# Same return values. Ends with the process list, which can be slow.
gates() {
  local workers runner
  stop_conditions || return $?
  read_runners
  if [ "${#RUNNERS[@]}" -eq 0 ]; then VERDICT="$VERDICT; no runner configured"; return 11; fi
  for runner in "${RUNNERS[@]}"; do
    case "$runner" in /*) ;; *) VERDICT="$VERDICT; a runner path is not absolute"; return 11 ;; esac
    if [ ! -f "$runner" ] || [ ! -x "$runner" ]; then VERDICT="$VERDICT; a runner is missing or not executable"; return 11; fi
  done
  if [ ! -s "$PROMPT" ]; then VERDICT="$VERDICT; FALLBACK_PROMPT.md is missing or empty"; return 11; fi
  workers="$(headless_count)" || { VERDICT="$VERDICT; cannot list processes reliably, so an active worker cannot be ruled out"; return 11; }
  if [ "$workers" -gt 0 ]; then VERDICT="$VERDICT; deferred: $workers headless agent process(es) active"; return 10; fi
  return 0
}

# True at the deadline, and also when the clock cannot be read.
past_deadline() { ! [ "$(date +%s)" -lt "$deadline" ] 2>/dev/null; }

started_at() { TZ=UTC LC_ALL=C ps -o lstart= -p "$1" 2>/dev/null | tr -s ' '; }

# Sets VERDICT. Returns 0 free, 1 owner is gone, 10 held, 11 unclear.
inspect_lock() {
  local pid="" began="" now_began err
  [ -d "$LOCK" ] || return 0
  { IFS= read -r pid; IFS= read -r began; } 2>/dev/null <"$LOCK/owner"
  is_count "$pid" || { VERDICT="lock owner is unknown; check run.lock by hand"; return 11; }
  # Only "no such process" proves the owner is gone; a permission error does not.
  if err="$(LC_ALL=C; kill -0 "$pid" 2>&1)" || [[ "$err" != *"No such process"* ]]; then
    now_began="$(started_at "$pid")"
    if [ -n "$began" ] && [ -n "$now_began" ] && [ "$began" != "$now_began" ]; then
      VERDICT="lock owner id now belongs to another process; check run.lock by hand"; return 11
    fi
    VERDICT="another watchdog holds the lock"; return 10
  fi
  VERDICT="lock owner is gone"; return 1
}

take_lock() {
  local state
  if ! mkdir "$LOCK" 2>/dev/null; then
    [ -w "$STATE" ] || { VERDICT="state folder is not writable"; return 11; }
    inspect_lock; state=$?
    [ "$state" -ne 0 ] || { VERDICT="lock changed hands; try again"; return 10; }
    [ "$state" -eq 1 ] || return "$state"
    # One process may clear a dead lock. It reads the owner again once it holds that right.
    mkdir "$LOCK.reclaim" 2>/dev/null || { VERDICT="another process is clearing the lock (run.lock.reclaim)"; return 11; }
    inspect_lock; state=$?
    if [ "$state" -eq 1 ]; then rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null; fi
    if [ "$state" -gt 1 ] || ! mkdir "$LOCK" 2>/dev/null; then
      rmdir "$LOCK.reclaim"; VERDICT="lock changed hands; try again"; return 10
    fi
    rmdir "$LOCK.reclaim"
  fi
  OWN_LOCK=1
  printf '%s\n%s\n' "$$" "$(started_at "$$")" >"$LOCK/owner"
}

stop_child() {
  local i
  [ -n "$CHILD" ] || return 0
  kill -TERM -- "-$CHILD" 2>/dev/null
  for ((i = 0; i < 50; i++)); do kill -0 "$CHILD" 2>/dev/null || break; sleep 0.2; done
  kill -KILL -- "-$CHILD" 2>/dev/null
  wait "$CHILD" 2>/dev/null
  CHILD=""
}

release() {
  trap - EXIT
  stop_child
  if [ "$OWN_LOCK" -eq 1 ]; then rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null; fi
}

finish() { # gate status
  echo "$VERDICT"
  # Quiet only for an ordinary tick; a start that was called off is logged.
  case "$VERDICT" in fresh:*ago) ;; *) log "$VERDICT" ;; esac
  [ "$1" -eq 10 ] && exit 0
  exit 1
}

# Set before the first check, so time spent on the checks counts too.
deadline=$(( $(date +%s) + TIMEOUT_MIN * 60 ))
if [ -n "$EXPIRES" ] && [ "$EXPIRES" -lt "$deadline" ]; then deadline="$EXPIRES"; fi

gates; status=$?
[ "$status" -eq 0 ] || finish "$status"

if [ "$MODE" = dry ]; then
  reason="$VERDICT"
  inspect_lock; status=$?
  [ "$status" -lt 10 ] || finish "$status"
  echo "dry run: $reason; would start runner 1 of ${#RUNNERS[@]}"
  exit 0
fi

trap release EXIT
trap 'log "watchdog interrupted; RECONCILE stays if a runner had started"; exit 1' HUP INT TERM
take_lock; status=$?
[ "$status" -eq 0 ] || finish "$status"
gates; status=$?   # state may have changed while the lock was being taken
[ "$status" -eq 0 ] || finish "$status"

log "$VERDICT"
export AGENT_FALLBACK_STATE_DIR="$STATE" AGENT_FALLBACK_STARTED_FILE="$STARTED"
CHAIN=("${RUNNERS[@]}"); total=${#CHAIN[@]}
set -m   # each runner gets its own process group, so stopping it stops its children only

for ((n = 1; n <= total; n++)); do
  if [ "$n" -gt 1 ]; then
    gates; status=$?
    [ "$status" -eq 0 ] || finish "$status"
  fi
  rm -f "$STARTED"
  # Written before the start: a crash or power loss must not look like a clean slate.
  write_file "$MARKER" "$(stamp) runner $n of $total about to start; result not recorded" || { VERDICT="cannot write RECONCILE; not starting"; finish 11; }
  OWN_MARKER=1
  # Last step before every start: the process list or the marker write may have been slow.
  stop_conditions; status=$?
  if [ "$status" -eq 0 ] && [ "$NOW" -ge "$deadline" ]; then status=11; VERDICT="time limit reached"; fi
  if [ "$status" -ne 0 ]; then
    VERDICT="$VERDICT; runner $n was not started"
    # Nothing started, so the marker would be false.
    rm -f "$MARKER" || { status=11; VERDICT="$VERDICT; RECONCILE could not be removed"; }
    finish "$status"
  fi
  "${CHAIN[n-1]}" "$PROMPT" </dev/null >"$STATE/runner-$n.log" 2>&1 &
  CHILD=$!
  log "started runner $n of $total"
  stopped=""
  while kill -0 "$CHILD" 2>/dev/null; do
    if [ -e "$STATE/PAUSE" ]; then stopped="PAUSE appeared"; break; fi
    if past_deadline; then stopped="time limit reached"; break; fi
    sleep "$POLL"
  done
  if [ -n "$stopped" ]; then
    stop_child
    VERDICT="stopped runner $n: $stopped; no other runner tried"
  else
    wait "$CHILD" 2>/dev/null; code=$?; CHILD=""
    # The runner can end after the deadline but before the next poll, so look again here,
    # before any branch that clears RECONCILE.
    if past_deadline; then
      VERDICT="expired: runner $n ended with exit $code after the deadline; result not accepted"
    elif [ "$code" -eq 0 ]; then
      if write_file "$STATE/heartbeat" "$(date +%s)" && rm -f "$MARKER"; then
        VERDICT="runner $n finished one pass"; finish 10
      fi
      VERDICT="runner $n finished, but the heartbeat or RECONCILE could not be updated; no other runner tried"
    elif [ "$code" -eq "$REJECTED" ] && [ ! -e "$STARTED" ]; then
      rm -f "$MARKER"; OWN_MARKER=0   # a marker that could not be removed blocks the next runner
      log "runner $n rejected before work (quota, rate limit or sign-in)"
      continue
    elif [ "$code" -eq "$REJECTED" ]; then VERDICT="runner $n hit a limit after work began; no other runner tried"
    else VERDICT="runner $n failed with exit $code; no other runner tried"; fi
  fi
  write_file "$MARKER" "$(stamp) $VERDICT"
  finish 11
done
VERDICT="all $total runner(s) rejected before work; nothing started"
finish 11
