"""Exercises the fallback watchdog with stand-in runners and a stand-in `ps`.

Proves: which conditions start a runner, which stop the chain, and what is left
behind. Does not prove: behavior of a real agent CLI, account, or scheduler.
"""
import os
from pathlib import Path
import plistlib
import re
import shutil
import signal
import subprocess
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/local-fallback-watchdog"
SCRIPT = SKILL / "scripts/fallback_watchdog.sh"

# A complete list always shows the watchdog itself. The stand-in `ps` puts its process id at @SELF@.
OWN = "@SELF@ bash /opt/skill/scripts/fallback_watchdog.sh --run\n"
OTHERS = """    1 /sbin/launchd
  101 /usr/local/bin/claude
  102 /opt/tools/codex app-server
  103 /opt/tools/codex
  104 python3 notes.py claude -p
  105 vim codex exec.md
  106 node /opt/lib/node_modules/@anthropic-ai/claude-code/cli.js
  107 node /opt/lib/node_modules/@openai/codex/bin/codex.js app-server
  108 node server.js -p 3000
"""
IDLE = OWN + OTHERS


class Watchdog(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="watch dog "))  # the space is deliberate
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.state = self.tmp / "state dir"
        self.calls = self.tmp / "calls"
        self.processes = self.tmp / "processes"
        self.processes.write_text(IDLE)
        stub = self.tmp / "bin"
        stub.mkdir()
        self.executable(stub / "ps", 'case "$*" in *lstart*) echo "Thu Jan 15 09:00:00 2026" ;; *) [ -s "$FAKE_PS" ] && sed "s/@SELF@/$WATCHDOG_PID/" "$FAKE_PS"; eval "${FAKE_PS_THEN:-}"; exit "${FAKE_PS_EXIT:-0}" ;; esac')
        self.env = dict(os.environ, PATH=f"{stub}:{os.environ['PATH']}", HOME=str(self.tmp / "home"),
                        FAKE_PS=str(self.processes), CALLS=str(self.calls), AGENT_FALLBACK_POLL_SECONDS="0.1")

    def executable(self, path, body):
        path.write_text(f"#!/bin/bash\n{body}\n")
        path.chmod(0o755)
        return path

    def cmd(self, *args):
        # exec keeps the process id, so the stand-in `ps` can show the real one.
        return ["bash", "-c", 'export WATCHDOG_PID=$$; exec bash "$@"', "_", str(SCRIPT), "--state-dir", str(self.state), *args]

    def run_script(self, *args, **env):
        return subprocess.run(self.cmd(*args), env=dict(self.env, **env), capture_output=True, text=True, timeout=30)

    def ready(self, *bodies, age_minutes=42):
        """A configured state folder: one runner per body, heartbeat age_minutes old."""
        self.state.mkdir()
        self.beat(age_minutes)
        (self.state / "FALLBACK_PROMPT.md").write_text("Synthetic prompt.\n")
        paths = [self.executable(self.tmp / f"runner {n}", f'echo {n} >> "$CALLS"\n{body}') for n, body in enumerate(bodies, 1)]
        (self.state / "runners").write_text("# synthetic\n" + "".join(f"{p}\n" for p in paths))

    def beat(self, age_minutes):
        (self.state / "heartbeat").write_text(f"{int(time.time() - age_minutes * 60)}\n")

    def started(self):
        return self.calls.read_text().split() if self.calls.exists() else []

    def assert_result(self, done, code, text, started=()):
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        self.assertIn(text, done.stdout + done.stderr)
        self.assertEqual(self.started(), list(started))

    def snapshot(self):
        return {str(p.relative_to(self.state)): p.read_bytes() if p.is_file() else None for p in self.state.rglob("*")}

    # Command line and first use

    def test_help_and_bad_invocation(self):
        done = self.run_script("--help")
        self.assertEqual(done.returncode, 0)
        for flag in ("--init", "--dry-run", "--run", "--respect-heartbeat", "--state-dir", "--stale-minutes", "--expires-at"):
            self.assertIn(flag, done.stdout)
        self.assertNotIn("set -uo", done.stdout)
        for args in (["--bogus"], ["--stale-minutes", "0"], ["--stale-minutes", "x"], ["--stale-minutes"], ["--dry-run", "--run"], ["--expires-at", "soon"]):
            self.assertEqual(self.run_script(*args).returncode, 2, args)
        self.assertFalse(self.state.exists())

    def test_init_is_inert_and_never_overwrites(self):
        self.assert_result(self.run_script("--init"), 0, "initialized")
        before = self.snapshot()
        self.assertLessEqual(abs(int(before["heartbeat"]) - time.time()), 5)
        self.assert_result(self.run_script("--init"), 1, "already exists")
        self.assertEqual(self.snapshot(), before)
        self.assert_result(self.run_script("--run"), 1, "no runner configured")

    def test_missing_invalid_or_future_heartbeat_never_starts(self):
        self.assert_result(self.run_script("--run"), 1, "run --init once")
        self.assertFalse(self.state.exists())
        self.ready("exit 0")
        for text, expected in (("soon\n", "not epoch"), ("", "not epoch"), (f"{int(time.time()) + 900}\n", "in the future")):
            (self.state / "heartbeat").write_text(text)
            for args in (["--run"], ["--run", "--respect-heartbeat"], ["--dry-run"]):
                self.assert_result(self.run_script(*args), 1, expected)

    def test_dry_run_is_the_default_and_changes_nothing(self):
        self.ready("exit 0")
        before = self.snapshot()
        for args in ([], ["--dry-run"], ["--dry-run", "--respect-heartbeat"]):
            self.assert_result(self.run_script(*args), 0, "would start runner 1 of 1")
        self.assertEqual(self.snapshot(), before)

    # Reasons not to start

    def test_fresh_heartbeat_is_respected_only_when_asked(self):
        self.ready("exit 0", age_minutes=10)
        self.assert_result(self.run_script("--run", "--respect-heartbeat"), 0, "fresh")
        self.assertFalse((self.state / "watchdog.log").exists())
        self.assert_result(self.run_script("--run"), 0, "finished one pass", ["1"])

    def test_exact_threshold_counts_as_stale(self):
        self.ready("exit 0", age_minutes=35)
        self.assert_result(self.run_script("--respect-heartbeat"), 0, "stale")
        self.beat(34)
        self.assert_result(self.run_script("--respect-heartbeat"), 0, "fresh")

    def test_pause_expiry_and_active_worker_defer(self):
        self.ready("exit 0")
        self.assert_result(self.run_script("--run", "--expires-at", str(int(time.time()) - 1)), 0, "expired")
        for line in ("/usr/local/bin/claude -p do the task", "node /opt/x y/claude --model m --print", "codex exec --json -", "/a/codex --model m exec hi",
                     "node /opt/lib/node_modules/@anthropic-ai/claude-code/cli.js -p task", "/opt/bin/node --max-old-space-size=4096 /x/claude.js --print",
                     "node /opt/lib/node_modules/@openai/codex/bin/codex.js exec -", "npx claude -p task", "npm exec @openai/codex exec task", "codex e task"):
            self.processes.write_text(f"{IDLE}  900 {line}\n")
            self.assert_result(self.run_script("--run"), 0, "deferred: 1 headless")
        self.processes.write_text(IDLE)
        (self.state / "PAUSE").touch()
        self.assert_result(self.run_script("--run"), 0, "paused")
        self.assert_result(self.run_script("--dry-run"), 0, "paused")

    def test_unreadable_process_list_or_bad_runner_never_starts(self):
        self.ready("exit 0")
        self.processes.write_text("")
        self.assert_result(self.run_script("--run"), 1, "cannot list processes")
        self.processes.write_text(IDLE)
        for text, expected in (("relative/runner\n", "not absolute"), (f"{self.tmp}/missing\n", "missing or not executable")):
            (self.state / "runners").write_text(text)
            self.assert_result(self.run_script("--run"), 1, expected)

    def test_uncertain_process_check_never_starts(self):
        """A detection error must not read as "no worker": each of these is a refusal, not a zero."""
        self.ready("exit 0")
        self.assert_result(self.run_script("--run", FAKE_PS_EXIT="1"), 1, "cannot list processes")
        cases = (
            ("cut short", OTHERS),
            ("file name in another command", OTHERS + "  900 vim /tmp/fallback_watchdog.sh\n"),
            ("same script, other process", OTHERS + OWN.replace("@SELF@", "@SELF@0")),
            ("own id only in the arguments", OTHERS + "  900 vim @SELF@ /tmp/fallback_watchdog.sh\n"),
            ("no id column", IDLE + "/sbin/launchd\n"),
            ("id is not a number", IDLE + "12x /sbin/launchd\n"),
            ("id without a command", IDLE + "  900\n"),
            ("blank row", OWN + "\n" + OTHERS),
        )
        for name, listing in cases:
            with self.subTest(name):
                self.processes.write_text(listing)
                self.assert_result(self.run_script("--run"), 1, "cannot list processes")
        self.processes.write_text(IDLE)
        for tool in ("grep", "awk"):
            self.executable(self.tmp / "bin" / tool, "exit 2")
            for mode in ("--run", "--dry-run"):
                self.assert_result(self.run_script(mode), 1, "cannot list processes")
            (self.tmp / "bin" / tool).unlink()
        self.assertIn("cannot list processes", (self.state / "watchdog.log").read_text())

    # The chain

    def test_success_refreshes_heartbeat_and_ends_the_stale_state(self):
        self.ready('[ -s "$1" ] || exit 9', "exit 0")
        self.assert_result(self.run_script("--run", "--respect-heartbeat"), 0, "finished one pass", ["1"])
        self.assertFalse((self.state / "RECONCILE").exists())
        self.assertFalse((self.state / "run.lock").exists())
        self.assert_result(self.run_script("--run", "--respect-heartbeat"), 0, "fresh", ["1"])

    def test_failed_heartbeat_write_keeps_the_marker_and_blocks_a_second_start(self):
        self.ready("exit 0")
        before = (self.state / "heartbeat").read_text()
        # Only the heartbeat write fails; the marker stays writable, so its removal would show.
        self.executable(self.tmp / "bin/mv", f'for last; do :; done\n[ "$last" = "{self.state}/heartbeat" ] && exit 1\nexec {shutil.which("mv")} "$@"')
        self.assert_result(self.run_script("--run"), 1, "could not be updated", ["1"])
        self.assertEqual((self.state / "heartbeat").read_text(), before)
        self.assertTrue((self.state / "RECONCILE").exists())
        self.assert_result(self.run_script("--run", "--respect-heartbeat"), 1, "reconcile first", ["1"])

    def late_clock(self):
        """The clock reads one second past epoch 4000000000 once the returned file exists."""
        late = self.tmp / "late"
        self.executable(self.tmp / "bin/date", f'if [ "$*" = +%s ] && [ -e "{late}" ]; then echo 4000000001; else exec {shutil.which("date")} "$@"; fi')
        return late

    def test_deadline_that_passes_during_the_last_checks_starts_nothing(self):
        late = self.late_clock()
        # Only the check made under the lock is slow. A delay in the first one is caught by the second.
        slow_list = {"FAKE_PS_THEN": f'[ ! -d "{self.state}/run.lock" ] || touch "{late}"'}
        slow_second_list = {"FAKE_PS_THEN": f'[ ! -e "{self.calls}" ] || touch "{late}"'}
        slow_marker = {"SLOW_MARKER": "1"}
        self.executable(self.tmp / "bin/mv", f'for last; do :; done\n[ -n "${{SLOW_MARKER:-}}" ] && [ "$last" = "{self.state}/RECONCILE" ] && touch "{late}"\nexec {shutil.which("mv")} "$@"')
        expiry = (["--expires-at", "4000000000"], {"AGENT_FALLBACK_TIMEOUT_MINUTES": "100000000"}, 0, "expired: past --expires-at")
        limit = ([], {}, 1, "time limit reached; runner")
        for name, slow, started in (("process list", slow_list, []), ("marker write", slow_marker, []), ("process list before runner 2", slow_second_list, ["1"])):
            for args, env, code, text in (expiry, limit):
                with self.subTest(name, limit=text):
                    shutil.rmtree(self.state, ignore_errors=True)
                    for path in (self.calls, late):
                        path.unlink(missing_ok=True)
                    self.ready("exit 75", "exit 0")
                    before = (self.state / "heartbeat").read_text()
                    self.assert_result(self.run_script("--run", *args, **env, **slow), code, text, started)
                    self.assertTrue(late.exists())
                    self.assertEqual((self.state / "heartbeat").read_text(), before)
                    for left in ("RECONCILE", "run.lock", f"runner-{len(started) + 1}.log"):
                        self.assertFalse((self.state / left).exists(), left)
                    self.assertEqual((self.state / "watchdog.log").read_text().count("started runner"), len(started))

    def change_during(self, point, runner, action):
        """Run `action` once, inside one slow step that precedes the start of `runner`."""
        state, once, real = self.state, self.tmp / "changed", {name: shutil.which(name, path=os.defpath) for name in ("mv", "date")}
        # Each read counted here is followed by progress one second newer than it, which causes another
        # read. The clock then moves on two seconds, so no test has to wait.
        behind = self.tmp / "behind"
        read = {"second clock read": 2, "third clock read": 3}.get(point, 0)
        for path in (self.calls, once, behind, self.tmp / "no clock"):
            path.unlink(missing_ok=True)
        shutil.rmtree(state, ignore_errors=True)
        change = self.executable(self.tmp / "change", f'[ ! -e "{once}" ] || exit 0\ncd "{state}" && {action}\ntouch "{once}"')
        # Runner one: only under the lock. Runner two: only after runner one has run.
        when = f'[ "$POINT" = "{{}}" ] && [ -e "{self.calls if runner == 2 else state / "run.lock"}" ]'
        self.executable(self.tmp / "bin/mv", f'for last; do :; done\nif {when.format("marker write")} && [ "$last" = "{state}/RECONCILE" ]; then "{change}"; fi\nexec {real["mv"]} "$@"')
        self.executable(self.tmp / "bin/date", f'[ "$*" = +%s ] || exec {real["date"]} "$@"\n[ ! -e "{self.tmp}/no clock" ] || exit 1\n'
                        f'reads=$(cat "{behind}" 2>/dev/null || echo 0); now=$(($({real["date"]} +%s) + 2 * reads)); echo "$now"\n'
                        f'grep -q "runner {runner} of" "{state}/RECONCILE" 2>/dev/null || exit 0\n'
                        f'if {when.format("last clock read")}; then "{change}"; fi\n'
                        f'case "$POINT" in second*|third*|every*) ;; *) exit 0 ;; esac\n'
                        f'if [ "$POINT" = "every clock read" ]; then touch "{once}"; elif [ -e "{once}" ]; then exit 0; fi\n'
                        f'if [ $((reads + 1)) = {read} ]; then "{change}"; else echo $((now + 1)) > "{state}/heartbeat"; echo $((reads + 1)) > "{behind}"; fi')
        return {"POINT": point, "FAKE_PS_THEN": f'if {when.format("process list")}; then "{change}"; fi'}

    def assert_not_started(self, runner, done, code, text):
        self.assert_result(done, code, f"{text}; runner {runner} was not started", ["1"][:runner - 1])
        self.assertTrue((self.tmp / "changed").exists())
        # A runner that is stopped at once may leave no call, so look for the start itself too.
        self.assertFalse((self.state / f"runner-{runner}.log").exists())
        log = (self.state / "watchdog.log").read_text()
        self.assertEqual(log.count("started runner"), runner - 1)
        self.assertIn(f"runner {runner} was not started", log)
        self.assertFalse((self.state / "run.lock").exists())

    def test_change_during_the_last_checks_starts_nothing(self):
        scheduled, manual = ("--respect-heartbeat",), ()
        points = ("process list", "marker write", "last clock read", "second clock read", "third clock read")
        stops = (("PAUSE", "touch PAUSE", 0, "paused: PAUSE exists"), ("DONE", "touch DONE", 0, "done: the work is marked finished"))
        fresh = ("fresh heartbeat", "/bin/date +%s > heartbeat", 0, "fresh: last progress 0 min ago")
        broken = (("no heartbeat", "rm heartbeat", 1, "unknown: no heartbeat; run --init once"),
                  ("invalid heartbeat", "echo soon > heartbeat", 1, "unknown: heartbeat is not epoch seconds"),
                  ("future heartbeat", "echo 9999999999 > heartbeat", 1, "unknown: heartbeat is in the future; check the clock"),
                  ("unreadable clock", 'touch "../no clock"', 1, "unknown: cannot read the clock"))
        cases = [(mode, point, runner, *change) for mode in (scheduled, manual) for point in points for runner in (1, 2) for change in stops]
        cases += [(scheduled, point, runner, *fresh) for point in points for runner in (1, 2)]
        cases += [(scheduled, "every clock read", runner, "progress at every read", ":", *fresh[2:]) for runner in (1, 2)]
        cases += [(scheduled, "marker write", 1, *change) for change in broken]
        cases += [(manual, "second clock read", 1, *change) for change in broken[:3]]
        for mode, point, runner, name, action, code, text in cases:
            with self.subTest(name, mode=mode, point=point, runner=runner):
                env = self.change_during(point, runner, f"{action}; cp -R . ../after")
                shutil.rmtree(self.tmp / "after", ignore_errors=True)
                self.ready("exit 75", "exit 0")
                self.assert_not_started(runner, self.run_script("--run", *mode, **env), code, text)
                self.assertFalse((self.state / "RECONCILE").exists())
                for left in ("PAUSE", "DONE", "heartbeat") if point != "every clock read" else ():  # the file that stopped the run stays as it was written
                    now, then = self.state / left, self.tmp / "after" / left
                    self.assertEqual(now.read_bytes() if now.exists() else None, then.read_bytes() if then.exists() else None, left)

    def test_heartbeat_refreshed_during_the_last_checks_does_not_stop_a_manual_start(self):
        for point in ("process list", "last clock read", "second clock read", "third clock read", "every clock read"):
            for runner in (1, 2):
                with self.subTest(point=point, runner=runner):
                    env = self.change_during(point, runner, "/bin/date +%s > heartbeat")
                    self.ready("exit 75", "exit 0")
                    self.assert_result(self.run_script("--run", **env), 0, "runner 2 finished", ["1", "2"])
                    self.assertTrue((self.tmp / "changed").exists())

    def test_marker_that_cannot_be_removed_is_reported_and_claims_no_start(self):
        self.executable(self.tmp / "bin/rm", f'for last; do :; done\n[ "$last" != "{self.state}/RECONCILE" ] || exit 1\nexec {shutil.which("rm")} "$@"')
        for action, text in (("touch PAUSE", "paused: PAUSE exists"), ("/bin/date +%s > heartbeat", "fresh: last progress 0 min ago")):
            with self.subTest(text):
                env = self.change_during("marker write", 1, action)
                self.ready("exit 0")
                self.assert_not_started(1, self.run_script("--run", "--respect-heartbeat", **env), 1, text)
                self.assertIn("RECONCILE could not be removed", (self.state / "watchdog.log").read_text())
                marker = (self.state / "RECONCILE").read_text()
                self.assertIn("runner 1 of 1 about to start", marker)
                self.assertNotIn("started", marker)
        self.assert_result(self.run_script("--run", "--respect-heartbeat"), 1, "reconcile first")
        # The same failure after a clean rejection still blocks runner two.
        (self.tmp / "bin/date").unlink()
        shutil.rmtree(self.state)
        self.ready("exit 75", "exit 0")
        self.assert_result(self.run_script("--run"), 1, "reconcile first", ["1"])

    def test_finish_after_expiry_is_not_accepted(self):
        """The runner ends past --expires-at while the watchdog sleeps between two polls."""
        late = self.late_clock()
        for code in (0, 75):
            with self.subTest(code=code):
                shutil.rmtree(self.state, ignore_errors=True)
                for path in (self.calls, late):
                    path.unlink(missing_ok=True)
                self.ready(f'sleep 0.3; touch "{late}"; exit {code}', "exit 0")
                before = (self.state / "heartbeat").read_text()
                done = self.run_script("--run", "--expires-at", "4000000000", AGENT_FALLBACK_POLL_SECONDS="1", AGENT_FALLBACK_TIMEOUT_MINUTES="100000000")
                self.assert_result(done, 1, f"expired: runner 1 ended with exit {code} after the deadline", ["1"])
                self.assertEqual((self.state / "heartbeat").read_text(), before)
                self.assertTrue((self.state / "RECONCILE").exists())

    def test_done_ends_the_routine_without_stopping_the_runner_that_wrote_it(self):
        self.ready('touch "$AGENT_FALLBACK_STATE_DIR/DONE"; sleep 0.4')
        self.assert_result(self.run_script("--run"), 0, "finished one pass", ["1"])
        self.beat(42)
        self.assert_result(self.run_script("--run", "--respect-heartbeat"), 0, "done", ["1"])

    def test_only_a_rejection_before_work_moves_on(self):
        self.ready("exit 75", "exit 0", "exit 0")
        self.assert_result(self.run_script("--run"), 0, "runner 2 finished", ["1", "2"])

    def test_all_rejected_stops_without_a_marker(self):
        self.ready("exit 75", "exit 75")
        self.assert_result(self.run_script("--run"), 1, "all 2 runner(s) rejected", ["1", "2"])
        self.assertFalse((self.state / "RECONCILE").exists())

    def test_other_failures_stop_and_block_the_next_scheduled_run(self):
        # The message mentions a quota, but the exit code does not claim a clean rejection.
        self.ready('echo "429 quota exceeded, secret-looking text"; exit 1', "exit 0")
        self.assert_result(self.run_script("--run"), 1, "failed with exit 1", ["1"])
        self.assert_result(self.run_script("--run", "--respect-heartbeat"), 1, "reconcile first", ["1"])
        log = (self.state / "watchdog.log").read_text()
        self.assertNotIn("secret-looking", log)
        self.assertNotIn(str(self.tmp), log)
        (self.state / "RECONCILE").unlink()
        (self.tmp / "runner 1").write_text("#!/bin/bash\nexit 0\n")
        self.assert_result(self.run_script("--run"), 0, "finished", ["1"])

    def test_rejection_after_work_began_stops(self):
        self.ready('touch "$AGENT_FALLBACK_STARTED_FILE"; exit 75', "exit 0")
        self.assert_result(self.run_script("--run"), 1, "after work began", ["1"])
        self.assertTrue((self.state / "RECONCILE").exists())

    def test_time_limit_stops_the_chain(self):
        self.ready("sleep 20", "exit 0")
        begun = time.time()
        done = self.run_script("--run", "--expires-at", str(int(begun) + 2))
        self.assertLess(time.time() - begun, 10)
        self.assert_result(done, 1, "time limit reached", ["1"])
        self.assertTrue((self.state / "RECONCILE").exists())

    def start_long_run(self):
        self.ready(f'sleep 20 & echo $! > "{self.tmp}/child"; wait', "exit 0")
        process = subprocess.Popen(self.cmd("--run"), env=self.env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.addCleanup(lambda: process.poll() is None and process.kill())
        for _ in range(100):
            if (self.tmp / "child").exists() and (self.tmp / "child").read_text().strip():
                return process, int((self.tmp / "child").read_text())
            time.sleep(0.05)
        self.fail("runner did not start")

    def assert_gone(self, pid):
        for _ in range(40):
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                return
            time.sleep(0.05)
        self.fail("the runner's child process is still alive")

    def test_pause_mid_run_stops_the_runner_and_a_second_watchdog_is_locked_out(self):
        process, child = self.start_long_run()
        for mode in ("--dry-run", "--run"):
            self.assert_result(self.run_script(mode), 0, "another watchdog", ["1"])
        (self.state / "PAUSE").touch()
        out, _ = process.communicate(timeout=20)
        self.assertEqual(process.returncode, 1, out)
        self.assertIn("PAUSE appeared", out)
        self.assertEqual(self.started(), ["1"])
        self.assertTrue((self.state / "RECONCILE").exists())
        self.assertFalse((self.state / "run.lock").exists())
        self.assert_gone(child)

    def test_interrupted_watchdog_stops_its_runner_and_leaves_the_marker(self):
        process, child = self.start_long_run()
        process.send_signal(signal.SIGTERM)
        process.communicate(timeout=20)
        self.assertTrue((self.state / "RECONCILE").exists())
        self.assertFalse((self.state / "run.lock").exists())
        self.assert_gone(child)

    # The lock

    def hold(self, owner):
        lock = self.state / "run.lock"
        lock.mkdir()
        if owner is not None:
            (lock / "owner").write_text(owner)

    def dead_pid(self):
        process = subprocess.Popen(["true"])
        process.wait()
        return process.pid

    def test_live_unknown_or_reused_owner_keeps_the_lock(self):
        self.ready("exit 0")
        same = "Thu Jan 15 09:00:00 2026"
        for owner, code, text in ((f"{os.getpid()}\n{same}\n", 0, "another watchdog"), (f"{os.getpid()}\nan earlier start\n", 1, "another process"), (None, 1, "unknown"), ("x\n", 1, "unknown")):
            self.hold(owner)
            for mode in ("--run", "--dry-run"):
                self.assert_result(self.run_script(mode), code, text)
            self.assertTrue((self.state / "run.lock").is_dir())
            shutil.rmtree(self.state / "run.lock")

    def test_dead_owner_is_reclaimed_unless_its_attempt_was_in_flight(self):
        self.ready("exit 0")
        self.hold(f"{self.dead_pid()}\nThu Jan 15 09:00:00 2026\n")
        (self.state / "RECONCILE").write_text("runner 1 started; result not recorded\n")
        self.assert_result(self.run_script("--run"), 1, "reconcile first")
        (self.state / "RECONCILE").unlink()
        self.assert_result(self.run_script("--run"), 0, "finished", ["1"])
        self.assertFalse((self.state / "run.lock").exists())

    def test_simultaneous_watchdogs_start_one_runner(self):
        for stale_lock in (False, True):
            with self.subTest(stale_lock=stale_lock):
                shutil.rmtree(self.state, ignore_errors=True)
                self.calls.unlink(missing_ok=True)
                self.ready("sleep 1")
                if stale_lock:
                    self.hold(f"{self.dead_pid()}\n\n")
                group = [subprocess.Popen(self.cmd("--run", "--respect-heartbeat"), env=self.env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for _ in range(6)]
                for process in group:
                    process.communicate(timeout=30)
                self.assertEqual(self.started(), ["1"])

    def test_log_rotates(self):
        self.ready("exit 0")
        (self.state / "watchdog.log").write_text("earlier entry\n" * 100)
        self.run_script("--run", AGENT_FALLBACK_LOG_MAX_BYTES="200")
        self.assertTrue((self.state / "watchdog.log.1").read_text().startswith("earlier entry"))
        self.assertNotIn("earlier entry", (self.state / "watchdog.log").read_text())


class ExampleAdapter(unittest.TestCase):
    """Runs the documented adapter as written, with a stand-in CLI in a temporary Git repository."""

    def test_only_a_verified_rejection_exits_75(self):
        text = (SKILL / "references/configuration.md").read_text()
        script = re.search(r"```bash\n(.*?)```", text, re.S).group(1)
        limit = "PASTE THE EXACT LIMIT OR SIGN-IN MESSAGE OF YOUR CLI"
        self.assertIn(limit, script)
        cases = (
            ("verified rejection", f"echo '{limit}'; exit 75", 75),
            ("verified rejection, other code", f"echo '{limit}'; exit 1", 75),
            ("verified rejection between blank lines", f"printf '\\n  %s \\n\\n' '{limit}'; exit 1", 75),
            ("unclassified 75", "echo 'temporary failure'; exit 75", 1),
            ("limit quoted in another error", f"echo 'test failed: expected \"{limit}\" but got I/O error'; exit 75", 1),
            ("limit, then another error", f"echo '{limit}'; echo 'failed to read checkpoint' >&2; exit 75", 1),
            ("another error, then limit", f"echo 'failed to read checkpoint'; echo '{limit}'; exit 75", 1),
            ("silent 75", "exit 75", 1),
            ("limit after the started file", f"touch \"$AGENT_FALLBACK_STARTED_FILE\"; echo '{limit}'; exit 75", 1),
            ("limit after an edit to a file that was already changed", f"echo more >> page; echo '{limit}'; exit 75", 1),
            ("limit, then Git cannot answer", f"mv .git gone; echo '{limit}'; exit 75", 1),
            ("other failure", "exit 3", 3),
            ("success", "exit 0", 0),
        )
        for name, body, expected in cases:
            with self.subTest(name), tempfile.TemporaryDirectory() as tmp:
                tmp = Path(tmp)
                work = tmp / "work/example-project"
                work.mkdir(parents=True)
                (tmp / "bin").mkdir()
                for path, content in ((tmp / "bin/claude", f"#!/bin/bash\n{body}\n"), (tmp / "adapter", script)):
                    path.write_text(content)
                    path.chmod(0o755)
                (tmp / "prompt").write_text("Synthetic prompt.\n")
                (work / "page").write_text("one\n")
                env = dict(os.environ, HOME=str(tmp), PATH=f"{tmp}/bin:{os.environ['PATH']}", GIT_CONFIG_GLOBAL=os.devnull,
                           GIT_CEILING_DIRECTORIES=str(tmp), AGENT_FALLBACK_STARTED_FILE=str(tmp / "started"))
                for args in (["init", "-q"], ["add", "page"], ["-c", "user.name=Example", "-c", "user.email=example@example.com", "commit", "-qm", "base"]):
                    subprocess.run(["git", *args], cwd=work, env=env, check=True, capture_output=True)
                (work / "page").write_text("one\ntwo\n")  # left half done by the earlier worker
                done = subprocess.run([str(tmp / "adapter"), str(tmp / "prompt")], env=env, capture_output=True, text=True)
                self.assertEqual(done.returncode, expected, done.stdout + done.stderr)


class Templates(unittest.TestCase):
    def test_plist_renders_to_a_dry_run_that_respects_the_heartbeat(self):
        text = (SKILL / "references/com.example.agent-fallback-watchdog.plist.template").read_text()
        for name in ("__HOME__", "__SKILL_DIR__"):
            self.assertIn(name, text)
            text = text.replace(name, "/example")
        self.assertIn("<string>__EXPIRES_AT__</string>", text)
        text = text.replace("__EXPIRES_AT__", "4000000000")
        self.assertNotIn("__", text)
        plist = plistlib.loads(text.encode())
        self.assertIn("--dry-run", plist["ProgramArguments"])
        self.assertEqual(plist["ProgramArguments"][-2:], ["--expires-at", "4000000000"])
        self.assertIn("--respect-heartbeat", plist["ProgramArguments"])
        self.assertNotIn("--run", plist["ProgramArguments"])
        self.assertFalse(plist["RunAtLoad"])


if __name__ == "__main__":
    unittest.main()
