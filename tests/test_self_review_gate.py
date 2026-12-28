"""Self-review gate checker. Synthetic records only."""
from __future__ import annotations

import copy
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "skills/self-review-gate"
spec = importlib.util.spec_from_file_location("check_gate", PKG / "scripts/check_gate.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

EXAMPLE = json.loads((PKG / "examples/gate-record.json").read_text())


def record(**changes):
    data = copy.deepcopy(EXAMPLE)
    data.update(changes)
    return data


class GateTests(unittest.TestCase):
    def test_worked_example_acts(self):
        result = gate.check(record())
        self.assertEqual(result["verdict"], "act", result["findings"])

    def test_owner_only_category_cannot_be_lowered(self):
        result = gate.check(record(categories=["shared-merge"], tier=1))
        self.assertEqual(result["verdict"], "needs-owner")
        self.assertEqual(result["tier"], 2)

    def test_irreversible_goes_to_owner(self):
        self.assertEqual(gate.check(record(reversible=False))["verdict"], "needs-owner")

    def test_tier_two_always_needs_owner_even_when_green(self):
        self.assertEqual(gate.check(record(tier=2))["verdict"], "needs-owner")

    def test_failing_check_blocks(self):
        data = record()
        data["checks"][1]["exit_code"] = 1
        self.assertEqual(gate.check(data)["verdict"], "blocked")

    def test_check_on_old_revision_blocks(self):
        data = record()
        data["checks"][0]["revision"] = "aaaaaaa"
        self.assertEqual(gate.check(data)["verdict"], "blocked")

    def test_branch_name_is_not_a_tip(self):
        self.assertEqual(gate.check(record(tip="main"))["verdict"], "blocked")

    def test_self_review_does_not_count(self):
        data = record()
        data["review"]["author_is_reviewer"] = True
        self.assertEqual(gate.check(data)["verdict"], "blocked")

    def test_reviewer_that_read_author_reasoning_does_not_count(self):
        data = record()
        data["review"]["saw_author_reasoning"] = True
        self.assertEqual(gate.check(data)["verdict"], "blocked")

    def test_stale_review_blocks(self):
        data = record()
        data["review"]["revision"] = "bbbbbbb"
        self.assertEqual(gate.check(data)["verdict"], "blocked")

    def test_unresolved_finding_blocks(self):
        data = record()
        data["review"]["findings"].append({"title": "x", "disposition": "unresolved"})
        self.assertEqual(gate.check(data)["verdict"], "blocked")

    def test_fixed_finding_needs_evidence(self):
        data = record()
        data["review"]["findings"][0]["evidence"] = ""
        self.assertEqual(gate.check(data)["verdict"], "blocked")

    def test_missing_revert_blocks(self):
        self.assertEqual(gate.check(record(revert=""))["verdict"], "blocked")

    def test_failed_post_verify_means_revert(self):
        data = record(post_verify={"command": "python3 -m unittest", "exit_code": 1, "observed": "FAILED (failures=1)"})
        self.assertEqual(gate.check(data)["verdict"], "revert")

    def test_post_verify_string_exit(self):
        data = record(post_verify={"command": "python3 -m unittest", "exit_code": "0", "observed": "OK"})
        self.assertEqual(gate.check(data)["verdict"], "revert")

    def test_green_post_verify_still_acts(self):
        data = record(post_verify=[{"command": "python3 -m unittest", "exit_code": 0, "observed": "OK"}])
        self.assertEqual(gate.check(data)["verdict"], "act")

    def test_tier_zero_needs_only_revert(self):
        data = {"action": "edit a local note", "tier": 0, "reversible": True, "revert": "git checkout -- note.md"}
        self.assertEqual(gate.check(data)["verdict"], "act")

    def test_bad_tier_blocks(self):
        self.assertEqual(gate.check(record(tier=5))["verdict"], "blocked")

    def test_cli_exit_codes_and_log_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "review").mkdir()
            (tmp / "review/pr7-reviewer.txt").write_text("Reviewed revision: 3f9c2a1\nPASS\n")
            good = tmp / "good.json"
            good.write_text(json.dumps(record()))
            shared = tmp / "shared.json"
            shared.write_text(json.dumps(record(categories=["external-send"])))
            log = tmp / "decisions.tsv"
            self.assertEqual(gate.main([str(good), "--log", str(log)]), 0)
            self.assertEqual(gate.main([str(shared), "--log", str(log)]), 2)
            rows = log.read_text().splitlines()
            self.assertEqual(rows[0].split("\t"), ["ts", "phase", "decision", "why", "evidence", "result"])
            self.assertEqual(len(rows), 3)
            self.assertTrue(rows[1].endswith("\tact"))
            self.assertTrue(rows[2].endswith("\tneeds-owner"))
            self.assertTrue(all(len(r.split("\t")) == 6 for r in rows))

    def test_log_cells_cannot_start_a_formula(self):
        self.assertEqual(gate._cell("=SUM(A1)"), "'=SUM(A1)")
        self.assertEqual(gate._cell("a\tb\nc"), "a b c")

    def test_scalar_or_padded_owner_tag_still_needs_owner(self):
        self.assertEqual(gate.check(record(categories="external-send"))["verdict"], "needs-owner")
        self.assertEqual(gate.check(record(categories=[" External-Send "]))["verdict"], "needs-owner")

    def test_unknown_category_blocks(self):
        self.assertEqual(gate.check(record(categories=["external_send"]))["verdict"], "blocked")

    def test_check_without_revision_blocks(self):
        data = record()
        del data["checks"][0]["revision"]
        self.assertEqual(gate.check(data)["verdict"], "blocked")
        data["checks"][0]["revision"] = None
        self.assertEqual(gate.check(data)["verdict"], "blocked")

    def test_boolean_exit_code_is_not_success(self):
        data = record()
        data["checks"][0]["exit_code"] = False
        self.assertEqual(gate.check(data)["verdict"], "blocked")
        data = record(post_verify={"command": "x", "exit_code": False, "observed": "failed"})
        self.assertEqual(gate.check(data)["verdict"], "revert")

    def test_review_verdict_must_be_pass(self):
        data = record()
        del data["review"]["verdict"]
        self.assertEqual(gate.check(data)["verdict"], "blocked")

    def test_missing_evidence_file_blocks_when_base_given(self):
        data = record()
        data["review"]["evidence"] = "review/missing.txt"
        self.assertEqual(gate.check(data, base=PKG / "examples")["verdict"], "blocked")
        self.assertEqual(gate.check(record(), base=PKG / "examples")["verdict"], "act")

    def test_evidence_file_saying_block_blocks(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "r.txt").write_text("Reviewed revision: 3f9c2a1\nFinding: x\nBLOCK\n")
            data = record()
            data["review"]["evidence"] = "r.txt"
            data["review"]["findings"] = []
            self.assertEqual(gate.check(data, base=Path(tmp))["verdict"], "blocked")

    def test_failed_post_verify_reverts_even_when_record_is_stale(self):
        data = record(post_verify={"command": "x", "exit_code": 1, "observed": "FAILED"})
        data["review"]["revision"] = "bbbbbbb"
        self.assertEqual(gate.check(data)["verdict"], "revert")

    def test_rerun_catches_a_fabricated_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "review").mkdir()
            (tmp / "review/pr7-reviewer.txt").write_text("Reviewed revision: 3f9c2a1\nPASS\n")
            data = record()
            data["checks"] = [{"command": "python3 -c 'import sys; sys.exit(0)'", "exit_code": 0, "observed": "ok", "revision": data["tip"]},
                              {"command": "python3 -c 'import sys; sys.exit(2)'", "exit_code": 0, "observed": "OK", "revision": data["tip"]}]
            path = tmp / "gate.json"
            path.write_text(json.dumps(data))
            self.assertEqual(gate.main([str(path)]), 0)
            self.assertEqual(gate.main([str(path), "--rerun", "--cwd", str(tmp)]), 1)

    def test_duplicate_fields_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "dup.json")
            path.write_text('{"action": "send", "tier": 0, "categories": ["external-send"], "categories": [], "reversible": true, "revert": "x"}')
            self.assertEqual(gate.main([str(path)]), 1)

    def test_review_output_must_be_current_and_end_in_pass(self):
        cases = {"empty.txt": "", "old.txt": "Reviewed revision: aaaaaaa\nPASS\n", "cut.txt": "tip 3f9c2a1\nFinding: unresolved x\n"}
        with tempfile.TemporaryDirectory() as tmp:
            for name, text in cases.items():
                Path(tmp, name).write_text(text)
                data = record()
                data["review"]["evidence"] = name
                self.assertEqual(gate.check(data, base=Path(tmp))["verdict"], "blocked", name)

    def test_recorded_post_failure_reverts_before_any_other_rule(self):
        failed = {"command": "x", "exit_code": 7, "observed": "unhealthy"}
        for change in ({"tier": 2}, {"categories": ["external-send"]}, {"reversible": False}, {"tier": 9}):
            data = record(post_verify=failed, **change)
            self.assertEqual(gate.check(data)["verdict"], "revert", change)

    def _git_repo(self, tmp):
        import subprocess
        subprocess.run(["git", "init", "-q", str(tmp)], check=True)
        Path(tmp, "f").write_text("1")
        subprocess.run(["git", "-C", str(tmp), "add", "f"], check=True)
        subprocess.run(["git", "-C", str(tmp), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                        "commit", "-q", "-m", "c"], check=True)
        return subprocess.run(["git", "-C", str(tmp), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()

    def test_rerun_requires_the_tip_checked_out(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            head = self._git_repo(tmp)
            (tmp / "r.txt").write_text(f"Reviewed revision: {head[:7]}\nPASS\n")
            data = record(tip=head[:7])
            for c in data["checks"]:
                c["revision"] = head[:7]
                c["command"] = "true"
            data["review"].update(revision=head[:7], evidence="r.txt")
            path = tmp / "gate.json"
            path.write_text(json.dumps(data))
            self.assertEqual(gate.main([str(path), "--rerun", "--cwd", str(tmp)]), 0)
            data["checks"][1]["command"] = "exit 2"  # recorded as passing, actually fails at the tip
            path.write_text(json.dumps(data))
            self.assertEqual(gate.main([str(path)]), 0)
            self.assertEqual(gate.main([str(path), "--rerun", "--cwd", str(tmp)]), 1)
            data["checks"][1]["command"] = "true"
            path.write_text(json.dumps(data))
            data2 = json.loads(path.read_text())
            data2["tip"] = "1234567"
            for c in data2["checks"]:
                c["revision"] = "1234567"
            data2["review"]["revision"] = "1234567"
            (tmp / "r.txt").write_text("Reviewed revision: 1234567\nPASS\n")
            path.write_text(json.dumps(data2))
            self.assertEqual(gate.main([str(path), "--rerun", "--cwd", str(tmp)]), 1)

    def test_rerun_reruns_post_verify(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "review").mkdir()
            (tmp / "review/pr7-reviewer.txt").write_text("Reviewed revision: 3f9c2a1\nPASS\n")
            data = record(post_verify={"command": "exit 7", "exit_code": 0, "observed": "healthy"})
            path = tmp / "gate.json"
            path.write_text(json.dumps(data))
            self.assertEqual(gate.main([str(path)]), 0)
            self.assertEqual(gate.main([str(path), "--rerun", "--cwd", str(tmp)]), 3)

    def test_blank_category_blocks(self):
        self.assertEqual(gate.check(record(categories=[" "]))["verdict"], "blocked")

    def test_review_evidence_must_be_a_saved_file(self):
        data = record()
        data["review"]["evidence"] = "commit 3f9c2a1"
        self.assertEqual(gate.check(data, base=PKG / "examples")["verdict"], "blocked")

    def test_review_output_naming_another_revision_blocks(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "r.txt").write_text("Requested revision: 3f9c2a1\nActually reviewed revision: aaaaaaa\nPASS\n")
            data = record()
            data["review"]["evidence"] = "r.txt"
            self.assertEqual(gate.check(data, base=Path(tmp))["verdict"], "blocked")

    def test_findings_list_required_and_must_cover_stated_findings(self):
        data = record()
        del data["review"]["findings"]
        self.assertEqual(gate.check(data)["verdict"], "blocked")
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "r.txt").write_text("Reviewed revision: 3f9c2a1\nVerified finding: a\nFinding: b\nPASS\n")
            data = record()
            data["review"]["evidence"] = "r.txt"
            self.assertEqual(gate.check(data, base=Path(tmp))["verdict"], "blocked")

    def test_malformed_review_still_reverts_on_failed_post(self):
        data = record(post_verify={"command": "x", "exit_code": 7, "observed": "failed"})
        data["review"]["kind"] = []
        self.assertEqual(gate.check(data)["verdict"], "revert")
        data = record()
        data["review"]["kind"] = []
        self.assertEqual(gate.check(data)["verdict"], "blocked")

    def test_rerun_refuses_a_dirty_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            head = self._git_repo(tmp)
            (tmp / "r.txt").write_text(f"Reviewed revision: {head[:7]}\nPASS\n")
            data = record(tip=head[:7])
            for c in data["checks"]:
                c.update(revision=head[:7], command="true")
            data["review"].update(revision=head[:7], evidence="r.txt")
            path = tmp / "gate.json"
            path.write_text(json.dumps(data))
            (tmp / "f").write_text("modified")
            self.assertEqual(gate.main([str(path), "--rerun", "--cwd", str(tmp)]), 1)




class ReleaseGateTests(unittest.TestCase):
    """Synthetic sanitized release records. No live CI, provider or host calls."""
    BASE, TIP, TREE, LANDED = (c * 40 for c in "abcd")

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.packet = Path(self.tmp.name)

    def write_review(self, d):
        import hashlib
        r = d["release"]
        data = (f"Reviewed revision: {d['tip']}\nReviewed release base: {r['base']}\n"
                f"Reviewed release tree: {r['candidate_tree']}\n"
                f"Reviewed release destination: {r['destination']}\n"
                f"Reviewed release visibility: {r['visibility']}\nPASS\n").encode()
        (self.packet / "review.txt").write_bytes(data)
        r["review_sha256"] = hashlib.sha256(data).hexdigest()

    def release_record(self, private=False):
        d = record(tip=self.TIP)
        for c in d["checks"]:
            c["revision"] = self.TIP
        d["review"].update(revision=self.TIP, evidence="review.txt", findings=[])
        d["release"] = {
            "kind": "owner-private-static" if private else "public-docs",
            "destination": "fictional-owner/owner-site" if private else "fictional-owner/docs-repository/main",
            "visibility": "owner-only" if private else "public",
            "authorization_evidence": "synthetic owner scope receipt",
            "base": self.BASE, "observed_base": self.BASE, "observed_head": self.TIP,
            "candidate_tree": self.TREE, "ref_evidence": "synthetic fresh base/head readback",
            "trigger_inventory_complete": True, "automatic_effect": "verified-non-mutating",
            "trigger_evidence": "synthetic read-only CI/host inventory, no automatic provider mutation",
            "max_incremental_cents": 0, "approved_cap_cents": 100,
            "cost_evidence": "synthetic bounded inclusive incremental cost receipt",
            "private_material": "verified-none", "privacy_evidence": "synthetic complete outgoing diff/asset check",
            "review_sha256": "",
        }
        self.write_review(d)
        return d

    def decide(self, d, **kwargs):
        return gate.check(d, base=self.packet, release_required=True, **kwargs)["verdict"]

    def test_public_docs_and_private_static_controls(self):
        for private in (False, True):
            self.assertEqual(self.decide(self.release_record(private)), "act")

    def test_explicit_mode_no_release_record_is_blocked_legacy_unchanged(self):
        d = self.release_record()
        del d["release"]
        self.assertEqual(gate.check(d, base=self.packet)["verdict"], "act")
        self.assertEqual(self.decide(d), "blocked")

    def test_automatic_mode_when_release_record_present(self):
        d = self.release_record()
        d["release"]["automatic_effect"] = "unknown"
        self.assertEqual(gate.check(d, base=self.packet)["verdict"], "blocked")

    def test_unknown_mutating_or_unreviewed_triggers_hold(self):
        for field, value in (("automatic_effect", "unknown"), ("automatic_effect", "provider-mutation"),
                             ("automatic_effect", "unsigned"), ("trigger_inventory_complete", False),
                             ("trigger_inventory_complete", 1), ("trigger_evidence", "")):
            with self.subTest(field=field, value=value):
                d = self.release_record()
                d["release"][field] = value
                self.assertEqual(self.decide(d), "blocked")

    def test_unknown_over_cap_and_invalid_cost_hold(self):
        for field, value in (("max_incremental_cents", None), ("max_incremental_cents", 101),
                             ("max_incremental_cents", float("nan")), ("max_incremental_cents", False),
                             ("max_incremental_cents", -1), ("approved_cap_cents", None),
                             ("approved_cap_cents", "100"), ("cost_evidence", "")):
            with self.subTest(field=field, value=value):
                d = self.release_record()
                d["release"][field] = value
                self.assertEqual(self.decide(d), "blocked")

    def test_stale_base_or_head_and_shortened_sha_hold(self):
        for field, value in (("observed_base", self.LANDED), ("observed_head", self.LANDED),
                             ("base", self.BASE[:7]), ("candidate_tree", self.TREE[:7]), ("ref_evidence", "")):
            with self.subTest(field=field, value=value):
                d = self.release_record()
                d["release"][field] = value
                self.assertEqual(self.decide(d), "blocked")

    def test_private_or_unknown_data_holds_in_both_destinations(self):
        for private in (False, True):
            for value in ("present", "unknown", None):
                d = self.release_record(private)
                d["release"]["private_material"] = value
                self.assertEqual(self.decide(d), "blocked")

    def test_private_site_cannot_be_public_or_other_destination(self):
        d = self.release_record(True)
        d["release"]["visibility"] = "public"
        self.write_review(d)  # independent review alone cannot widen scope
        self.assertEqual(self.decide(d), "blocked")
        d = self.release_record(True)
        d["release"]["destination"] = "fictional-owner/other-site"
        self.assertEqual(self.decide(d), "blocked")

    def test_tip_review_only_and_tampered_hash_hold(self):
        import hashlib
        d = self.release_record()
        raw = f"Reviewed revision: {self.TIP}\nPASS\n".encode()
        (self.packet / "review.txt").write_bytes(raw)
        d["release"]["review_sha256"] = hashlib.sha256(raw).hexdigest()
        self.assertEqual(self.decide(d), "blocked")
        d = self.release_record()
        (self.packet / "review.txt").write_bytes((self.packet / "review.txt").read_bytes() + b"\n")
        self.assertEqual(self.decide(d), "blocked")

    def test_reviewer_rejects_conflicting_release_base_and_self_review(self):
        import hashlib
        d = self.release_record()
        raw = (self.packet / "review.txt").read_bytes().replace(b"PASS\n", f"Reviewed release base: {self.LANDED}\nPASS\n".encode())
        (self.packet / "review.txt").write_bytes(raw)
        d["release"]["review_sha256"] = hashlib.sha256(raw).hexdigest()
        self.assertEqual(self.decide(d), "blocked")
        d = self.release_record()
        d["review"]["author_is_reviewer"] = True
        self.assertEqual(self.decide(d), "blocked")

    def test_no_unscoped_or_missing_local_review(self):
        d = self.release_record()
        d["review"]["evidence"] = "../outside.txt"
        self.assertEqual(self.decide(d), "blocked")
        d = self.release_record()
        self.assertEqual(gate.check(d, release_required=True)["verdict"], "blocked")

    def landed_record(self, exit_code=0, rollback=False):
        d = self.release_record()
        d["post_verify"] = {"command": "synthetic landed check", "exit_code": exit_code, "observed": "result", "revision": self.LANDED}
        landed = {"revision": self.LANDED, "observed_revision": self.LANDED, "tree": self.TREE,
             "destination": d["release"]["destination"], "visibility": d["release"]["visibility"], "evidence": "synthetic exact landed readback", "rollback": None}
        if rollback:
            landed["rollback"] = {k: landed[k] for k in ("revision", "tree", "destination", "visibility")}
            landed["rollback"].update(authorized=True, action=d["revert"], evidence="synthetic separately authorized rollback scope")
        d["release"]["landed"] = landed
        return d

    def test_landed_readback_is_distinct_from_candidate(self):
        d = self.landed_record()
        self.assertEqual(self.decide(d), "act")
        d["post_verify"]["revision"] = self.TIP
        self.assertEqual(self.decide(d), "blocked")
        d["post_verify"]["revision"] = self.LANDED
        d["release"]["landed"]["tree"] = self.BASE
        self.assertEqual(self.decide(d), "blocked")
        d = self.landed_record()
        del d["release"]["landed"]
        self.assertEqual(self.decide(d), "blocked")

    def test_release_revert_requires_exact_bound_failure(self):
        d = self.landed_record(exit_code=1, rollback=True)
        self.assertEqual(self.decide(d), "revert")
        d["post_verify"]["exit_code"] = 0
        self.assertEqual(self.decide(d), "act")

    def test_release_missing_landed_or_wrong_failure_revision_never_reverts(self):
        d = self.landed_record(exit_code=1, rollback=True)
        d["post_verify"]["revision"] = self.BASE
        self.assertEqual(self.decide(d), "blocked")
        del d["release"]["landed"]
        self.assertEqual(self.decide(d), "blocked")
        d = self.landed_record(exit_code=1, rollback=True)
        d["post_verify"] = [d["post_verify"], {"command": "wrong revision", "observed": "failed", "exit_code": 1, "revision": self.BASE}]
        self.assertEqual(self.decide(d), "blocked")

    def test_release_stale_landed_wrong_scope_and_missing_authorization_never_revert(self):
        for field, value in (("observed_revision", self.BASE), ("tree", self.BASE), ("destination", "other"),
                             ("visibility", "owner-only"), ("evidence", ""), ("rollback", None)):
            with self.subTest(field=field):
                d = self.landed_record(exit_code=1, rollback=True)
                d["release"]["landed"][field] = value
                self.assertEqual(self.decide(d), "blocked")
        for field, value in (("authorized", False), ("revision", self.BASE), ("tree", self.BASE),
                             ("destination", "other"), ("visibility", "owner-only"), ("action", "different"), ("evidence", "")):
            with self.subTest(rollback_field=field):
                d = self.landed_record(exit_code=1, rollback=True)
                d["release"]["landed"]["rollback"][field] = value
                self.assertEqual(self.decide(d), "blocked")

    def test_release_invalid_preflight_does_not_revert_and_preserves_legacy(self):
        d = self.landed_record(exit_code=1, rollback=True)
        d["review"]["evidence"] = "../outside.txt"
        self.assertEqual(self.decide(d), "blocked")
        d = self.landed_record(exit_code=1, rollback=True)
        d["release"]["automatic_effect"] = "unknown"
        self.assertEqual(self.decide(d), "blocked")
        del d["release"]
        self.assertEqual(gate.check(d, base=self.packet)["verdict"], "revert")

    def test_release_cannot_downgrade_tier_or_add_ignored_field(self):
        d = self.release_record()
        d["tier"] = 0
        self.assertEqual(self.decide(d), "blocked")
        d = self.release_record()
        d["release"]["undeclared_provider_action"] = True
        self.assertEqual(self.decide(d), "blocked")

    def test_cli_requires_release_and_never_reruns_commands(self):
        d = self.release_record()
        path = self.packet / "gate.json"
        path.write_text(json.dumps(d))
        self.assertEqual(gate.main([str(path), "--release"]), 0)
        self.assertEqual(gate.main([str(path), "--release", "--rerun"]), 1)
        del d["release"]
        path.write_text(json.dumps(d))
        self.assertEqual(gate.main([str(path), "--release"]), 1)


if __name__ == "__main__":
    unittest.main()
