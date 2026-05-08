#!/usr/bin/env python3
"""Archive and trim oversized repo memory files."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

from repo_memory_lib import DEFAULT_STATE, archive_stamp, state_path


def trim_section(lines: list[str], max_lines: int) -> list[str]:
    if len(lines) <= max_lines:
        return lines
    omitted = len(lines) - max_lines
    return lines[:max_lines] + [f"- Compacted: omitted {omitted} older lines. See archive for full prior state."]


def compact(text: str, max_section_lines: int) -> str:
    output: list[str] = []
    section: list[str] = []

    def flush() -> None:
        if not section:
            return
        if section[0].startswith("## Manual Notes") or section[0].startswith("## Current Work"):
            output.extend(trim_section(section, max_section_lines))
        else:
            output.extend(section)

    for line in text.splitlines():
        if line.startswith("## ") and section:
            flush()
            section = [line]
        else:
            section.append(line)
    flush()
    return "\n".join(output).rstrip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="Repository or directory root")
    parser.add_argument("--state", default=DEFAULT_STATE, help="State file path")
    parser.add_argument("--max-lines", type=int, default=300, help="Compact only when file exceeds this many lines")
    parser.add_argument("--max-section-lines", type=int, default=80, help="Max lines retained in large manual sections")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    try:
        state = state_path(root, args.state)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if not state.exists():
        print(f"missing: {state}", file=sys.stderr)
        return 2

    text = state.read_text(encoding="utf-8", errors="replace")
    line_count = len(text.splitlines())
    if line_count <= args.max_lines:
        print(f"no compaction needed: {line_count} lines")
        return 0

    archive_dir = state.parent / "archive"
    archive_dir.mkdir(parents=True, exist_ok=True)
    archive = archive_dir / f"{state.stem}-{archive_stamp()}.md"
    shutil.copyfile(state, archive)
    state.write_text(compact(text, args.max_section_lines), encoding="utf-8")
    print(f"archived: {archive}")
    print(f"compacted: {state}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
