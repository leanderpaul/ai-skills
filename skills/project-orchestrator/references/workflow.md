# Workflow: Bootstrap and Per-Iteration

This file walks through the orchestration process in detail. SKILL.md sketches it; this expands every step with worked examples.

## Phase 1: Bootstrap a new project

You're called into a session where the user wants to build something but no `ARCHITECTURE.md` / `TASKS.md` / `STATE.md` exist yet.

### Step 1.1: Understand the goal (5–10 minutes of conversation, no code)

Don't start writing files yet. You need:

- **What is being built?** One-sentence product description.
- **What stack?** Language, framework, key libraries. If the user is unsure, suggest a sensible default and confirm.
- **What runtime constraints?** Browser? Node? Mobile? Offline? Single binary? Library?
- **Hard constraints?** Anything non-negotiable (must use Postgres, must be a single file, must run on Lambda, must not depend on cloud services, must be MIT-licensable...)
- **Definition of "done" for v1?** What does the smallest useful version look like?

Ask these as a focused batch, not one at a time. Be concise. If the user already gave you most of this in their opening message, just confirm the gaps.

### Step 1.2: Generate ARCHITECTURE.md

Read `assets/templates/ARCHITECTURE.md.template`. Fill it in based on the conversation. Aim for something a sub-agent can quote a 10–40 line excerpt from and understand "where does my work fit." Sections that pull their weight:

- One-paragraph product description
- Stack and runtime
- High-level structure (modules / layers / file tree at a directory level)
- Data shapes / key types (if relevant)
- Cross-cutting conventions (naming, error handling, logging, state management approach)
- What's explicitly out-of-scope for v1

Keep it under 200 lines. Architecture documents that get long get ignored.

Show it to the user. Wait for sign-off. This is the only document you write substantively; everything else is dispatched.

### Step 1.3: Generate TASKS.md

Decompose the build into tasks. Read `references/task_management.md` for the format and sizing rules. The short version:

- Each task should touch 1–4 files
- Each task should be independently dispatchable (sub-agent gets the brief and can finish without asking questions)
- Tasks have IDs (`001`, `002`, ...), titles, status, deps, and a relevant_files list
- Order matters: foundational tasks (types, scaffolding, config loading) come before features

Show the task list to the user. Expect them to reorder, split, or drop tasks. This conversation is cheap and pays back hugely later.

### Step 1.4: Initialize STATE.md and the log directory

```bash
python /path/to/skill/scripts/init_project.py --root .
```

This copies the empty `STATE.md` template and creates `.orchestrator/log/`.

### Step 1.5: Confirm and enter the loop

Show the user: "Memory initialized. ARCHITECTURE.md, TASKS.md, STATE.md ready. 12 tasks queued. Start dispatching?"

When they say go, enter Phase 3.

## Phase 2: Resume an existing project

The user comes in mid-build. Files exist.

### Step 2.1: Read the three memory files

```bash
cat ARCHITECTURE.md TASKS.md STATE.md
```

That's your full briefing. You don't need conversation history.

### Step 2.2: Sanity-check

