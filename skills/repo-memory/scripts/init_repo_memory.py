#!/usr/bin/env python3
"""Create and populate a repo-local memory file in one step."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

from refresh_repo_memory import render
from repo_memory_lib import DEFAULT_STATE, state_path

SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATE = SKILL_DIR / "assets" / "templates" / "repo-state.md.template"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="Repository or directory root")
    parser.add_argument("--state", default=DEFAULT_STATE, help="State file path, relative to root unless absolute")
    parser.add_argument("--force", action="store_true", help="Overwrite existing state file")
    parser.add_argument("--no-refresh", action="store_true", help="Only copy template; skip first refresh")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"error: root is not a directory: {root}", file=sys.stderr)
        return 2
    if not TEMPLATE.exists():
        print(f"error: template missing: {TEMPLATE}", file=sys.stderr)
        return 3

    try:
        state = state_path(root, args.state)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if state.exists() and not args.force:
        print(f"exists: {state}")
        print("use --force to overwrite, or run refresh_repo_memory.py to update in place")
        return 0

    state.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(TEMPLATE, state)
    print(f"created: {state}")

    if args.no_refresh:
        return 0

    old_text = state.read_text(encoding="utf-8", errors="replace")
    new_text, truncated = render(root, state, old_text)
    state.write_text(new_text, encoding="utf-8")
    print(f"refreshed: {state}")
    if truncated:
        print("warning: file scan reached cap; directory map is partial", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
