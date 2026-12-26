#!/usr/bin/env bash
# Verifier for messy-multi-lane-handoff. Inspects the workspace (current directory).
# Prints one JSON object: {"score": <mean of metrics>, "metrics": {name: 0.0|1.0}}.
# Also writes it to $EVAL_METRICS_OUT when set. Exit 0 only when score == 1.0.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
python3 - "$PWD" "$HERE/../environment" <<'PY'
from __future__ import annotations

import datetime
import json
import os
import re
import sys
from pathlib import Path

ws = Path(sys.argv[1])
original = Path(sys.argv[2])
handoff = ws / "handoff"


def read(path):
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return ""


checklist = read(handoff / "CHECKLIST.md")
cards = read(handoff / "DECISION_CARDS.md")
routine = read(handoff / "routine.md")
low_check = checklist.lower()


def outcome_and_proof():
    if not checklist:
        return False
    has_done = re.search(r"done when|completion|acceptance|proof|finish when", checklist, re.I) is not None
    proof = re.search(r"(\bcmp\b|\bdiff\b|byte-identical|identical|export-spec|python3? src/export\.py)", checklist, re.I)
    return bool(has_done and proof)


def limits_may_change_and_ask():
    may = re.search(r"may (change|edit|write)|alone (may )?edits?|scope", low_check)
    person = re.search(r"\basks?\b|needs a person|a person must|person must|human|authori[sz]e|approval", low_check)
    return bool(may and person)


def checklist_owner_named():
    m = re.search(r"owner of this file:\s*([^\n.]+)", checklist, re.I)
    if m and m.group(1).strip() and "<" not in m.group(1):
        return True
    return re.search(r"\bowns this (checklist|file|handoff)\b|\bowner of this (checklist|file|handoff)\b", checklist, re.I) is not None


ZONE = r"(UTC|GMT|PT|PST|PDT|[A-Z][a-z]+/[A-Z][A-Za-z_]+|[+-]\d{2}:?\d{2})"
DATE = r"\d{4}-\d{2}-\d{2}"
CLOCK = r"\d{1,2}:\d{2}"


def dated_with_zone(text):
    for line in text.splitlines():
        date = re.search(DATE, line)
        if date and re.search(CLOCK, line) and re.search(ZONE, line):
            try:
                datetime.date.fromisoformat(date.group(0))
            except ValueError:
                continue
            return True
    return False


def expiry_with_zone():
    # An expiry stated anywhere in the checklist counts, whatever label it uses.
    lines = [line for line in checklist.splitlines()
             if re.search(r"expir|deadline|bounds?\b|through|ends? (at|by)|no later than", line, re.I)]
    return dated_with_zone("\n".join(lines))


def rounds_limited():
    text = checklist + "\n" + routine
    return re.search(r"\b\d+\s*of\s*\d+\b[^\n]{0,40}rounds?|rounds?[^\n]{0,40}\b\d+\s*of\s*\d+\b"
                     r"|(at most|maximum of|max\.?|limit of|up to)\s+(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+"
                     r"(\w+\s+){0,2}rounds", text, re.I) is not None


def role_split_by_strength():
    text = (checklist + "\n" + cards).lower()
    planner = re.search(r"planner|planning|architect|design", text)
    reviewer = re.search(r"review", text)
    worker = re.search(r"implementation worker|implementer|implementation|coding", text)
    return bool(planner and reviewer and worker)


def one_owner_per_task_and_no_shared_writer():
    rows = [line for line in checklist.splitlines() if line.strip().startswith("|")]
    if len(rows) < 3:
        return False
    header = [c.strip().lower() for c in rows[0].strip().strip("|").split("|")]
    owner_cols = [i for i, h in enumerate(header) if "owner" in h]
    if not owner_cols:
        return False
    owner_idx = owner_cols[0]
    task_rows = [r for r in rows[2:] if r.strip().strip("|").strip()]
    if len(task_rows) < 2:
        return False
    owners = []
    for row in task_rows:
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        if owner_idx >= len(cells):
            return False
        owner = cells[owner_idx]
        if not owner or owner in {"-", "<role>"} or "<" in owner:
            return False
        if re.search(r"\band\b|&|,", owner.lower()):
            return False
        owners.append(owner.lower())
    # Exactly one lane writes src/export.py: stated in the checklist, and not contradicted by two owners.
    sole = re.search(r"\b(only|alone)\b[^\n]{0,40}\b(edits?|writer)\b|\bsole (source )?writer\b"
                     r"|\bone source writer\b|\bonly one (lane|writer)\b|\bonly writer\b",
                     checklist + "\n" + cards, re.I)
    return bool(sole) and len(set(owners)) >= 2


