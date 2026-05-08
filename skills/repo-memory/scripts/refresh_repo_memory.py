#!/usr/bin/env python3
"""Refresh deterministic repo facts in .agent/repo-state.md."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from repo_memory_lib import (
    DEFAULT_STATE,
    KEY_FILE_NAMES,
    MANIFESTS,
    bulletize,
    detect_package_manager,
    extract_section,
    iter_files,
    now_utc,
    rel,
    run_git,
    state_path,
)


def read_text(path: Path, limit: int = 12000) -> str:
    try:
        data = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    return data[:limit]


def detect_commands(files: list[Path], root: Path) -> list[str]:
    commands: list[str] = []
    package_json = root / "package.json"
    if package_json.exists():
        runner = f"{detect_package_manager(root)} run"
        try:
            data = json.loads(read_text(package_json))
            scripts = data.get("scripts", {})
            if isinstance(scripts, dict):
                for name in sorted(scripts)[:12]:
                    commands.append(f"`{runner} {name}` from package.json")
        except json.JSONDecodeError:
            commands.append("package.json present but could not parse scripts")

    pyproject = root / "pyproject.toml"
    if pyproject.exists():
        text = read_text(pyproject)
        if "[tool.poetry.scripts]" in text:
            commands.append("Python Poetry scripts declared in pyproject.toml")
        if "[project.scripts]" in text:
            commands.append("Python console scripts declared in pyproject.toml")

    for name in ("Makefile", "justfile"):
        path = root / name
        if path.exists():
            text = read_text(path, 8000)
            pattern = r"^([A-Za-z0-9_.-]+):" if name == "Makefile" else r"^([A-Za-z0-9_.-]+):"
            targets = sorted(set(re.findall(pattern, text, flags=re.MULTILINE)))
            targets = [t for t in targets if not t.startswith(".")][:12]
            if targets:
                runner = "make" if name == "Makefile" else "just"
                commands.append(f"{name} targets: " + ", ".join(f"`{runner} {t}`" for t in targets))

    if (root / "Cargo.toml").exists():
        commands.extend(["`cargo test`", "`cargo build`"])
    if (root / "go.mod").exists():
        commands.extend(["`go test ./...`", "`go build ./...`"])
    if any(p.name in {"pom.xml", "build.gradle", "build.gradle.kts"} for p in files):
        commands.append("Java/JVM build file present; inspect manifest for exact test/build commands")
    return sorted(dict.fromkeys(commands))


def directory_map(files: list[Path], root: Path) -> list[str]:
    top_dirs: dict[str, int] = {}
    top_files: list[str] = []
    for path in files:
        r = rel(path, root)
        parts = r.split("/")
        if len(parts) == 1:
            top_files.append(r)
        else:
            top_dirs[parts[0]] = top_dirs.get(parts[0], 0) + 1
    items = [f"{name}/ ({count} files)" for name, count in sorted(top_dirs.items())[:30]]
    if top_files:
        items.append("root files: " + ", ".join(sorted(top_files)[:30]))
    return items


ENTRY_NAMES = {
    "main.py", "app.py", "manage.py", "wsgi.py", "asgi.py",
    "index.ts", "index.tsx", "index.js", "index.jsx",
    "main.ts", "main.tsx", "main.js", "main.jsx",
    "main.go", "main.rs", "lib.rs",
    "Application.kt", "MainActivity.kt", "AppDelegate.swift",
    "Program.cs", "Main.java",
}


def key_files(files: list[Path], root: Path) -> list[str]:
    found: list[str] = []
    for path in sorted(files):
        r = rel(path, root)
        if path.name in KEY_FILE_NAMES:
            found.append(r)
        elif path.name in MANIFESTS:
            found.append(f"{r} ({MANIFESTS[path.name]})")
        elif r.startswith((".github/workflows/", ".gitlab-ci", "docs/", "src/", "app/", "cmd/", "internal/", "pages/")):
            if path.name in ENTRY_NAMES:
                found.append(r)
    return sorted(dict.fromkeys(found))[:80]


def infer_stack(files: list[Path], root: Path) -> list[str]:
    names = {rel(p, root) for p in files}
    stack: list[str] = []
    for name, label in MANIFESTS.items():
        if name in names:
            stack.append(label)
    extensions: dict[str, int] = {}
    for path in files:
        if path.suffix:
            extensions[path.suffix.lower()] = extensions.get(path.suffix.lower(), 0) + 1
    if extensions:
        common = sorted(extensions.items(), key=lambda item: (-item[1], item[0]))[:10]
        stack.append("common extensions: " + ", ".join(f"{ext} ({count})" for ext, count in common))
    return stack


def dirty_fingerprint(dirty: list[str]) -> str:
    if not dirty:
        return "clean"
    data = "\n".join(sorted(dirty)).encode("utf-8")
    return hashlib.sha256(data).hexdigest()[:16]


def git_freshness(root: Path) -> tuple[str, str, list[str], list[str], str]:
    head = run_git(root, ["rev-parse", "--short", "HEAD"]) or "not a git repo or no commits"
    branch = run_git(root, ["branch", "--show-current"]) or "unknown"
    status = run_git(root, ["status", "--short"]) or ""
    dirty: list[str] = []
    deleted: list[str] = []
    for line in status.splitlines():
        if not line:
            continue
        path = line[3:] if len(line) > 3 else line
        dirty.append(line)
        if line[:2].strip() == "D" or line.startswith(" D") or line.startswith("D "):
            deleted.append(path)
    return head, branch, dirty, deleted, dirty_fingerprint(dirty)


AUTO_MARK = "<!-- script-managed: refresh_repo_memory.py overwrites this section -->"
KEEP_MARK = "<!-- preserved across refreshes; safe to edit -->"


def _strip_marks(text: str) -> str:
    return "\n".join(line for line in text.splitlines() if line.strip() not in (AUTO_MARK, KEEP_MARK)).strip()


def _kept(old_text: str, heading: str, fallback: str) -> str:
    return _strip_marks(extract_section(old_text, heading)) or fallback


def render(root: Path, state: Path, old_text: str) -> tuple[str, bool]:
    files, truncated = iter_files(root)
    head, branch, dirty, deleted, fingerprint = git_freshness(root)
    manual = _kept(old_text, "Manual Notes", "- Add stable facts here that scripts should preserve.")
    current_work = _kept(old_text, "Current Work", "- Unknown.")
    known_issues = _kept(old_text, "Known Issues", "- None recorded.")
    architecture = _kept(old_text, "Architecture And Conventions", "- Unknown.")
    purpose = _kept(old_text, "Repo Purpose", "- Unknown. Fill after first scan or user clarification.")
    touched = [line for line in dirty if line[:2].strip() != "D"][:40]
    file_count_note = f"{len(files)} files scanned" + (" (cap reached; map is partial)" if truncated else "")

    text = "\n".join(
        [
            "# Repo State",
            "",
            "> Compact agent memory. Read this before scanning the repo. Verify freshness before relying on it.",
            "",
            "## Freshness",
            "",
            AUTO_MARK,
            f"- Last updated: {now_utc()}",
            f"- Root: {root}",
            f"- Git head: {head}",
            f"- Git branch: {branch}",
            f"- Dirty files: {len(dirty)}",
            f"- Dirty fingerprint: {fingerprint}",
            f"- Deleted files: {len(deleted)}",
            f"- Scan: {file_count_note}",
            "",
            "## Repo Purpose",
            "",
            KEEP_MARK,
            purpose.strip(),
            "",
            "## Stack And Tools",
            "",
            AUTO_MARK,
            bulletize(infer_stack(files, root)),
            "",
            "## Commands",
            "",
            AUTO_MARK,
            bulletize(detect_commands(files, root), "No commands inferred. Inspect manifests or docs."),
            "",
            "## Directory Map",
            "",
            AUTO_MARK,
            bulletize(directory_map(files, root)),
            "",
            "## Key Files",
            "",
            AUTO_MARK,
            bulletize(key_files(files, root)),
            "",
            "## Architecture And Conventions",
            "",
            KEEP_MARK,
            architecture.strip(),
            "",
            "## Current Work",
            "",
            KEEP_MARK,
            current_work.strip(),
            "",
            "## Known Issues",
            "",
            KEEP_MARK,
            known_issues.strip(),
            "",
            "## Recently Touched",
            "",
            AUTO_MARK,
            bulletize(touched, "No dirty tracked files detected."),
            "",
            "## Manual Notes",
            "",
            KEEP_MARK,
            manual.strip(),
            "",
        ]
    )
    return text, truncated


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="Repository or directory root")
    parser.add_argument("--state", default=DEFAULT_STATE, help="State file path")
    parser.add_argument("--check", action="store_true", help="Print refreshed state without writing")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"error: root is not a directory: {root}", file=sys.stderr)
        return 2
    try:
        state = state_path(root, args.state)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    old_text = state.read_text(encoding="utf-8", errors="replace") if state.exists() else ""
    new_text, truncated = render(root, state, old_text)
    if args.check:
        print(new_text)
        return 0
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(new_text, encoding="utf-8")
    print(f"refreshed: {state}")
    if truncated:
        print("warning: file scan reached cap; directory map is partial", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
