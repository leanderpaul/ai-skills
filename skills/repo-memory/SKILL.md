---
name: repo-memory
description: Use when an agent needs persistent, repo-local memory for any coding or directory-based work so it can avoid repeatedly rereading the whole tree. Triggers on requests to remember repository details, maintain a state file, reduce token use, resume work across sessions, build a repo index, or create agent-neutral context for Codex, Claude Code, Cursor, Windsurf, Cline, Roo, or other coding agents. Works for any programming language, framework, documentation repo, or mixed-content directory.
---

# Repo Memory

Repo Memory is an agent-neutral protocol for maintaining a compact repo state file. Its purpose is to make a fresh agent useful quickly without stuffing the full repository into context.

Core rule: **memory guides file selection; it does not replace exact source reads.** Before edits that delete data, change schemas, alter security-sensitive code, or affect a release path, read the specific files you will modify rather than trusting the map.

## Memory File

Default location: `.agent/repo-state.md` — single human-readable file. Use another path only if the user or host agent requires it. Keep memory inside the target directory so it travels with the work.

A worked example for a populated state file lives at `assets/examples/repo-state.example.md` in this skill.

### Sections

The state file has two kinds of sections, marked with HTML comments:

- `<!-- script-managed: ... -->` — regenerated on every refresh. **Do not hand-edit**: changes will be overwritten. Sections: Freshness, Stack And Tools, Commands, Directory Map, Key Files, Recently Touched.
- `<!-- preserved across refreshes; safe to edit -->` — agent-authored notes. Refresh leaves these alone. Sections: Repo Purpose, Architecture And Conventions, Current Work, Known Issues, Manual Notes.

### Coexistence with other instruction files

This file is a *runtime index* — it answers "what's where, what's the state right now." It does **not** replace durable instruction files like `CLAUDE.md`, `AGENTS.md`, `.cursorrules`, or `.clinerules`. Those describe how to work in the repo (rules, conventions, do/don't); this file describes *what is in the repo today*. Both should exist.

### `.gitignore` choice

Decide once per repo:

- **Commit `.agent/`** if the team shares one memory and benefits from picking up where another developer/agent left off.
- **Gitignore `.agent/`** if memory is per-developer (different machines, branches, scratch work). Add `.agent/` to `.gitignore` in that case.

Always gitignore `.agent/archive/` (compaction output) regardless of the choice above.

## Start-of-Task Protocol

1. Look for `.agent/repo-state.md`.
2. If missing, run `scripts/init_repo_memory.py` (creates the file and runs the first refresh in one step).
3. Otherwise, run `scripts/check_repo_memory.py` and act on the tier:
   - `clean` — trust the map.
   - `drifted` — working tree changed since last refresh; map is still useful, refresh when convenient.
   - `stale` — git head, branch, or metadata diverged; refresh before relying on it.
   - `missing` — go to step 2.
4. Read the state file first, then read only task-relevant source files.

Minimal manual freshness commands for agents without script execution:

```bash
git status --short
git rev-parse --short HEAD
find . -maxdepth 2 -type f
```

Use `rg --files` instead of `find` when available.

## End-of-Task Protocol

After meaningful work:

1. Update **preserved** sections (Current Work, Known Issues, Architecture And Conventions, Manual Notes, Repo Purpose) if the facts there changed. Do not edit script-managed sections — re-run refresh instead.
2. Run `scripts/refresh_repo_memory.py` to regenerate script-managed sections.
3. Compact if the file grows past about 300 lines.

Do not record every edit. Record facts future agents need to avoid rediscovery.

## What To Store

Keep bullets short and factual:

- repo purpose and current activity
- detected languages, frameworks, package managers, and runtimes
- install, test, lint, build, run, and dev-server commands
- top-level directory map
- key entrypoints and high-value files
- architecture and data-flow notes
- conventions that constrain future edits
- active tasks, known issues, and blocked decisions

## What NOT To Store

- secrets, credentials, API keys, connection strings, or `.env` *contents* (link by path only)
- large code snippets, full file contents, logs, or stack traces
- narrative history of prior conversations or PRs
- anything already in `CLAUDE.md` / `AGENTS.md` / `.cursorrules` (link, don't duplicate)

If you'd be uncomfortable committing it to a public branch, don't put it here.

## Universal Agent Compatibility

This skill intentionally avoids host-specific concepts. Any coding agent can follow it with normal filesystem and shell access.

- Codex: install as a skill and run bundled scripts when useful.
- Claude Code: use as a command or project instruction.
- Cursor, Windsurf, Cline, Roo: paste `SKILL.md` into rules/custom instructions and keep `.agent/repo-state.md` in the repo.
- Generic agents: follow the protocol manually; scripts are optional.

## Bundled Scripts

All scripts use the Python standard library and plain git. If git is unavailable, they fall back to filesystem facts.

| Script | Purpose | Exit codes |
|---|---|---|
| `init_repo_memory.py` | Create `.agent/repo-state.md` from template and run the first refresh. Idempotent unless `--force`. | 0 ok, 2 bad args, 3 template missing |
| `refresh_repo_memory.py` | Regenerate script-managed sections; preserve manual sections. Use `--check` to print without writing. | 0 ok, 2 bad args |
| `check_repo_memory.py` | Report `clean` / `drifted` / `stale` / `missing`. | 0 clean or drifted, 1 stale, 2 missing |
| `compact_repo_memory.py` | Archive to `.agent/archive/` and trim oversized memory files. | 0 ok, 2 missing |

All scripts validate that `--state` resolves inside `--root` to prevent path traversal.

## When To Ignore Memory

Ignore or heavily verify memory when:

- it is missing freshness metadata or `check_repo_memory.py` reports `stale`
- it references files that no longer exist
- the requested task is security-sensitive, data-destructive, or release-critical (e.g., editing auth, running migrations, cutting a release)
- the user asks about exact current code behavior
- tests or build output contradict the memory

In those cases, use memory only as a map, then inspect the source of truth.
