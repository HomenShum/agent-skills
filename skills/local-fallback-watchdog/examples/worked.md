# Worked example (synthetic): a stalled overnight docs migration

All names, times and output here are invented. The decision lines use the script's own wording.

A maintainer leaves an agent converting 60 help pages. The run writes a heartbeat after each page. Two adapters are configured: `primary` and `secondary`.

## Before leaving

```text
$ bash scripts/fallback_watchdog.sh --init
initialized: first heartbeat written; no runner configured by this command

$ bash scripts/fallback_watchdog.sh --dry-run --respect-heartbeat
fresh: last progress 3 min ago
```

The maintainer also sets `--expires-at` to 07:00 and loads the schedule by hand.

## 01:42, the heartbeat is 42 minutes old

1. The watchdog finds no `PAUSE`, no `RECONCILE`, no live lock, and no headless worker.
2. It starts `primary`. The account is at its limit and the CLI refuses at once. Nothing changed in the tree, so the adapter exits 75.
3. It starts `secondary`. This one converts four pages, then hangs until the time limit.
4. The watchdog stops it and tries nothing else.

```text
stale: last progress 42 min ago (threshold 35)
started runner 1 of 2
runner 1 rejected before work (quota, rate limit or sign-in)
started runner 2 of 2
stopped runner 2: time limit reached; no other runner tried
```

## 03:47, the next tick

```text
reconcile first: an earlier attempt may have left partial work; check it, then remove RECONCILE
```

Without that marker, this tick would start `primary` again on top of four half-reviewed pages.

## Morning

The maintainer opens the checkpoint, sees 41 of 60 pages recorded and four more in the tree, runs the link check on those four, commits them, and removes `RECONCILE`.

**What this shows:** a rejected start is safe to pass on. A timeout is not, because work may have begun.

**What it does not show:** that any real CLI, account, or scheduler behaves this way.
