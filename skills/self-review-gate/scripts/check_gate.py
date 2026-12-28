#!/usr/bin/env python3
"""Check a self-review gate record and say whether the agent may act.

Offline and standard library only. It checks bookkeeping: that each required
step was recorded, passed, and points at evidence. It does not run the checks,
judge whether the review was good, or grant permission the owner has not given.

Exit codes: 0 act, 1 blocked (fix and rerun), 2 needs the owner, 3 revert now.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ACT, BLOCKED, NEEDS_OWNER, REVERT = "act", "blocked", "needs-owner", "revert"
EXIT = {ACT: 0, BLOCKED: 1, NEEDS_OWNER: 2, REVERT: 3}

# Categories that always need the owner, whatever tier the record claims.
OWNER_ONLY = {
    "external-send",      # chat, email, social, or any message other people read
    "shared-merge",       # merge, undraft, or queue on a repository other people own
    "secret",             # reading, printing, moving, or rotating a credential
    "paid-over-cap",      # spend above the owner's stated cap
    "delete-user-data",   # deleting data that is not a regenerable cache
    "kill-process",       # stopping a process the agent did not start
    "infra-restart",      # restarting a shared runtime, VM, or container host
    "answer-key",         # opening or editing sealed grading material
    "force-push",         # rewriting history that has been pushed
    "skip-checks",        # bypassing hooks, CI, or a pre-check
    "permission-change",  # widening the agent's own permissions or scope
}
FINDING_OK = {"fixed", "rejected", "duplicate"}
REVIEWER_KINDS = {"other-model", "fresh-context"}
SHA = re.compile(r"^[0-9a-f]{7,40}$")


def _nonempty(value) -> bool:
    return isinstance(value, str) and value.strip() != ""


def _checks_pass(checks, label, tip, findings):
    if not isinstance(checks, list) or not checks:
        findings.append(f"{label}: no checks recorded")
        return False
    ok = True
    for i, check in enumerate(checks):
        where = f"{label}[{i}]"
        if not isinstance(check, dict):
            findings.append(f"{where}: not an object")
            ok = False
            continue
        if not _nonempty(check.get("command")):
            findings.append(f"{where}: command missing")
            ok = False
        code = check.get("exit_code")
        if type(code) is not int or code != 0:  # bool and "0" are not exit codes
            findings.append(f"{where}: exit_code is {code!r}, not the integer 0")
            ok = False
        if not _nonempty(check.get("observed")):
            findings.append(f"{where}: observed output missing")
            ok = False
        if tip and check.get("revision") != tip:
            findings.append(f"{where}: ran on {check.get('revision')!r}, not the tip {tip}")
            ok = False
    return ok


def _categories(raw, findings):
    if raw is None:
        return set()
    if isinstance(raw, str):
        raw = [raw]
    if not isinstance(raw, list) or not all(isinstance(c, str) for c in raw):
        findings.append("categories must be a list of strings")
        return None
    if any(not c.strip() for c in raw):
        findings.append("categories contains a blank tag")
        return None
    tags = {c.strip().lower() for c in raw}
    unknown = sorted(tags - OWNER_ONLY)
    if unknown:
        findings.append("unknown categories (use the owner-only names): " + ", ".join(unknown))
        return None
    return tags



def check(record: dict, base: Path | None = None, *, release_required: bool = False) -> dict:
    """Return {'verdict', 'tier', 'findings'} for one gate record.

    base is the folder local evidence pointers resolve against; when it is
    None, evidence files are not looked up.
    """
    findings: list[str] = []
    if not isinstance(record, dict):
        return {"verdict": BLOCKED, "tier": None, "findings": ["record is not a JSON object"]}
    release_mode = release_required or "release" in record
    if release_mode:
        review = record.get("review")
        evidence = review.get("evidence") if isinstance(review, dict) else None
        try:
            if base is None or not _nonempty(evidence) or not (base / evidence).resolve().is_relative_to(base.resolve()):
                raise ValueError("local reviewer evidence must stay inside the packet")
        except (OSError, ValueError, RuntimeError) as error:
            return {"verdict": BLOCKED, "tier": record.get("tier"), "findings": [f"release: {error}"]}
    try:
        result = _decide(record, base, findings)
    except (TypeError, AttributeError, KeyError, ValueError, OSError) as error:
        findings.append(f"malformed record: {error}")
        result = {"verdict": BLOCKED, "tier": record.get("tier"), "findings": findings}
    if release_mode:
        if result["verdict"] == ACT:
            failed = _release_checks(record, base, result["findings"])
            if result["findings"]:
                result["verdict"] = BLOCKED
            elif failed:
                result["verdict"] = REVERT
                result["findings"].append("release: exact landed verification failed; recorded rollback scope requires host recheck")
        # Never apply legacy post-action authority to an unbound release.
        return result
    return _after(record, result["verdict"], result["tier"], result["findings"])


# Release is an explicitly selected, narrow additional gate. It consumes a
# freshly captured evidence record; it cannot inspect provider settings, attest
# authorship, authorize an action or guarantee the destination has not moved.
FULL_SHA = re.compile(r"[0-9a-f]{40}")
DIGEST = re.compile(r"[0-9a-f]{64}")
RELEASE_KEYS = {
    "kind", "destination", "visibility", "authorization_evidence",
    "base", "observed_base", "observed_head", "candidate_tree", "ref_evidence",
    "trigger_inventory_complete", "automatic_effect", "trigger_evidence",
    "max_incremental_cents", "approved_cap_cents", "cost_evidence",
    "private_material", "privacy_evidence", "review_sha256",
}


def _release_checks(record, base, findings):
    r = record.get("release")
    if type(record.get("tier")) is not int or record.get("tier") != 1:
        findings.append("release: requires recorded tier 1 review, not tier 0")
    after = record.get("post_verify") is not None
    expected_keys = RELEASE_KEYS | ({"landed"} if after else set())
    if not isinstance(r, dict) or set(r) != expected_keys:
        findings.append("release: missing or unexpected release fields; use documented record")
        return
    if (r["kind"], r["visibility"]) not in (
        ("public-docs", "public"), ("owner-private-static", "owner-only")
    ):
        findings.append("release: unsupported release kind/visibility")
    for name in ("destination", "authorization_evidence", "ref_evidence", "trigger_evidence",
                 "cost_evidence", "privacy_evidence"):
        if not _nonempty(r[name]) or "\n" in r[name] or "\r" in r[name]:
            findings.append(f"release.{name}: missing/invalid evidence or destination")
    for name, value in (("tip", record.get("tip")), *((k, r[k]) for k in
                          ("base", "observed_base", "observed_head", "candidate_tree"))):
        if not isinstance(value, str) or not FULL_SHA.fullmatch(value):
            findings.append(f"release.{name}: full 40-character SHA required")
    if r["base"] != r["observed_base"] or record.get("tip") != r["observed_head"]:
        findings.append("release: base or head moved; re-review the new composition")
    if r["trigger_inventory_complete"] is not True or r["automatic_effect"] != "verified-non-mutating":
        findings.append("release: automatic CI/provider effects unknown or mutating; manual gate required")
    costs = (r["max_incremental_cents"], r["approved_cap_cents"])
    if any(type(c) is not int or c < 0 for c in costs) or costs[0] > costs[1]:
        findings.append("release: unknown, invalid or over-cap total incremental cost")
    if r["private_material"] != "verified-none":
        findings.append("release: private material present or not cleared")
    failed = False
    if after:
        landed = r["landed"]
        if not isinstance(landed, dict) or set(landed) != {
            "revision", "observed_revision", "tree", "destination", "visibility", "evidence", "rollback"
        }:
            findings.append("release: post-action readback needs landed revision/tree/scope evidence")
        else:
            revision = landed["revision"]
            if not isinstance(revision, str) or not FULL_SHA.fullmatch(revision) or not _nonempty(landed["evidence"]):
                findings.append("release: actual landed revision and readback evidence required")
            if revision != landed["observed_revision"]:
                findings.append("release: landed destination has moved; manual incident review required")
            if any(landed[k] != r[v] for k, v in (("tree", "candidate_tree"), ("destination", "destination"), ("visibility", "visibility"))):
                findings.append("release: landed tree/scope differs from reviewed release")
            post = record["post_verify"]
            for i, item in enumerate(post if isinstance(post, list) else [post]):
                if not isinstance(item, dict) or not _nonempty(item.get("command")) or not _nonempty(item.get("observed")) or type(item.get("exit_code")) is not int or item.get("revision") != revision:
                    findings.append(f"release.post_verify[{i}]: malformed or not bound to landed revision")
                elif item["exit_code"] != 0:
                    failed = True
            if isinstance(post, list) and not post:
                findings.append("release: no landed checks recorded")
            rollback = landed["rollback"]
            if failed or rollback is not None:
                expected = {"authorized", "revision", "tree", "destination", "visibility", "action", "evidence"}
                if (not isinstance(rollback, dict) or set(rollback) != expected
                        or rollback["authorized"] is not True or not _nonempty(rollback["evidence"])
                        or rollback["action"] != record.get("revert")
                        or any(rollback[k] != landed[k] for k in ("revision", "tree", "destination", "visibility"))):
                    findings.append("release: exact rollback scope/authorization evidence missing or inconsistent; manual incident review required")
    # A prior review of a tip alone is not review of the composition or scope.
    # Require exact, hash-bound local reviewer output with one of each line.
    if not isinstance(r["review_sha256"], str) or not DIGEST.fullmatch(r["review_sha256"]):
        findings.append("release: exact reviewer evidence SHA256 required")
    review = record.get("review")
    if base is None or not isinstance(review, dict) or not _nonempty(review.get("evidence")):
        findings.append("release: local independent review evidence required")
        return
    try:
        path = (base / review["evidence"]).resolve()
        # Release receipts are intentionally scoped to their evidence folder.
        if not path.is_relative_to(base.resolve()) or not path.is_file():
            raise ValueError("review evidence outside packet or missing")
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != r["review_sha256"]:
            findings.append("release: reviewer evidence hash differs")
        lines = [line.strip() for line in data.decode("utf-8").splitlines() if line.strip()]
        fields = {
            "Reviewed revision:": record.get("tip"),
            "Reviewed release base:": r["base"],
            "Reviewed release tree:": r["candidate_tree"],
            "Reviewed release destination:": r["destination"],
            "Reviewed release visibility:": r["visibility"],
        }
        for prefix, value in fields.items():
            matching = [line for line in lines if line.lower().startswith(prefix.lower())]
            if matching != [f"{prefix} {value}"]:
                findings.append(f"release: reviewer output must bind exactly one {prefix} value")
    except (OSError, ValueError, TypeError) as error:
        findings.append(f"release: cannot verify reviewer file: {error}")
    return failed


def _decide(record: dict, base, findings) -> dict:
    tier = record.get("tier")
    if tier not in (0, 1, 2):
        findings.append("tier must be 0, 1, or 2")
        return {"verdict": BLOCKED, "tier": tier, "findings": findings}

    categories = _categories(record.get("categories"), findings)
    if categories is None:
        return {"verdict": BLOCKED, "tier": tier, "findings": findings}
    owner_hits = sorted(categories)
    if owner_hits:
        findings.append("owner-only categories: " + ", ".join(owner_hits))
    if record.get("reversible") is not True:
        findings.append("action is not marked reversible")
    if tier == 2 or owner_hits or record.get("reversible") is not True:
        return {"verdict": NEEDS_OWNER, "tier": 2, "findings": findings}

    if not _nonempty(record.get("action")):
        findings.append("action missing")
    if tier == 0:
        if not _nonempty(record.get("revert")):
            findings.append("revert path missing")
        return {"verdict": ACT if not findings else BLOCKED, "tier": 0, "findings": findings}

    # Tier 1: every step must be present and green before acting.
    tip = record.get("tip")
    if not (isinstance(tip, str) and SHA.match(tip)):
        findings.append("tip must be a commit SHA (a branch name is not a revision)")
        tip = None
    if not _nonempty(record.get("blast_radius")):
        findings.append("blast_radius missing")
    if not _nonempty(record.get("revert")):
        findings.append("revert path missing")
    _checks_pass(record.get("checks"), "checks", tip, findings)

    review = record.get("review")
    if not isinstance(review, dict):
        findings.append("review missing")
    else:
        if review.get("kind") not in REVIEWER_KINDS:
            findings.append("review.kind must be other-model or fresh-context")
        if review.get("author_is_reviewer") is not False:
            findings.append("review must come from an agent that did not write the change")
        if review.get("saw_author_reasoning") is not False:
            findings.append("reviewer must judge the diff and evidence, not the author's reasoning")
        if tip and review.get("revision") != tip:
            findings.append(f"review covers {review.get('revision')!r}, not the tip {tip}")
        evidence = review.get("evidence")
        if not _nonempty(evidence):
            findings.append("review.evidence missing (path or link to the reviewer's output)")
        elif base is not None:
            path = Path(evidence) if Path(evidence).is_absolute() else base / evidence
            if not path.is_file():
                findings.append(f"review.evidence file not found: {evidence}")
            else:
                text = path.read_text(errors="replace")
                lines = [line.strip() for line in text.splitlines() if line.strip()]
                if not lines or lines[-1] != "PASS":
                    findings.append("reviewer output must end with a line reading PASS")
                named = re.findall(r"reviewed revision:\s*([0-9a-f]{7,40})", text, re.I)
                if not named or not tip or any(not (n.startswith(tip) or tip.startswith(n)) for n in named):
                    findings.append(f"reviewer output must say 'Reviewed revision: {tip}' and name no other revision")
                stated = len(re.findall(r"^\s*(?:verified )?finding:", text, re.I | re.M))
                if stated > len(review.get("findings") or []):
                    findings.append(f"reviewer output states {stated} findings but the record disposes of "
                                    f"{len(review.get('findings') or [])}")
        if review.get("verdict") != "PASS":
            findings.append(f"review.verdict is {review.get('verdict')!r}; only PASS lets you act")
        if not isinstance(review.get("findings"), list):
            findings.append("review.findings must be a list (empty when the reviewer found nothing)")
        for i, item in enumerate(review.get("findings") or []):
            disposition = (item or {}).get("disposition")
            if disposition not in FINDING_OK:
                findings.append(f"review.findings[{i}] is {disposition!r}; unresolved findings block")
            elif disposition in {"fixed", "rejected"} and not _nonempty((item or {}).get("evidence")):
                findings.append(f"review.findings[{i}] is {disposition} without evidence")

    return {"verdict": ACT if not findings else BLOCKED, "tier": 1, "findings": findings}


def _after(record, verdict, tier, findings):
    """Apply the post-action check when one is recorded."""
    post = record.get("post_verify")
    if post is not None:  # the action already happened, so a failure means revert
        post_findings: list[str] = []
        if not _checks_pass(post if isinstance(post, list) else [post], "post_verify", None, post_findings):
            findings.extend(post_findings)
            return {"verdict": REVERT, "tier": tier, "findings": findings}
    return {"verdict": verdict, "tier": tier, "findings": findings}


def _cell(value) -> str:
    text = re.sub(r"[\t\r\n]+", " ", str(value)).strip()
    return "'" + text if text[:1] in {"=", "+", "-", "@"} else text


def log_row(path: Path, record: dict, result: dict) -> None:
    """Append one decision-trail row (show-me-your-work TSV columns)."""
    header = "ts\tphase\tdecision\twhy\tevidence\tresult\n"
    new = not path.exists() or path.stat().st_size == 0
    ts = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    why = "; ".join(result["findings"]) or f"tier {result['tier']} gate passed"
    evidence = record.get("evidence") or (record.get("review") or {}).get("evidence") or ""
    row = [ts, "gate", record.get("action", ""), why, evidence, result["verdict"]]
    with path.open("a", encoding="utf-8") as handle:
        if new:
            handle.write(header)
        handle.write("\t".join(_cell(c) for c in row) + "\n")


def _no_duplicates(pairs):
    keys = [key for key, _ in pairs]
    duplicates = sorted({key for key in keys if keys.count(key) > 1})
    if duplicates:
        raise ValueError("duplicate fields: " + ", ".join(duplicates))
    return dict(pairs)


def _run(command, cwd) -> int:
    return subprocess.run(command, shell=True, cwd=cwd, capture_output=True, text=True).returncode


def _rerun(record, result, cwd) -> None:
    """Rerun post_verify (revert on failure) and, before acting, the checks on the tip."""
    post = record.get("post_verify")
    for i, item in enumerate(post if isinstance(post, list) else ([post] if post else [])):
        code = _run(item.get("command", ""), cwd)
        if code != 0:
            result["findings"].append(f"rerun post_verify[{i}] exited {code}")
            result["verdict"] = REVERT
    if result["verdict"] != ACT or record.get("tier") != 1 or post:
        return  # after acting, the tip is no longer checked out; post_verify covers it
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=cwd, capture_output=True, text=True)
    if head.returncode != 0 or not head.stdout.strip().startswith(str(record.get("tip"))):
        result["findings"].append(f"--cwd is not checked out at the tip {record.get('tip')}")
        result["verdict"] = BLOCKED
        return
    dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"],
                           cwd=cwd, capture_output=True, text=True)
    if dirty.returncode != 0 or dirty.stdout.strip():
        result["findings"].append("--cwd has modified tracked files; rerun on a clean checkout of the tip")
        result["verdict"] = BLOCKED
        return
    for i, item in enumerate(record.get("checks") or []):
        code = _run(item["command"], cwd)
        if code != 0:
            result["findings"].append(f"rerun checks[{i}] exited {code}: {item['command']}")
            result["verdict"] = BLOCKED


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("record", type=Path, help="gate record JSON")
    parser.add_argument("--release", action="store_true", help="require bounded release evidence")
    parser.add_argument("--log", type=Path, help="append a row to this decisions TSV")
    parser.add_argument("--rerun", action="store_true",
                        help="rerun each recorded check command in --cwd and require exit 0")
    parser.add_argument("--cwd", type=Path, default=Path.cwd(), help="folder for --rerun")
    args = parser.parse_args(argv)
    try:
        record = json.loads(args.record.read_text(), object_pairs_hook=_no_duplicates)
    except (OSError, ValueError) as error:
        print(f"blocked: cannot read record: {error}")
        return EXIT[BLOCKED]
    result = check(record, base=args.record.resolve().parent, release_required=args.release)
    if args.rerun:
        if args.release or (isinstance(record, dict) and "release" in record):
            print("blocked: release mode records existing evidence; --rerun is not supported")
            return EXIT[BLOCKED]
        _rerun(record, result, args.cwd)
    if args.log:
        log_row(args.log, record, result)
    print(f"{result['verdict']} (tier {result['tier']})")
    for finding in result["findings"]:
        print(f"- {finding}")
    return EXIT[result["verdict"]]


if __name__ == "__main__":
    sys.exit(main())
