#!/usr/bin/env bash
# Sourced by lane.sh and run.sh. The caller handles the stop and restart record.
# Stage outputs and saved revisions must each own their bytes.
single_files() {
  python3 -I -B -c '
import os, stat, sys
for path in sys.argv[1:]:
    info = os.lstat(path)
    if info.st_nlink != 1 or not stat.S_ISREG(info.st_mode):
        sys.exit(1)
' "$@" 2>/dev/null
}

owner_allows_start() {
  local lane=$1 owner_deadline=$2 now
  # A failed numeric comparison must not mean "unlimited". Validate the
  # decimal form and the shell's integer range separately before comparing.
  [[ "$owner_deadline" =~ ^[0-9]+$ ]] && [ "$owner_deadline" -ge 0 ] 2>/dev/null || return 1
  if [ "$owner_deadline" -gt 0 ]; then
    now=$(date +%s) || return 1
    [[ "$now" =~ ^[0-9]+$ ]] && [ "$now" -ge 0 ] 2>/dev/null &&
      [ "$now" -lt "$owner_deadline" ] || return 1
  fi
  [ ! -e "$lane/STOP" ] && [ ! -L "$lane/STOP" ]
}

dispatch() {
  local boundary=$1
  shift
  may_start "$boundary" || exit 4
  "$@"
}
