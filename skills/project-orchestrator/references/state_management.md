# State Management

`STATE.md` is the main agent's working memory written to disk. Every cycle, you re-read it; every cycle, you append to it. This file explains what to put in it, what to leave out, and when to compact it.

## What STATE.md is for

STATE.md answers two questions for the next sub-agent dispatch:

1. **What capabilities exist now?** ("Auth is wired. JWT. Refresh tokens not yet.")
2. **What decisions have been made that constrain new work?** ("Errors flow through `Result<T, AppError>`, never thrown.")

It is *not* a changelog. It is *not* prose history. It is a fact sheet you'll consult to brief the next sub-agent.

## What STATE.md is NOT for

- Running narrative ("first I built the router, then I added auth...") — that's what `.orchestrator/log/` is for
- Code snippets — those go in actual code files
- TODOs — those go in TASKS.md
- Debugging notes mid-task — those die when the task is done
- Apologies, hedging, "we may want to consider..." — fact sheet only

## Format

A growing list of sections, one per completed task, each with a small set of caveman-style bullets:

```markdown
# State

## Stack
- Go 1.22. Single binary. cobra for CLI.
- No deps beyond stdlib + cobra + fsnotify (added task 008).

## Conventions
- Errors: return, never panic. Wrap with %w.
- Logging: stdlib log/slog, json handler, level via --log-level flag.
- Tests: _test.go alongside source. Table-driven.

## Capabilities (by task)

### Task 001 — Scaffolding
- Module: github.com/user/watcher.
- Layout: cmd/watcher/main.go entry. internal/{watch,exec,config}.
- Build: `go build ./cmd/watcher`. Output: ./watcher.

### Task 002 — Flag parsing
- Cobra root cmd in internal/cli.
- Flags: --dir (req), --cmd (req), --debounce (default 200ms), --recursive (default false).
- Parses into config.Config struct, passed to Run().

### Task 003 — Polling watcher
- internal/watch/poll.go. Tick loop, mtime check.
- 200ms default tick. Configurable.
- Emits FileEvent{Path, Op, Time} on channel.
- Limit: doesn't see chmod/rename, only mtime changes.

[...]
```

The "Stack" and "Conventions" sections at the top are stable — you write them during bootstrap and rarely amend. The "Capabilities" section grows by one heading per completed task.

## What to put in each task's bullets

Aim for 2–6 bullets per task, each 5–15 words. The test: would the next sub-agent need this fact to do its work without redesigning or duplicating?

**Good (next sub-agent will use these):**
- "Validators return `{field: msg}` shape" → next form task knows the contract
- "Auth middleware lives in middleware/auth.go" → next protected-route task knows where to wire in
- "Config cached at startup, no hot reload" → next config-touching task knows not to assume reload works

**Bad (drop these):**
- "I refactored the function for readability" → no actionable fact
- "Implemented per the specification" → vacuous
- "This was a tricky task because..." → narrative, not fact
- "Took 3 attempts to get the diff to apply" → operational noise

## Compaction

Over a long build, STATE.md grows. When it crosses ~300 lines or ~3000 tokens, compact it.

### When to compact

The right trigger is size, not time. Use `wc -l STATE.md` and `wc -w STATE.md`. Compact when:

- Lines > 300, OR
- Words > 3000, OR
- A specific section has gotten cluttered enough that finding facts is slow

Don't compact "just because." Each compaction loses some specificity, and you can't always predict what will turn out to matter.

### How to compact

1. Snapshot first: `cp STATE.md .orchestrator/log/state-$(date +%Y%m%d-%H%M).md`
2. Rewrite the "Capabilities" section by *grouping* related tasks rather than keeping per-task headings. Example:

   Before (10 task sections):
   ```
   ### Task 003 — Polling watcher
   ### Task 004 — Debouncing
   ### Task 005 — Recursive watch
   ### Task 006 — Ignore patterns
   ### Task 007 — Watch tests
   ```

   After (one consolidated section):
   ```
   ### Watching subsystem (tasks 003–007)
   - Polling-based, 200ms tick default. internal/watch/poll.go.
   - Emits FileEvent{Path, Op, Time}. Channel-based.
   - Debounce: 100ms default. internal/watch/debounce.go wraps the chan.
   - Recursive via --recursive. Walks tree, watches subdirs.
   - Ignore patterns from .watchignore (gitignore syntax).
   - Tests: internal/watch/*_test.go. Mock filesystem.
   ```

3. Preserve "Stack" and "Conventions" sections verbatim.
4. Keep the most recent ~5 task sections un-consolidated — they're more likely to need detail.

### What compaction loses (and why that's OK)

You'll lose the per-task granularity ("which exact task added the recursive flag?"). That's fine. The full history is in `.orchestrator/log/`. STATE.md exists to brief sub-agents, and a sub-agent doesn't care which task added a feature — it cares that the feature exists and how to interface with it.

## Common state-management mistakes

1. **Writing state updates as prose.** They turn into noise. Use bullets, fragments, caveman.

2. **Letting the sub-agent's Summary leak into State update.** The Summary describes what the sub-agent did. The State update is what the *next* sub-agent needs to know. Different audiences. If the sub-agent gives you a Summary-flavored State update, rewrite it.

3. **Putting STATE.md in the sub-agent's prompt.** Don't. The sub-agent gets architecture excerpt + relevant files only. State is for you. (This is the most common mistake; it causes drift because sub-agents try to be consistent with all of history rather than just doing the focused task.)

4. **Recording every minor decision.** Only record decisions that constrain *future work*. "I named the variable `result`" is not a constraint. "Errors flow through `Result<T, AppError>`" is.

5. **Never compacting.** STATE.md slowly bloats; sub-agent prompts get longer; you start running into context limits even though you're using the orchestration pattern. Compact proactively at the size threshold.

6. **Compacting too aggressively.** Some details turn out to matter. The 5 most recent task sections should always be uncompacted.

## STATE.md and resumability

A correctly maintained STATE.md plus TASKS.md plus ARCHITECTURE.md is a complete project briefing. A new session that reads those three files should be indistinguishable from one that has been running for hours. Test this mentally: if you handed STATE.md to a fresh main agent, could it pick up the next task without questions? If not, STATE.md is missing something. Add it next cycle.
