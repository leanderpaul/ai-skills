from __future__ import annotations

import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_STATE = ".agent/repo-state.md"
SKIP_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".agent",
    ".codex",
    ".orchestrator",
    ".venv",
    "venv",
    "env",
    "node_modules",
    "dist",
    "build",
    "target",
    ".next",
    ".nuxt",
    ".cache",
    "__pycache__",
    "coverage",
}

MANIFESTS = {
    "package.json": "Node/JavaScript package manifest",
    "pnpm-lock.yaml": "pnpm lockfile",
    "yarn.lock": "Yarn lockfile",
    "package-lock.json": "npm lockfile",
    "bun.lockb": "Bun lockfile",
    "bun.lock": "Bun lockfile",
    "pyproject.toml": "Python project manifest",
    "requirements.txt": "Python requirements",
    "Pipfile": "Python Pipenv manifest",
    "poetry.lock": "Poetry lockfile",
    "uv.lock": "uv lockfile",
    "Cargo.toml": "Rust manifest",
    "go.mod": "Go module manifest",
    "pom.xml": "Maven manifest",
    "build.gradle": "Gradle build file",
    "build.gradle.kts": "Gradle Kotlin build file",
    "composer.json": "PHP Composer manifest",
    "Gemfile": "Ruby Bundler manifest",
    "mix.exs": "Elixir Mix manifest",
    "deno.json": "Deno manifest",
    "deno.jsonc": "Deno manifest",
    "tsconfig.json": "TypeScript config",
    "Dockerfile": "Docker build file",
    "docker-compose.yml": "Docker Compose config",
    "compose.yml": "Docker Compose config",
}

KEY_FILE_NAMES = {
    "README.md",
    "CONTRIBUTING.md",
    "LICENSE",
    "Makefile",
    "justfile",
    ".env.example",
    ".gitignore",
    "TASKS.md",
    "ARCHITECTURE.md",
    "STATE.md",
    "AGENTS.md",
    "CLAUDE.md",
    ".cursorrules",
    ".clinerules",
    ".windsurfrules",
}


def run_git(root: Path, args: list[str]) -> str | None:
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=root,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    except FileNotFoundError:
        return None
    if result.returncode != 0:
        return None
    return result.stdout.strip()


def rel(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def state_path(root: Path, state_arg: str, allow_outside: bool = False) -> Path:
    state = Path(state_arg)
    target = state if state.is_absolute() else root / state
    target = target.resolve(strict=False)
    if not allow_outside:
        try:
            target.relative_to(root.resolve())
        except ValueError as exc:
            raise ValueError(f"state path is outside root: {target}") from exc
    return target


def iter_files(root: Path, max_files: int = 2000) -> tuple[list[Path], bool]:
    files: list[Path] = []
    truncated = False
    for current, dirs, names in os.walk(root):
        current_path = Path(current)
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".terraform")]
        for name in names:
            if name == ".DS_Store":
                continue
            files.append(current_path / name)
            if len(files) >= max_files:
                return files, True
    return files, truncated


def now_utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def archive_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def detect_package_manager(root: Path) -> str:
    if (root / "bun.lockb").exists() or (root / "bun.lock").exists():
        return "bun"
    if (root / "pnpm-lock.yaml").exists():
        return "pnpm"
    if (root / "yarn.lock").exists():
        return "yarn"
    return "npm"


def extract_section(text: str, heading: str) -> str:
    marker = f"## {heading}"
    start = text.find(marker)
    if start == -1:
        return ""
    next_start = text.find("\n## ", start + len(marker))
    if next_start == -1:
        return text[start + len(marker) :].strip()
    return text[start + len(marker) : next_start].strip()


def bulletize(items: list[str], fallback: str = "None detected.") -> str:
    if not items:
        return f"- {fallback}"
    return "\n".join(f"- {item}" for item in items)
