#!/usr/bin/env python3
"""Append and validate PR/CI issue learning entries.

Usage:
  uv run python scripts/engineering/pr_issue_learning.py validate
  uv run python scripts/engineering/pr_issue_learning.py next-id
  uv run python scripts/engineering/pr_issue_learning.py append --category ... --symptom ...
  uv run python scripts/engineering/pr_issue_learning.py check-pr-reminder [--base origin/main]
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
DATASET_PATH = REPO_ROOT / "docs/engineering/pr_issue_learning_dataset.json"
ID_PATTERN = re.compile(r"^PR-LRN-(\d{4}-\d{2})-(\d{3})$")

REQUIRED_ENTRY_FIELDS = (
    "id",
    "date",
    "category",
    "subsystem",
    "symptom",
    "root_cause",
    "fix_pattern",
    "fix_type",
    "files_touched",
    "commit_refs",
    "severity_if_unfixed",
    "false_positive",
    "auto_fix_candidate",
    "auto_fix_confidence",
    "tags",
)

CI_FIX_PATH_PREFIXES = (
    ".github/workflows/",
    "scripts/ci/",
    ".venrukignore",
    "src/venruk/core/ignore.py",
    "ruff.toml",
)

CI_FIX_PATH_GLOBS = (
    "tests/benchmark/scanner/",
    "tests/architecture/",
)


def load_dataset() -> dict[str, Any]:
    with DATASET_PATH.open(encoding="utf-8") as handle:
        return json.load(handle)


def save_dataset(data: dict[str, Any]) -> None:
    data["last_updated"] = date.today().isoformat()
    with DATASET_PATH.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)
        handle.write("\n")


def next_entry_id(data: dict[str, Any], *, on_date: date | None = None) -> str:
    today = (on_date or date.today()).isoformat()[:7]  # YYYY-MM
    prefix = f"PR-LRN-{today}-"
    max_seq = 0
    for entry in data.get("entries", []):
        entry_id = entry.get("id", "")
        match = ID_PATTERN.match(entry_id)
        if match and match.group(1) == today:
            max_seq = max(max_seq, int(match.group(2)))
    return f"{prefix}{max_seq + 1:03d}"


def validate_dataset(data: dict[str, Any] | None = None) -> list[str]:
    errors: list[str] = []
    data = data if data is not None else load_dataset()

    if data.get("schema") != "venruk-pr-issue-learning/1.0":
        errors.append("schema must be venruk-pr-issue-learning/1.0")

    taxonomy = data.get("taxonomy", {})
    categories = set(taxonomy.get("categories", []))
    fix_types = set(taxonomy.get("fix_types", []))

    seen_ids: set[str] = set()
    for index, entry in enumerate(data.get("entries", [])):
        label = f"entries[{index}]"
        for field in REQUIRED_ENTRY_FIELDS:
            if field not in entry:
                errors.append(f"{label}: missing required field '{field}'")

        entry_id = entry.get("id", "")
        if entry_id in seen_ids:
            errors.append(f"duplicate id: {entry_id}")
        seen_ids.add(entry_id)

        if not ID_PATTERN.match(entry_id):
            errors.append(f"{label}: invalid id format '{entry_id}'")

        if entry.get("category") not in categories:
            errors.append(f"{label}: unknown category '{entry.get('category')}'")

        if entry.get("fix_type") not in fix_types:
            errors.append(f"{label}: unknown fix_type '{entry.get('fix_type')}'")

        confidence = entry.get("auto_fix_confidence")
        if confidence is not None and not (0 <= float(confidence) <= 1):
            errors.append(f"{label}: auto_fix_confidence must be 0–1")

    playbook = data.get("auto_fix_playbook_summary", [])
    for index, row in enumerate(playbook):
        if not isinstance(row, dict) or "if" not in row or "then" not in row:
            errors.append(f"auto_fix_playbook_summary[{index}]: needs 'if' and 'then'")

    return errors


def _git_diff_names(base: str) -> list[str]:
    result = subprocess.run(
        ["git", "diff", "--name-only", f"{base}...HEAD"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        result = subprocess.run(
            ["git", "diff", "--name-only", base],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def _looks_like_ci_fix(paths: list[str]) -> bool:
    for path in paths:
        if any(path.startswith(prefix) for prefix in CI_FIX_PATH_PREFIXES):
            return True
        if any(prefix in path for prefix in CI_FIX_PATH_GLOBS):
            return True
    return False


def check_pr_reminder(base: str) -> int:
    paths = _git_diff_names(base)
    if not paths:
        return 0

    dataset_changed = "docs/engineering/pr_issue_learning_dataset.json" in paths
    registry_changed = "docs/engineering/PR_ISSUE_LEARNING_REGISTRY.md" in paths

    if not _looks_like_ci_fix(paths):
        return 0

    if dataset_changed:
        errors = validate_dataset()
        if errors:
            print("pr_issue_learning_dataset.json validation failed:", file=sys.stderr)
            for error in errors:
                print(f"  - {error}", file=sys.stderr)
            return 1
        return 0

    print(
        "PR/CI fix paths changed but docs/engineering/pr_issue_learning_dataset.json "
        "was not updated.\n"
        "Append a learning entry before merge:\n"
        "  uv run python scripts/engineering/pr_issue_learning.py append ...\n"
        "See docs/engineering/PR_ISSUE_LEARNING_REGISTRY.md",
        file=sys.stderr,
    )
    if registry_changed:
        print(
            "(Registry markdown changed without dataset update — add the JSON entry too.)",
            file=sys.stderr,
        )
    return 1


def _parse_optional_json(value: str | None) -> dict[str, Any]:
    if not value:
        return {}
    return json.loads(value)


def append_entry(args: argparse.Namespace) -> int:
    if args.from_json:
        payload = json.loads(Path(args.from_json).read_text(encoding="utf-8"))
    else:
        payload = _parse_optional_json(args.extra_json)
        for key, value in (
            ("category", args.category),
            ("subsystem", args.subsystem),
            ("symptom", args.symptom),
            ("root_cause", args.root_cause),
            ("fix_pattern", args.fix_pattern),
            ("fix_type", args.fix_type),
            ("severity_if_unfixed", args.severity),
        ):
            if value:
                payload[key] = value

        if args.files_touched:
            payload["files_touched"] = args.files_touched
        if args.commit_refs:
            payload["commit_refs"] = args.commit_refs
        if args.rule_ids:
            payload["rule_ids"] = args.rule_ids
        if args.tags:
            payload["tags"] = args.tags
        if args.prediction_features:
            payload["prediction_features"] = _parse_optional_json(args.prediction_features)

        if args.false_positive:
            payload["false_positive"] = True
        elif "false_positive" not in payload:
            payload["false_positive"] = False

        if args.auto_fix_candidate:
            payload["auto_fix_candidate"] = True
        elif "auto_fix_candidate" not in payload:
            payload["auto_fix_candidate"] = False

        if args.auto_fix_confidence is not None:
            payload["auto_fix_confidence"] = args.auto_fix_confidence
        elif "auto_fix_confidence" not in payload:
            payload["auto_fix_confidence"] = 0.5

    required = (
        "category",
        "subsystem",
        "symptom",
        "root_cause",
        "fix_pattern",
        "fix_type",
        "files_touched",
    )
    missing = [field for field in required if not payload.get(field)]
    if missing:
        print(f"Missing required fields: {', '.join(missing)}", file=sys.stderr)
        return 1

    data = load_dataset()
    entry_date = payload.get("date") or date.today().isoformat()
    entry_id = payload.get("id") or next_entry_id(
        data, on_date=date.fromisoformat(entry_date)
    )

    entry: dict[str, Any] = {
        "id": entry_id,
        "date": entry_date,
        "category": payload["category"],
        "subsystem": payload["subsystem"],
        "symptom": payload["symptom"],
        "root_cause": payload["root_cause"],
        "fix_pattern": payload["fix_pattern"],
        "fix_type": payload["fix_type"],
        "files_touched": list(payload["files_touched"]),
        "commit_refs": list(payload.get("commit_refs") or []),
        "severity_if_unfixed": payload.get("severity_if_unfixed", "medium"),
        "false_positive": bool(payload.get("false_positive", False)),
        "auto_fix_candidate": bool(payload.get("auto_fix_candidate", False)),
        "auto_fix_confidence": float(payload.get("auto_fix_confidence", 0.5)),
        "tags": list(payload.get("tags") or []),
    }

    optional_keys = ("rule_ids", "prediction_features", "outcome")
    for key in optional_keys:
        if key in payload:
            entry[key] = payload[key]

    data.setdefault("entries", []).append(entry)

    if args.playbook_if and args.playbook_then:
        data.setdefault("auto_fix_playbook_summary", []).append(
            {"if": args.playbook_if, "then": args.playbook_then}
        )

    errors = validate_dataset(data)
    if errors:
        print("Validation failed after append:", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 1

    save_dataset(data)
    print(f"Appended {entry_id} to {DATASET_PATH.relative_to(REPO_ROOT)}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("validate", help="Validate dataset JSON schema and entries")
    sub.add_parser("next-id", help="Print next PR-LRN id for today")

    append = sub.add_parser("append", help="Append one learning entry")
    append.add_argument("--from-json", help="Full/partial entry JSON file")
    append.add_argument("--extra-json", help="Inline JSON object merged into entry")
    append.add_argument("--category")
    append.add_argument("--subsystem")
    append.add_argument("--symptom")
    append.add_argument("--root-cause")
    append.add_argument("--fix-pattern")
    append.add_argument("--fix-type")
    append.add_argument("--severity", default="medium")
    append.add_argument("--files-touched", nargs="+")
    append.add_argument("--commit-refs", nargs="+")
    append.add_argument("--rule-ids", nargs="+")
    append.add_argument("--tags", nargs="+")
    append.add_argument("--prediction-features", help="JSON object")
    append.add_argument("--false-positive", action="store_true")
    append.add_argument("--auto-fix-candidate", action="store_true")
    append.add_argument("--auto-fix-confidence", type=float)
    append.add_argument("--playbook-if", help="Optional auto_fix_playbook_summary 'if'")
    append.add_argument("--playbook-then", help="Optional auto_fix_playbook_summary 'then'")

    reminder = sub.add_parser(
        "check-pr-reminder",
        help="Fail if CI-fix paths changed without dataset update (PR gate)",
    )
    reminder.add_argument(
        "--base",
        default="origin/main",
        help="Git base ref for diff (default: origin/main)",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "validate":
        errors = validate_dataset()
        if errors:
            for error in errors:
                print(error, file=sys.stderr)
            return 1
        print(f"OK: {DATASET_PATH.relative_to(REPO_ROOT)}")
        return 0

    if args.command == "next-id":
        print(next_entry_id(load_dataset()))
        return 0

    if args.command == "check-pr-reminder":
        return check_pr_reminder(args.base)

    if args.command == "append":
        return append_entry(args)

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