Is there a task currently `in-progress`? If yes, something stopped mid-cycle. Check `.orchestrator/log/task-{that-id}.md` to see what happened. Either resume it (if the diff was applied but state wasn't updated) or roll it back to `pending` (if the diff never applied).

Are there pending tasks with unmet dependencies? That's normal. Just pick the next one whose deps are met.

### Step 2.3: Confirm with user

"I see 18 tasks done, 6 pending. Next up is task 019: 'Add user profile page.' Continue?"

When they confirm, enter Phase 3.

## Phase 3: The per-iteration loop

This runs once per task. It should feel mechanical because it is.

### Step 3.1: Re-read state (every cycle, no exceptions)

```bash
cat STATE.md TASKS.md
```

Yes, even if you "just read it" two minutes ago. Files are truth; conversation memory drifts.

### Step 3.2: Pick the next task

Scan `TASKS.md` for the first task with status `pending` whose dependencies are all `done`. If multiple are eligible, pick the one with the lowest ID.

If nothing is eligible (all pending tasks are blocked), surface that to the user — the dependency graph has a problem.

### Step 3.3: Mark the task in-progress

Edit `TASKS.md`: change that task's status to `in-progress`. Save the file. (This is the only task-mutation that happens before the dispatch — so if the session crashes, the next session knows what was being worked on.)

### Step 3.4: Build the architecture excerpt

Open `ARCHITECTURE.md`. Pull only the sections relevant to this task. Typical excerpts are 10–40 lines. Don't paste the whole thing — sub-agents do better with focused context.

Heuristic: include the "structure" section always (so the sub-agent knows where files live), plus any sections directly mentioned by the task. Skip out-of-scope warnings unless the task is in a tempting adjacent area.

### Step 3.5: Build the relevant-files block

For each file in the task's `relevant_files` list:

- If the file exists, read it and include the full content with a header `=== path/to/file ===`
- If the file is new, mark it `=== path/to/file (new) ===` and include nothing else

Don't summarize file contents. Sub-agents need the exact current state to produce a clean diff.

If a relevant file is huge (>500 lines), you have a choice: include it fully (safest), or include only the relevant portion with a note ("=== src/big.ts (excerpt: lines 200–280) ==="). Excerpting risks the sub-agent making changes elsewhere in the file blindly. Default to fully including unless tokens are genuinely tight.

### Step 3.6: Compose the prompt

Use the canonical template from `references/subagent_prompts.md`. The structure is fixed; you fill in the variable parts:

- `[ID]` → task ID
- `[title]` → task title
- Architecture excerpt → from step 3.4
- Relevant files → from step 3.5
- Task → from `TASKS.md` (description + acceptance criteria)

Apply caveman style to the architecture excerpt and task description if you have room. Don't paraphrase the user's exact requirements — those should be quoted.

### Step 3.7: Dispatch

Invoke the Task tool with the composed prompt. The sub-agent runs to completion and returns its response.

### Step 3.8: Parse the response

```bash
echo "<response text>" | python /path/to/skill/scripts/parse_response.py
```

This validates the response shape and extracts the five sections as JSON. If parsing fails:

- Don't try to fix it yourself
- See `references/recovery.md` — usually you re-dispatch with a stricter format reminder

### Step 3.9: Apply the diff

```bash
python /path/to/skill/scripts/apply_diff.py --diff-file /tmp/last_diff.patch --project-root .
```

The script does:
1. Dry-run the diff against the working tree
2. If clean, back up affected files to `.orchestrator/backup/{timestamp}/`
3. Apply
4. If anything fails, restore from backup

If the diff doesn't apply cleanly: the sub-agent likely worked from stale file content (rare, but happens if you skipped step 3.5 or excerpted incorrectly). See `references/recovery.md`.

### Step 3.10: Update STATE.md

Open `STATE.md`. Append a new section under a heading for this task:

```markdown
### Task 007 — Form validation
- Validators in src/lib/validators.ts.
- Email, URL, required checks. Composable.
- Errors: {field: msg} shape. Consumed by form components.
- Limit: no async validation yet (next task).
```

Use the `State update` bullets from the sub-agent's response, lightly edited if needed for clarity. Keep them caveman-style.

### Step 3.11: Mark the task done

Edit `TASKS.md`: change status from `in-progress` to `done`. If the sub-agent's `Next task` suggestion is a substantive new task (not just "consider X" handwaving), append it to `TASKS.md` with status `pending`.

### Step 3.12: Archive

Write the full sub-agent prompt + response to `.orchestrator/log/task-{id}.md`. This is your audit trail — never look at it during normal operation, but it's invaluable when debugging "why did the codebase end up like this?"

### Step 3.13: Status line and continue

Print one short line for the user:

```
✓ Task 007 done. Form validators ready. Next: 008 (form submission).
```

Then loop back to step 3.1 immediately. Don't ask permission per task. The user told you to run; run.

## When to stop the loop

- All tasks `done` → summarize and exit (see SKILL.md "Stopping" section)
- A diff failed and recovery needs user input
- A sub-agent's `Next task` proposes architectural changes (e.g., "we should switch from REST to GraphQL") — stop and surface
- The user interrupted

Otherwise: keep going. The whole point of this skill is unattended-but-trustworthy progress.

## A complete worked example

User: "Build me a CLI tool that watches a directory and runs a command when files change. Single binary, Go, MIT-licensable."

You (bootstrap):

1. **Goal questions** — confirm: Go, single binary, MIT, no daemon mode for v1, polling-based watching is fine for now (cross-platform), config via flags only.
2. **ARCHITECTURE.md** — drafted: cmd/watcher/main.go entry, internal/watch/ for watching logic, internal/exec/ for subprocess management, no external deps beyond stdlib + spf13/cobra. Show to user. They approve.
3. **TASKS.md** — drafted 11 tasks: scaffolding, flag parsing, watcher loop, exec wrapping, debouncing, signal handling, README, etc. Show to user. They split task 5 into two and reorder one. Save.
4. **STATE.md** — initialized empty.

Now the loop:

```
→ Task 001: Project scaffolding. Dispatching...
✓ Task 001 done. go.mod created. main.go skeleton. Next: 002.

→ Task 002: Flag parsing. Dispatching...
✓ Task 002 done. cobra wired. --dir, --cmd, --debounce flags. Next: 003.

→ Task 003: File watcher loop. Dispatching...
✓ Task 003 done. Polling watcher in internal/watch. 200ms default. Next: 004.

[... continues for 11 tasks, ~25 minutes ...]

✓ All 11 tasks done. Summary:
  - CLI tool builds cleanly: `go build ./cmd/watcher`
  - Watches dir, runs cmd on change, debounces 200ms default
  - Handles SIGINT cleanly, kills child process
  - README with usage examples
  
  Open Next-task suggestions worth considering:
  - Switch from polling to fsnotify for lower CPU (Task 12 suggested by sub-agent on 003)
  - Add --recursive flag (Task 13 suggested by sub-agent on 005)
```

That's the shape. Tight, mechanical, traceable.
