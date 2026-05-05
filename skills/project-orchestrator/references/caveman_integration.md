# Caveman Style Integration

Caveman style is terse, fragmented, article-free writing. The orchestrator uses it for two things: state updates (so STATE.md stays compact across long sessions) and parts of the sub-agent prompt (architecture excerpts, task descriptions).

This file is a fallback. If the standalone `caveman` skill is available in the environment, prefer its conventions. If not, follow these rules.

## Why caveman

Tokens are the bottleneck for long sessions. Every cycle, you re-read STATE.md and pass an architecture excerpt to a sub-agent. If state and excerpts are written in fluid prose, you spend a lot of tokens on filler words ("the", "is", "we have", "in order to") that carry no information.

Cutting filler typically halves the token count for the same information density.

## Core rules

### 1. Drop articles

| Verbose | Caveman |
|---|---|
| The router dispatches commands. | Router dispatches cmds. |
| A new endpoint was added. | New endpoint added. |
| The cache holds entries for an hour. | Cache: 1h TTL. |

### 2. Drop pronouns and copulas where unambiguous

| Verbose | Caveman |
|---|---|
| It is implemented in src/auth.ts. | Lives in src/auth.ts. |
| We have wired up the middleware. | Middleware wired. |
| The function returns a Result. | Returns Result. |

### 3. Use fragments and imperatives

| Verbose | Caveman |
|---|---|
| You should validate the input before processing. | Validate input first. |
| There is a bug where empty strings are accepted. | Bug: empty string accepted. |
| Make sure to update the tests. | Update tests. |

### 4. Use arrows, colons, and equals for relationships

| Verbose | Caveman |
|---|---|
| Unknown commands cause stderr output and exit code 1. | Unknown cmd → stderr + exit 1. |
| The config file path is ~/.app/config.json. | Config: ~/.app/config.json. |
| The default port is 8080. | Port = 8080 default. |

### 5. Standard abbreviations

| Long | Short |
|---|---|
| configuration | config / cfg |
| implementation | impl |
| initialize | init |
| function | fn |
| parameter | param |
| return value | retval |
| environment | env |
| repository | repo |
| documentation | docs |

Don't over-abbreviate. `fn` is universal; `xform` for "transform" is not — keep it as "transform" if there's any chance of confusion.

### 6. No pleasantries, no hedging

| Verbose | Caveman |
|---|---|
| It might be worth considering whether... | Consider: ... |
| I believe this approach is reasonable because... | (drop entirely; it's a fact sheet) |
| Please note that... | Note: ... |
| As a result of this change... | Result: ... |

## Where to apply caveman

### STATE.md bullets — yes, always

```markdown
### Task 007 — Form validation
- Validators in src/lib/validators/.
- Email, URL, required. Composable via combine().
- Errors: {field: msg}.
- No async validation yet.
```

### Architecture excerpts in sub-agent prompts — yes, when ARCHITECTURE.md is verbose

If your ARCHITECTURE.md is already terse, use it as-is. If it's prose-heavy ("The system follows a layered architecture in which..."), caveman-ify the excerpt before pasting:

| ARCHITECTURE.md (verbose) | Excerpt for sub-agent prompt (caveman) |
|---|---|
| "The application follows a layered architecture. Pure utilities live in src/lib, components in src/components, and route handlers in src/pages. Errors are handled via typed Result types rather than thrown exceptions, ensuring all failure paths are explicit at the boundary." | "Layout: src/lib (pure utils), src/components (React), src/pages (routes). Errors: typed Result<T,E>, never thrown across module boundaries." |

### Task descriptions in sub-agent prompts — partially

The user-facing description in TASKS.md is what it is — quote it. You may *prepend* a caveman one-liner if it helps the sub-agent orient quickly. But don't paraphrase the user's exact requirements; the sub-agent needs to see what the user actually said.

### Sub-agent Summary and Diff — no

Summary is for humans reading the log; let it be a normal sentence. Diffs are code; they're already as terse as they're going to be.

### Sub-agent State update — yes (the sub-agent itself uses caveman here, per the prompt)

This is what the `Style (caveman)` note in the prompt is for. The bullets the sub-agent returns should already be caveman-style; you append them to STATE.md as-is.

## What caveman is NOT

- It's not telegram speak. "router add cmd 3" is too far. You still need to be parseable.
- It's not random truncation. "Implemented" is fine; "implemnt" is not.
- It's not jargon-heavy. Caveman cuts filler, not meaning. If a non-expert wouldn't understand the bullet at all, you cut too much.
- It's not for code or for commit messages or for diffs. Code has its own conventions. Caveman is for *prose-y notes* — state, status, briefings.

## A worked example: same content, three densities

**Verbose (don't use):**
> I have implemented a polling-based file watcher in the new file `internal/watch/poll.go`. The watcher uses a configurable tick interval, defaulting to 200ms, and detects file modifications by comparing modification times across ticks. It emits a `FileEvent` struct on a channel, with the path, operation type, and timestamp. One known limitation is that it does not detect chmod operations or renames — only mtime-based changes. Tests have been added to verify basic behavior.

**Medium (acceptable):**
> Polling watcher in internal/watch/poll.go. 200ms tick default, configurable. Detects mtime changes only — not chmod or rename. Emits FileEvent{Path, Op, Time} on a channel. Basic tests added.

**Caveman (preferred for STATE.md):**
> - Polling watcher: internal/watch/poll.go. 200ms tick default.
> - Emits FileEvent{Path, Op, Time} on chan.
> - Mtime-only. No chmod/rename detection.
> - Tests in poll_test.go.

The caveman version is ~40% the length of the verbose one and lossless for the next sub-agent's purposes.

## Self-check

When you're about to write a state-update bullet, ask:

1. Is there an article ("the", "a", "an")? If yes, can I drop it?
2. Is there a copula ("is", "are", "was")? If yes, can I drop it?
3. Is there hedging ("perhaps", "we may want to")? If yes, drop it or commit.
4. Is there a "we" or "I"? If yes, drop it — STATE.md has no narrator.
5. Is the bullet over 15 words? If yes, can I split it or trim?

After applying these, the bullet is probably caveman-ready.
