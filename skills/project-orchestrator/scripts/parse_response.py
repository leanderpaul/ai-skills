#!/usr/bin/env python3
"""
parse_response.py — parse a sub-agent response into the canonical 5 sections.

Reads from stdin or --file. Writes JSON to stdout. Optionally writes the
extracted diff to a file (default /tmp/last_diff.patch).

Exit code:
    0 — response parsed and is valid (all required sections present, diff is fenced)
    1 — response is malformed (missing sections, no fenced diff, etc.)
    2 — usage / IO error

Examples:
    python parse_response.py --file response.md
    cat response.md | python parse_response.py --diff-out /tmp/task-007.patch

Output JSON shape:
{
  "summary": str,
  "files_changed": [str, ...],
  "diff": str,                # raw unified diff text (no fence)
  "state_update": [str, ...], # bullet contents, leading "- " stripped
  "next_task": str,
  "valid": bool,
  "warnings": [str, ...]
}
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Optional

REQUIRED_SECTIONS = ["Summary", "Files changed", "Diff", "State update", "Next task"]
HEADING_RE = re.compile(r"^##\s+(.+?)\s*$", re.MULTILINE)
FENCED_DIFF_RE = re.compile(r"```(?:diff)?\s*\n(.*?)\n```", re.DOTALL)
BULLET_RE = re.compile(r"^[-*]\s+(.+?)\s*$", re.MULTILINE)


def split_sections(text: str) -> tuple[dict[str, str], list[str], list[str]]:
    """Return (sections_by_name, ordered_section_names, warnings)."""
    matches = list(HEADING_RE.finditer(text))
    sections: dict[str, str] = {}
    order: list[str] = []
    warnings: list[str] = []

    if not matches:
        return sections, order, ["No section headings found"]

    for i, m in enumerate(matches):
        name = m.group(1).strip()
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[start:end].strip()
        if name in sections:
            warnings.append(f"Duplicate section heading: '{name}' (later occurrence wins)")
        sections[name] = body
        order.append(name)

    return sections, order, warnings


def extract_files_changed(body: str) -> list[str]:
    files: list[str] = []
    for m in BULLET_RE.finditer(body):
        path = m.group(1).strip().strip("`").strip()
        if path:
            files.append(path)
    return files


def extract_diff(body: str) -> tuple[str, list[str]]:
    """Return (diff_text, warnings). Empty diff_text means no fence found."""
    warnings: list[str] = []
    fences = list(FENCED_DIFF_RE.finditer(body))
    if not fences:
        # try a more permissive search — any fenced block at all
        any_fence = re.search(r"```\s*\n?(.*?)\n```", body, re.DOTALL)
        if any_fence:
            warnings.append("Diff section: fenced block had no 'diff' language tag (extracted anyway)")
            return any_fence.group(1).strip(), warnings
        # check whether the body appears to be a raw diff without fences
        if body.lstrip().startswith(("---", "diff --git", "+++")):
            warnings.append("Diff section: not fenced; extracted raw content")
            return body.strip(), warnings
        return "", ["Diff section: expected ```diff fenced block, found none"]
    if len(fences) > 1:
        warnings.append(f"Diff section: {len(fences)} fenced blocks found; using the first")
    diff_text = fences[0].group(1).strip()
    # check for prose before the fence
    if body[: fences[0].start()].strip():
        warnings.append("Section 'Diff' contains non-diff text before fenced block (extracted anyway)")
    return diff_text, warnings


def extract_state_bullets(body: str) -> list[str]:
    bullets: list[str] = []
    for m in BULLET_RE.finditer(body):
        bullet = m.group(1).strip()
        if bullet:
            bullets.append(bullet)
    return bullets


def parse_response(text: str) -> dict:
    sections, order, warnings = split_sections(text)
    valid = True

    # check required sections
    missing = [s for s in REQUIRED_SECTIONS if s not in sections]
    for m in missing:
        warnings.append(f"Missing required section: '{m}'")
        valid = False

    # check ordering — informational only, doesn't invalidate
    found_in_order = [s for s in order if s in REQUIRED_SECTIONS]
    expected_present = [s for s in REQUIRED_SECTIONS if s in sections]
    if found_in_order != expected_present:
        warnings.append(
            f"Sections out of order: expected {expected_present}, got {found_in_order}"
        )

    summary = sections.get("Summary", "").strip()
    files_changed = extract_files_changed(sections.get("Files changed", ""))
    diff_text, diff_warnings = extract_diff(sections.get("Diff", ""))
    warnings.extend(diff_warnings)
    if "Diff" in sections and not diff_text:
        valid = False
    state_update = extract_state_bullets(sections.get("State update", ""))
    if "State update" in sections and not state_update:
        warnings.append("State update section has no bullets")
    next_task = sections.get("Next task", "").strip()

    return {
        "summary": summary,
        "files_changed": files_changed,
        "diff": diff_text,
        "state_update": state_update,
        "next_task": next_task,
        "valid": valid,
        "warnings": warnings,
    }


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--file", help="Read response from file instead of stdin")
    p.add_argument(
        "--diff-out",
        default="/tmp/last_diff.patch",
        help="Write the extracted diff to this path (default /tmp/last_diff.patch). "
        "Use '-' to skip writing.",
    )
    args = p.parse_args()

    if args.file:
        try:
            text = Path(args.file).read_text(encoding="utf-8")
        except OSError as e:
            print(f"error: cannot read {args.file}: {e}", file=sys.stderr)
            return 2
    else:
        text = sys.stdin.read()

    if not text.strip():
        print(json.dumps({"valid": False, "warnings": ["Empty response"]}))
        return 1

    parsed = parse_response(text)

    if args.diff_out != "-" and parsed["diff"]:
        try:
            Path(args.diff_out).write_text(parsed["diff"] + "\n", encoding="utf-8")
        except OSError as e:
            parsed["warnings"].append(f"Could not write diff to {args.diff_out}: {e}")

    print(json.dumps(parsed, indent=2))
    return 0 if parsed["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
