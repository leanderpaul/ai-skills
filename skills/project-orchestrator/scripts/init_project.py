#!/usr/bin/env python3
"""
init_project.py — bootstrap a project's orchestrator memory.

Creates STATE.md, TASKS.md, ARCHITECTURE.md (if missing) from templates,
and creates the .orchestrator/log/ and .orchestrator/backup/ directories.

Usage:
    python init_project.py --root /path/to/project
    python init_project.py --root . --force   # overwrite existing files

By default the script REFUSES to overwrite existing memory files — that
would clobber real project state. Pass --force only on a truly fresh project.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATE_DIR = SKILL_DIR / "assets" / "templates"

MEMORY_FILES = {
    "ARCHITECTURE.md": "ARCHITECTURE.md.template",
    "TASKS.md": "TASKS.md.template",
    "STATE.md": "STATE.md.template",
}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--root", required=True, help="Project root directory")
    p.add_argument("--force", action="store_true", help="Overwrite existing memory files")
    args = p.parse_args()

    root = Path(args.root).resolve()
    if not root.exists():
        print(f"error: project root does not exist: {root}", file=sys.stderr)
        return 2
    if not root.is_dir():
        print(f"error: project root is not a directory: {root}", file=sys.stderr)
        return 2

    log_dir = root / ".orchestrator" / "log"
    backup_dir = root / ".orchestrator" / "backup"
    log_dir.mkdir(parents=True, exist_ok=True)
    backup_dir.mkdir(parents=True, exist_ok=True)
    print(f"created {log_dir.relative_to(root)}")
    print(f"created {backup_dir.relative_to(root)}")

    skipped: list[str] = []
    created: list[str] = []
    for dest_name, template_name in MEMORY_FILES.items():
        dest = root / dest_name
        template = TEMPLATE_DIR / template_name
        if not template.exists():
            print(f"error: template missing: {template}", file=sys.stderr)
            return 3
        if dest.exists() and not args.force:
            skipped.append(dest_name)
            continue
        shutil.copyfile(template, dest)
        created.append(dest_name)

    if created:
        print("created memory files:")
        for name in created:
            print(f"  - {name}")
    if skipped:
        print("skipped (already exist; use --force to overwrite):")
        for name in skipped:
            print(f"  - {name}")

    print()
    print("Next steps:")
    print("  1. Edit ARCHITECTURE.md to describe the project.")
    print("  2. Decompose work into tasks in TASKS.md.")
    print("  3. Begin the orchestration loop.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
