#!/usr/bin/env python3
"""Check whether repo memory exists and appears fresh."""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

from repo_memory_lib import DEFAULT_STATE, run_git, state_path


def field(text: str, name: str) -> str:
    match = re.search(rf"^- {re.escape(name)}:\s*(.+)$", text, flags=re.MULTILINE)
    return match.group(1).strip() if match else ""


def dirty_fingerprint(status: str) -> str:
    lines = sorted(line for line in status.splitlines() if line)
    if not lines:
        return "clean"
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()[:16]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="Repository or directory root")
    parser.add_argument("--state", default=DEFAULT_STATE, help="State file path")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    try:
        state = state_path(root, args.state)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if not state.exists():
        print(f"missing: {state}")
        return 2

    text = state.read_text(encoding="utf-8", errors="replace")
    recorded_head = field(text, "Git head")
    recorded_branch = field(text, "Git branch")
    recorded_dirty = field(text, "Dirty fingerprint")
    current_head = run_git(root, ["rev-parse", "--short", "HEAD"]) or "not a git repo or no commits"
    current_branch = run_git(root, ["branch", "--show-current"]) or "unknown"
    status = run_git(root, ["status", "--short"]) or ""
    current_dirty = dirty_fingerprint(status)

    stale_reasons: list[str] = []
    drift_reasons: list[str] = []
    if not recorded_head:
        stale_reasons.append("missing Git head metadata")
    elif recorded_head != current_head:
        stale_reasons.append(f"git head changed: {recorded_head} -> {current_head}")
    if recorded_branch and recorded_branch != current_branch:
        stale_reasons.append(f"git branch changed: {recorded_branch} -> {current_branch}")
    if not recorded_dirty:
        stale_reasons.append("missing dirty fingerprint metadata")
    elif recorded_dirty != current_dirty:
        drift_reasons.append("working tree changes differ from recorded state")

    # stale: structural divergence (head/branch/missing metadata) — refresh required
    # drifted: working-tree-only changes — memory still useful as a map, refresh when convenient
    # clean: nothing changed
    if stale_reasons:
        print("stale")
        for reason in stale_reasons + drift_reasons:
            print(f"- {reason}")
        return 1
    if drift_reasons:
        print("drifted")
        for reason in drift_reasons:
            print(f"- {reason}")
        return 0

    print("clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
