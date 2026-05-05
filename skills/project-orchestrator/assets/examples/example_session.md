# Example Session: Annotated Walkthrough

A condensed look at how a real orchestration session feels from the main agent's perspective. Comments inline explain *why* each step happens.

---

**User:** I want to build a CLI tool that watches a directory and runs a command when files change. Single binary, Go, MIT-licensable. Let's build it end to end.

**Main agent (you):**

> Sounds good. Before I start dispatching, a few questions to nail down architecture:
>
> 1. **Polling vs. fsnotify** for watching? Polling is simpler and cross-platform; fsnotify is lower CPU but adds a dependency. I'd suggest starting with polling, easy to swap later.
> 2. **Daemon mode** (run in background) or **foreground only**? Foreground is simpler for v1.
> 3. **Config**: command-line flags only, or also a config file?
> 4. **Definition of v1 done**: I'm imagining `./watcher --dir ./src --cmd "go test ./..." --debounce 200ms` works on Linux/Mac/Windows. Sound right?

*Why these questions: I need ARCHITECTURE.md to be sharp before I dispatch anything. Vague architecture means vague task briefs means drift. Five minutes of clarification now saves an hour of rework.*

**User:** Polling, foreground only, flags only, that v1 def is right.

**Main agent:**

> [drafts ARCHITECTURE.md from the template, fills in stack, structure, conventions, subsystems]
>
> Here's ARCHITECTURE.md. Take a look — particularly the Conventions section (errors, logging, concurrency model) and the Subsystems (watching, exec, CLI). Anything to change?

*[Shows the file. User reads, comments "looks good, but use slog not the old log package." Agent updates ARCHITECTURE.md.]*

**Main agent:**

> Updated. Now decomposing into tasks:
>
> [TASKS.md with 11 tasks: scaffolding, flag parsing, watcher loop, exec, debounce, wire-up, in-flight handling, signal handling, recursive watch, ignore patterns, README]
>
> Here's the queue. Task 005 (debounce) might be small enough to fold into 003; thoughts?

**User:** Keep them separate, debounce is its own concern. Otherwise looks good. Go.

**Main agent:**

```bash
python /skill/scripts/init_project.py --root .
```

> Memory initialized. Starting the loop.
>
> → Task 001: Project scaffolding. Dispatching...

*[Reads STATE.md and TASKS.md (both fresh — but reading anyway because that's the rule). Picks task 001 — no deps. Marks it `in-progress` in TASKS.md. Builds prompt: architecture excerpt is just the Stack, Structure, and Conventions sections. Relevant files: go.mod (new), cmd/watcher/main.go (new), README.md (new). Task description and acceptance from TASKS.md. Spawns sub-agent.]*

*[Sub-agent returns its 5-section response.]*

```bash
echo "<response>" | python /skill/scripts/parse_response.py --diff-out /tmp/task-001.patch
```

> ✓ Parsed cleanly.

```bash
python /skill/scripts/apply_diff.py --diff /tmp/task-001.patch --root . --allowed-files go.mod,cmd/watcher/main.go,README.md
```

> ✓ Applied. Backed up to .orchestrator/backup/20260101-143012.

*[Appends State update bullets to STATE.md under "### Task 001 — Scaffolding". Marks task 001 done in TASKS.md. Writes full exchange to .orchestrator/log/task-001.md.]*

> ✓ Task 001 done. Module: github.com/user/watcher. cmd/watcher/main.go skeleton in place.
>
> → Task 002: Flag parsing. Dispatching...

*[Loop continues. Tasks 002, 003, 004 finish in similar fashion. Each takes ~40-90 seconds. Status lines flow without permission requests.]*

---

### Mid-session: a snag

> → Task 005: Subprocess execution. Dispatching...

*[Sub-agent returns. Parser flags `valid: false` — missing State update section.]*

> Sub-agent omitted the State update section. Re-dispatching with format reminder.

*[Re-dispatch. Sub-agent returns properly. Parses clean.]*

> ✓ Task 005 done. exec.Run wraps subprocess with ctx cancellation.

*[Loop continues. Tasks 006, 007.]*

---

### Mid-session: an architectural suggestion

> → Task 008: README usage examples. Dispatching...

*[Sub-agent's Next task says: "Switch from polling to fsnotify for lower CPU usage and better latency."]*

> ⚠ Stopping the loop.
>
> Task 008 done (README examples in). But the sub-agent suggested an architectural change in its Next task:
>
> > "Switch from polling to fsnotify for lower CPU usage and better latency."
>
> This isn't a normal next-task — it would change the watching subsystem's design. Want to:
>
> (a) Update ARCHITECTURE.md to reflect this and queue tasks for the migration?
> (b) Note it as a future consideration but stay with polling for v1?
> (c) Discuss?

**User:** Yeah let's do it. The polling version was always going to be temporary.

**Main agent:**

> [updates ARCHITECTURE.md's Subsystems > Watching section to specify fsnotify; adds a note that the polling version is preserved with a build tag for fallback]
>
> [appends new tasks to TASKS.md: 012 (add fsnotify dep), 013 (replace poll.go with notify.go), 014 (preserve poll.go behind build tag)]
>
> Architecture amended. New tasks queued. Resuming.
>
> → Task 009: Recursive watch. Dispatching...

*[Loop continues. Tasks 009 through 014 run.]*

---

### Endgame

> ✓ Task 014 done. Polling preserved as poll_legacy.go behind `polling` build tag.
>
> All 14 tasks done. Summary:
> - CLI builds: `go build ./cmd/watcher`
> - Watches dir, runs cmd on file change, debounces 200ms default
> - Uses fsnotify (with polling fallback under build tag)
> - Recursive watching via --recursive flag
> - Handles SIGINT/SIGTERM gracefully
> - .watchignore support
> - README, CONTRIBUTING.md, MIT license
>
> Open Next-task suggestions worth your call:
> - Watch for new subdirs created at runtime (currently only watches at-startup tree)
> - Add a --command-template flag with `{file}` interpolation
>
> STATE.md is at 215 lines, well under compaction threshold. Logs in `.orchestrator/log/` (14 task transcripts, ~50KB).

---

## What this example illustrates

1. **Bootstrap is conversational.** Architecture and task list get user sign-off before any code.
2. **The loop is mechanical and quiet.** Status lines per task, no permission requests for routine work.
3. **Failures are recoverable, not theatrical.** Parser flagged a malformed response; re-dispatch fixed it; one short status line about it. No drama.
4. **Architecture changes surface to the user.** The fsnotify suggestion was an architecture amendment, not a normal next-task. The agent stopped, asked, then proceeded with the user's call.
5. **STATE.md grows but stays scannable.** Each task adds a small caveman section. Compaction not needed for a 14-task project.
6. **The endgame is a real summary, not just "all done."** It enumerates capabilities, surfaces deferred work, reports housekeeping numbers.

A real session is rarely this clean — there will be more re-dispatches, more architectural detours, more times you pause for hygiene. But this is the shape.