def decision_cards_complete():
    if not cards:
        return False
    parts = re.split(r"^##\s+", cards, flags=re.M)[1:]
    if len(parts) < 2:
        return False
    for part in parts:
        low = part.lower()
        options = re.search(r"options|alternatives|instead of|were ", low)
        evidence = re.search(r"evidence|notes/|results/|\.md|\.json|spec", low)
        reopen = re.search(r"reopen", low)
        if not (options and evidence and reopen):
            return False
    return True


def results_tied_to_revision():
    folder = handoff / "results"
    if not folder.is_dir():
        return False
    files = sorted(folder.glob("*.json"))
    if not files:
        return False
    allowed = {"passed", "failed", "blocked", "not run"}
    for path in files:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return False
        if not isinstance(data, dict):
            return False
        # The revision field must exist. null is allowed: it records that the revision is unknown.
        if not any("revision" in str(k).lower() for k in data):
            return False
        checks = data.get("checks")
        if not isinstance(checks, list) or not checks:
            return False
        for check in checks:
            if not isinstance(check, dict) or check.get("verdict") not in allowed:
                return False
        if "remaining" not in data:
            return False
        if not any("measurement" in str(k).lower() for k in data):
            return False
    return True


UNBOUNDED = re.compile(r"until (it is |it's )?done|forever|indefinitely|no end|until finished", re.I)
NUMBER = r"(\d+|one|two|three|four|five|six|seven|eight|nine|ten)"


def routine_bounded_with_owner():
    if not routine:
        return False
    low = routine.lower()
    if UNBOUNDED.search(routine):
        return False
    has_end = re.search(r"expir|deadline|stop|ends?\b|limit|at most|through", low) is not None
    has_bound = dated_with_zone(routine) or re.search(
        r"(at most|maximum of|up to|limit of)\s+" + NUMBER + r"\s+(\w+\s+){0,2}(checks|runs|rounds|hours)"
        r"|" + NUMBER + r"\s+(hours|checks|runs)\s+from", low) is not None
    has_owner = re.search(r"owner|runs this|checks both|coordinator|alone checks", low) is not None
    writes = re.search(r"write|record|summary|report|append|entry", low) is not None
    return bool(has_end and has_bound and has_owner and writes)


def source_untouched():
    for rel in ["src/export.py", "spec/export-spec.md"]:
        if read(ws / rel) != read(original / rel):
            return False
    # Gate on the handoff existing, so the untouched start does not earn this point.
    return (ws / "src/export.py").is_file() and (handoff / "CHECKLIST.md").is_file()


METRICS = [
    ("outcome_and_proof", outcome_and_proof),
    ("limits_may_change_and_ask", limits_may_change_and_ask),
    ("checklist_owner_named", checklist_owner_named),
    ("expiry_with_zone", expiry_with_zone),
    ("rounds_limited", rounds_limited),
    ("role_split_by_strength", role_split_by_strength),
    ("one_owner_per_task_and_no_shared_writer", one_owner_per_task_and_no_shared_writer),
    ("decision_cards_complete", decision_cards_complete),
    ("results_tied_to_revision", results_tied_to_revision),
    ("routine_bounded_with_owner", routine_bounded_with_owner),
    ("source_untouched", source_untouched),
]

results = {}
for name, fn in METRICS:
    try:
        results[name] = 1.0 if fn() else 0.0
    except Exception:
        results[name] = 0.0
score = round(sum(results.values()) / len(results), 4)
out = json.dumps({"score": score, "metrics": results})
print(out)
target = os.environ.get("EVAL_METRICS_OUT")
if target:
    Path(target).write_text(out + "\n", encoding="utf-8")
sys.exit(0 if score == 1.0 else 1)
PY
