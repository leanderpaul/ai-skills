# Task Management

`TASKS.md` is the work queue. This file defines its format, how to size tasks well, how dependencies work, and how to amend the queue mid-build.

## Format

Tasks are a flat list with structured fields. YAML frontmatter per task is overkill; use a tight markdown convention instead:

```markdown
# Tasks

## 001 — Project scaffolding [done]
**deps:** none
**files:** go.mod, cmd/watcher/main.go, README.md
**desc:** Initialize Go module. Create entry point with empty main(). README skeleton with title and stub usage section.
**accept:** `go build ./cmd/watcher` produces a binary that runs and exits 0.

## 002 — Root command and flag parsing [done]
**deps:** 001
**files:** internal/cli/root.go, cmd/watcher/main.go
**desc:** Wire cobra. Root command with flags: --dir (string, required), --cmd (string, required), --debounce (duration, 200ms default), --recursive (bool, false default). Parse into a config.Config struct.
**accept:** `./watcher --help` shows all four flags. `./watcher --dir x --cmd y` parses without error and prints the parsed config (temporarily).

## 003 — Polling file watcher [in-progress]
**deps:** 001, 002
**files:** internal/watch/poll.go, internal/watch/poll_test.go
**desc:** Implement a polling-based watcher in internal/watch/poll.go. Type FileEvent{Path string, Op string, Time time.Time}. Function Watch(ctx, dir, interval) <-chan FileEvent. Detects file modifications via mtime check on a tick interval. Emits one event per detected change.
**accept:** Test in poll_test.go: write a file in a temp dir, expect an event within 2 ticks. Test handles ctx cancellation cleanly.

## 004 — Debounce wrapper [pending]
**deps:** 003
**files:** internal/watch/debounce.go, internal/watch/debounce_test.go
**desc:** Wrap a FileEvent channel with debounce: collapse multiple events for the same path within window into one. Function Debounce(in <-chan FileEvent, window time.Duration) <-chan FileEvent.
**accept:** Test: send 5 events for path "a" within 50ms, debounce window 100ms — receive exactly 1 event after window.

## 005 — Subprocess execution [pending]
**deps:** 002
**files:** internal/exec/run.go, internal/exec/run_test.go
**desc:** Function Run(ctx, cmdString) error. Splits cmdString on spaces, exec.CommandContext, pipes stdout/stderr to ours. Returns error on non-zero exit.
**accept:** Test: Run with "echo hi" emits "hi" to captured stdout, returns nil. Run with "false" returns error.

[... etc ...]
```

Each task has:
- **Header:** `## {ID} — {title} [{status}]`
- **deps:** comma-separated list of task IDs, or `none`
- **files:** comma-separated list of paths the task may modify (the `relevant_files` for the sub-agent prompt)
- **desc:** what the task is, in 1–4 sentences
- **accept:** acceptance criteria — concrete, checkable

Statuses: `pending`, `in-progress`, `done`, `blocked`, `cancelled`.

## Sizing tasks well

Bad tasks are too big or too vague. Good tasks are small and crisply scoped.

### Heuristics for "right-sized"

- **Touches 1–4 files.** Five+ files is usually two tasks pretending to be one. One-file tasks are fine and common.
- **Sub-agent finishes in one pass.** No mid-task questions, no architectural decisions. If the sub-agent would need to ask "should I do X or Y?", split or specify.
- **Under ~100 lines of new/changed code.** Above this, the diff gets hard to review and the sub-agent's chance of making an unrelated mistake rises.
- **One concept per task.** "Add auth middleware AND wire it into protected routes" is two tasks. "Add validation AND tests" might be one task (tests are scaffolding, not a separate concept) or two (if tests would dominate).

### Examples

**Too big:**
> Implement user authentication.

This is 5–15 tasks. Break into: data model, password hashing, signup endpoint, login endpoint, JWT issuance, JWT validation middleware, refresh tokens, logout, password reset, ...

**Too vague:**
> Improve error handling.

What does "improve" mean? Bad input validation? Missing wrap-with-context? Silent panics? Pick one and be specific.

**Right-sized:**
> Add JWT validation middleware. Reads `Authorization: Bearer <token>` header, validates signature against config secret, attaches `userID` to request context. Returns 401 on missing/invalid token. Tests cover: valid token, missing header, invalid signature, expired token.

### When you don't know how to size

In doubt, err smaller. Two small tasks costs you a few minutes of overhead. One oversized task costs you a botched dispatch and a cleanup cycle.

## Dependencies

Dependencies are ordering constraints, not data flow. Task B depends on task A if:

- B references files A creates
- B's tests would fail without A's behavior
- B's design assumes A's contracts

Don't add dependencies for vague conceptual ordering ("auth feels like it should come before API routes"). The dispatcher uses dependencies to decide eligibility — false dependencies block work that could proceed in parallel (or just earlier).

The dispatcher picks the lowest-ID `pending` task whose deps are all `done`. So if you want a specific order, encode it as deps. If two tasks could go either way, leave their deps minimal and let ID order decide.

### Tasks that depend on the entire previous batch

For some tasks (e.g., "wire everything together," "integration test") it's tempting to depend on every prior task. Don't — declare deps on the specific tasks whose outputs the integration touches. Phantom deps clutter the file and obscure the real graph.

## Adding tasks mid-build

Sub-agents can suggest follow-up tasks via their `Next task` section. When you receive one:

- If it's substantive (concrete and well-scoped), append it to TASKS.md with status `pending`.
- If it's "consider X" handwaving, ignore it (or note it in STATE.md if it's a real-but-vague concern).
- If it proposes architectural changes, **stop the loop** and surface to the user. Architecture is sacred mid-build.

You may also add tasks yourself when applying a diff reveals a missing piece. Same rules: be specific, size correctly, set deps.

## Reordering and amending tasks

Mid-build, you might realize a task should be split or that a later task is now blocked. It's fine to amend TASKS.md — but:

- Don't renumber tasks already done. Their IDs are referenced from STATE.md and `.orchestrator/log/`.
- Use higher numbers for inserts (task 014.5 is fine; or just add 020 even if it logically slots in earlier — the dispatcher uses deps, not ID order, for eligibility).
- Cancelling a task: change status to `cancelled` and add a one-line reason. Don't delete — preserves the audit trail.

## When to surface vs. just proceed

You generally proceed silently from one task to the next. But surface to the user when:

- A task fails to dispatch cleanly and recovery isn't obvious
- A sub-agent's `Next task` is architectural (e.g., "switch from REST to GraphQL")
- You're considering adding 5+ new tasks based on sub-agent suggestions
- A task's acceptance criteria seem under-specified for the sub-agent — better to clarify with the user once than re-dispatch three times

## A working TASKS.md is a good plan

If you find yourself struggling to write TASKS.md cleanly during bootstrap, that's a signal the architecture or scope isn't crisp yet. Go back to ARCHITECTURE.md and tighten it before continuing. Better to spend 10 minutes there than discover 5 tasks in that the plan was wrong.
