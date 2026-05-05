# State

> Realistic STATE.md from a fictional file-watcher CLI ~12 tasks in. Shows what mature state looks like: tight Stack and Conventions blocks, per-task Capabilities sections, a deferred-considerations list. Use this as a reference for what to aim at, not as a hard template.

## Stack

- Go 1.22. Single binary. cobra for CLI. fsnotify added task 008.
- Build: `go build ./cmd/watcher`. CI: GitHub Actions, ubuntu+macos+windows.
- License: MIT. No transitive deps under copyleft.

## Conventions

- Errors: return, never panic. Wrap with `fmt.Errorf("...: %w", err)`.
- Logging: `log/slog` json handler. Level via `--log-level` flag.
- Tests: `_test.go` alongside source. Table-driven. Temp dirs via `t.TempDir()`.
- Concurrency: goroutines + channels. `context.Context` for cancellation everywhere.
- Naming: lowercase package names. Exported types start uppercase. No stutter (`watch.Watcher` not `watch.WatchWatcher`).

## Capabilities

### Task 001 — Scaffolding
- Module: github.com/user/watcher.
- Layout: cmd/watcher/main.go entry. internal/{cli,watch,exec,config}.
- README skeleton with title + usage stub.

### Task 002 — Root command and flag parsing
- Cobra root cmd in internal/cli/root.go.
- Flags: --dir (req), --cmd (req), --debounce (200ms default), --recursive (false default).
- Parses into config.Config struct, passed to Run().

### Task 003 — Polling watcher
- internal/watch/poll.go. Tick loop, mtime check.
- 200ms tick default. Configurable.
- Emits FileEvent{Path, Op, Time} on chan.
- Mtime-only. No chmod/rename detection.
- Tests in poll_test.go. Mock filesystem via t.TempDir.

### Task 004 — Debounce wrapper
- internal/watch/debounce.go. Debounce(in <-chan FileEvent, window) <-chan FileEvent.
- Per-path map of timers. Resets on new event.
- Test: 5 events for path "a" within 50ms, window 100ms → 1 event.

### Task 005 — Subprocess execution
- internal/exec/run.go. Run(ctx, cmdString) error.
- Splits on spaces. Pipes stdout/stderr to ours.
- Non-zero exit → error wrapping the original.
- ctx cancellation kills child via context.

### Task 006 — Wire watcher to exec
- internal/cli/run.go. Run() loops over events, calls exec.Run.
- One event = one subprocess invocation. Synchronous.
- TODO (next task): handle in-flight subprocess when new event arrives.

### Task 007 — In-flight subprocess handling
- Run() now cancels in-flight ctx before starting new one.
- Default behavior: kill running process, start fresh.
- Flag --queue (false default) reserved for future "queue events instead of cancelling" behavior. Not implemented.

### Task 008 — Switch to fsnotify
- Replaced internal/watch/poll.go with internal/watch/notify.go.
- Uses github.com/fsnotify/fsnotify.
- Same FileEvent contract, same channel shape — drop-in.
- poll.go preserved as poll_legacy.go, build tag `polling`.

### Task 009 — Recursive watch
- --recursive walks tree at startup, watches each subdir.
- New subdirs (created during runtime) NOT auto-watched. Limitation; documented in README.
- Ignore: `.git`, `node_modules`, `.orchestrator` dirs hardcoded for now.

### Task 010 — .watchignore support
- Reads .watchignore from --dir root. gitignore syntax.
- Uses github.com/sabhiram/go-gitignore.
- Falls back to hardcoded ignores if file missing.
- Tests cover: missing file, simple patterns, negation.

### Task 011 — Signal handling
- SIGINT, SIGTERM trapped in cmd/watcher/main.go.
- Cancels root ctx → cascades to watcher + exec.
- Waits up to 5s for clean shutdown, then exits.

### Task 012 — README and docs
- README full usage section, examples, install instructions.
- Quick comparison vs entr, watchexec.
- CONTRIBUTING.md with dev setup.

## Considered but deferred

- **HTTP API to control watcher remotely.** Out of scope for v1; would change architecture to client/server. User says: revisit after v1 ships.
- **Templated commands (interpolate event path into cmd).** Useful but adds shell-quoting complexity. Will reconsider after real-world usage feedback.

## Open issues

- On Windows, file rename events sometimes arrive as remove+create pair. fsnotify behavior, not our bug, but README should note it. (Task 013 candidate.)
