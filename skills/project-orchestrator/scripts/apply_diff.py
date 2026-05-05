#!/usr/bin/env python3
"""
apply_diff.py — apply a unified diff to a project tree with safety rails.

Steps performed:
  1. Validate the diff parses (basic structural check).
  2. Resolve target files (handle a/foo, b/foo prefixes).
  3. Optionally restrict targets to an allowed list (--allowed-files).
  4. Dry-run via `git apply --check` if available, else `patch --dry-run`.
  5. Backup affected files to .orchestrator/backup/{timestamp}/
  6. Apply.
  7. On failure: restore from backup and exit non-zero.

Usage:
    python apply_diff.py --diff /tmp/last_diff.patch --root .
    python apply_diff.py --diff diff.patch --root . --allowed-files src/cli.ts,src/commands/index.ts
    python apply_diff.py --diff diff.patch --root . --strip-prefix 1

Exit code:
    0 — applied successfully
    1 — apply failed (filesystem restored to pre-apply state)
    2 — usage error
    3 — diff touches files outside --allowed-files
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

DIFF_FILE_HEADER_RE = re.compile(r"^(?:---|\+\+\+)\s+([^\t\n]+)", re.MULTILINE)
GIT_DIFF_HEADER_RE = re.compile(r"^diff --git\s+a/(\S+)\s+b/(\S+)", re.MULTILINE)


def have(cmd: str) -> bool:
    return shutil.which(cmd) is not None


def normalize_path(raw: str, strip_prefix: int) -> str:
    """Strip 'a/' or 'b/' prefixes per --strip-prefix (mimics `patch -p<N>`)."""
    parts = raw.split("/")
    if strip_prefix and len(parts) > strip_prefix:
        parts = parts[strip_prefix:]
    p = "/".join(parts)
    return p.strip()


def extract_target_files(diff_text: str, strip_prefix: int) -> set[str]:
    files: set[str] = set()
    # Prefer 'diff --git a/foo b/foo' headers when present.
    # The regex captures groups *without* the a/ b/ prefix, so don't strip again.
    for m in GIT_DIFF_HEADER_RE.finditer(diff_text):
        files.add(m.group(2).strip())
    # Fall back to ---/+++ headers, which include the a/ b/ prefix
    # and need strip_prefix applied.
    if not files:
        for m in DIFF_FILE_HEADER_RE.finditer(diff_text):
            path = m.group(1).strip()
            if path == "/dev/null":
                continue
            files.add(normalize_path(path, strip_prefix))
    return {f for f in files if f}


def run_quiet(cmd: list[str], cwd: Path, stdin: bytes | None = None) -> tuple[int, str, str]:
    proc = subprocess.run(
        cmd,
        cwd=cwd,
        input=stdin,
        capture_output=True,
    )
    return proc.returncode, proc.stdout.decode("utf-8", errors="replace"), proc.stderr.decode("utf-8", errors="replace")


def dry_run(diff_path: Path, root: Path, strip_prefix: int) -> tuple[bool, str]:
    diff_bytes = diff_path.read_bytes()
    if have("git"):
        # `git apply --check` works even outside a git repo
        rc, out, err = run_quiet(
            ["git", "apply", "--check", f"-p{strip_prefix}", "-"],
            cwd=root,
            stdin=diff_bytes,
        )
        if rc == 0:
            return True, ""
        return False, (err or out).strip()
    if have("patch"):
        rc, out, err = run_quiet(
            ["patch", f"-p{strip_prefix}", "--dry-run", "--forward"],
            cwd=root,
            stdin=diff_bytes,
        )
        if rc == 0:
            return True, ""
        return False, (err or out).strip()
    return False, "neither 'git' nor 'patch' is available"


def apply(diff_path: Path, root: Path, strip_prefix: int) -> tuple[bool, str]:
    diff_bytes = diff_path.read_bytes()
    if have("git"):
        rc, out, err = run_quiet(
            ["git", "apply", f"-p{strip_prefix}", "-"],
            cwd=root,
            stdin=diff_bytes,
        )
        if rc == 0:
            return True, ""
        return False, (err or out).strip()
    if have("patch"):
        rc, out, err = run_quiet(
            ["patch", f"-p{strip_prefix}", "--forward"],
            cwd=root,
            stdin=diff_bytes,
        )
        if rc == 0:
            return True, ""
        return False, (err or out).strip()
    return False, "neither 'git' nor 'patch' is available"


def backup_files(files: set[str], root: Path) -> Path:
    ts = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_root = root / ".orchestrator" / "backup" / ts
    backup_root.mkdir(parents=True, exist_ok=True)
    for rel in files:
        src = root / rel
        if not src.exists():
            # tracking absent files (so restoration can re-delete created files)
            marker = backup_root / (rel + ".__absent__")
            marker.parent.mkdir(parents=True, exist_ok=True)
            marker.write_text("", encoding="utf-8")
            continue
        dst = backup_root / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    return backup_root


def restore_from_backup(backup_root: Path, files: set[str], root: Path) -> None:
    for rel in files:
        absent_marker = backup_root / (rel + ".__absent__")
        backup_file = backup_root / rel
        target = root / rel
        if absent_marker.exists():
            # File was created by the diff; remove it on rollback
            try:
                target.unlink()
            except FileNotFoundError:
                pass
        elif backup_file.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(backup_file, target)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--diff", required=True, help="Path to the unified diff file")
    p.add_argument("--root", required=True, help="Project root")
    p.add_argument(
        "--allowed-files",
        default="",
        help="Comma-separated paths the diff is allowed to touch. "
        "If set, abort if the diff touches anything outside this set.",
    )
    p.add_argument(
        "--strip-prefix",
        type=int,
        default=1,
        help="Path component strip count (-p<N>). Default 1 (handles a/foo b/foo).",
    )
    p.add_argument(
        "--dry-run",
        action="store_true",
        help="Only validate; don't apply or back up.",
    )
    args = p.parse_args()

    diff_path = Path(args.diff).resolve()
    root = Path(args.root).resolve()

    if not diff_path.is_file():
        print(f"error: diff file not found: {diff_path}", file=sys.stderr)
        return 2
    if not root.is_dir():
        print(f"error: root not a directory: {root}", file=sys.stderr)
        return 2

    diff_text = diff_path.read_text(encoding="utf-8")
    if not diff_text.strip():
        print("error: diff is empty", file=sys.stderr)
        return 2

    targets = extract_target_files(diff_text, args.strip_prefix)
    if not targets:
        print("error: could not extract any target files from the diff", file=sys.stderr)
        return 2

    if args.allowed_files:
        allowed = {f.strip() for f in args.allowed_files.split(",") if f.strip()}
        out_of_set = targets - allowed
        if out_of_set:
            print(
                "error: diff touches files outside --allowed-files:",
                file=sys.stderr,
            )
            for f in sorted(out_of_set):
                print(f"  - {f}", file=sys.stderr)
            print(f"  allowed: {sorted(allowed)}", file=sys.stderr)
            return 3

    print(f"target files ({len(targets)}):")
    for f in sorted(targets):
        print(f"  - {f}")

    ok, msg = dry_run(diff_path, root, args.strip_prefix)
    if not ok:
        print(f"dry-run failed:\n{msg}", file=sys.stderr)
        return 1
    print("dry-run: ok")

    if args.dry_run:
        print("--dry-run set; not applying")
        return 0

    backup_root = backup_files(targets, root)
    print(f"backed up to: {backup_root.relative_to(root)}")

    ok, msg = apply(diff_path, root, args.strip_prefix)
    if not ok:
        print(f"apply failed:\n{msg}", file=sys.stderr)
        print("restoring from backup...", file=sys.stderr)
        restore_from_backup(backup_root, targets, root)
        return 1

    print("applied successfully")
    return 0


if __name__ == "__main__":
    sys.exit(main())
