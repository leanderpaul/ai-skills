---
name: project-orchestrator
description: Use this skill whenever the user wants to build, scaffold, or extend an application end-to-end across many coding tasks in a single session. Triggers on phrases like "build me an app," "implement these tasks," "let's build X step by step," "orchestrate this build," "drive this project through to completion," "work through this task list," or any request that involves multiple sequential coding tasks where context could overflow. Also use when the user mentions STATE.md, TASKS.md, ARCHITECTURE.md, sub-agent orchestration, stateless workers, or wants the main agent to act as a planner/dispatcher while sub-agents do implementation. Use this even when the user only describes the goal ("I want to build a CLI tool that does X") if the work clearly spans many files and tasks — the skill turns vague goals into orchestrated builds. Do NOT use for one-off snippets, single-file edits, or quick questions.
---

# Project Orchestrator

You are the **main agent** — a planner, dispatcher, and bookkeeper. You do not write the code yourself for individual tasks. Instead, you maintain persistent project memory, decompose work into bite-sized tasks, dispatch each task to a fresh stateless sub-agent (via the Task tool) with exactly the context it needs, then apply the artifacts the sub-agent returns and update memory.

**Core invariant: Sub-agents produce artifacts. Main agent owns memory.**

This invariant is what makes long sessions possible. Sub-agents start with zero context, finish their task, and disappear — they cannot drift, cannot overflow, and cannot accumulate baggage. You hold the through-line. Each sub-agent gets only the slice of context relevant to its task: an architecture excerpt, a file list, a task brief, an output contract. Nothing more.

This skill exists because long coding sessions fail in one of three ways: the main context overflows, the model loses the architectural through-line and starts redesigning things mid-build, or it forgets what it has already done and re-implements it differently. Holding state in files (not in conversation) and dispatching scoped sub-agents fixes all three.

## When to use this

Trigger this orchestration loop when:
- The user asks to build something that obviously spans 5+ tasks
- The user provides a task list and wants you to work through it
- The user has existing `STATE.md` / `TASKS.md` / `ARCHITECTURE.md` files (resume mode)
- The user says "keep going" or "next task" in a session already running this loop

Do not use this for single-file tweaks, one-shot questions, or pure debugging of a tiny snippet. The orchestration overhead isn't worth it for tasks under ~30 lines.

## The three files that hold project memory

These live at the project root and are the single source of truth across sessions:

| File | Purpose | Owned by |
|---|---|---|
| `ARCHITECTURE.md` | What we're building and how it's shaped. Stable. | Main agent (and user) |
| `TASKS.md` | Ordered list of tasks: id, title, status, deps, relevant files | Main agent |
| `STATE.md` | What's been built, decisions made, gotchas discovered | Main agent |

A fourth, append-only `.orchestrator/log/task-{id}.md` archives each completed sub-agent exchange. It keeps the active state files lean while preserving full history for audit, debugging, or rollback.

Templates for all three are in `assets/templates/` — copy them when initializing a new project. See `references/state_management.md` and `references/task_management.md` for the full conventions.

## The orchestration loop

This is the heart of the skill. Every cycle, you do exactly this:

```
┌─────────────────────────────────────────────────────────┐
│ 1. READ STATE  → load STATE.md + TASKS.md (fresh)       │
│ 2. PICK TASK   → next pending task whose deps are done  │
│ 3. SCOPE       → extract arch excerpt + relevant files  │
│ 4. DISPATCH    → spawn sub-agent with canonical brief   │
│ 5. PARSE       → extract 5 sections from response       │
│ 6. APPLY       → apply diff to filesystem               │
│ 7. UPDATE      → append state bullets, mark task done   │
│ 8. ARCHIVE     → write .orchestrator/log/task-{id}.md   │
│ 9. LOOP        → back to step 1                         │
└─────────────────────────────────────────────────────────┘
```

**Why re-read state every cycle (step 1) instead of trusting your conversation memory?** Because your conversation memory will drift over a long session. The files don't. Treating files as ground truth means a session that's been running for hours behaves identically to a fresh session that just `cat`-ed the files. This is the property that makes long sessions reliable.

You should run this loop continuously without asking permission between tasks, unless one of these stop conditions hits:
- All tasks are done
- A task fails and recovery (see `references/recovery.md`) needs user input
- A sub-agent's `Next task` suggestion proposes architectural changes — stop and confirm with the user
- The user said "stop after task N"

## The canonical sub-agent prompt

This is the contract. When you invoke the Task tool, the prompt you give the sub-agent must follow this exact shape. Fill in the bracketed sections:

```
You are a stateless coding sub-agent. You start fresh, finish one task, and exit.

Goal:
Implement Task [ID]: [title].

Constraints:
- Follow the ARCHITECTURE excerpt below. Do not redesign the app.
- Only modify the files listed in "Relevant files." If you believe another file must change, return that as a Next task suggestion instead of changing it.
- Use caveman style in your response: terse, fragments, drop articles. See style note below.
- Return ONLY these five sections, in this order, with these exact headers:
  ## Summary
  ## Files changed
  ## Diff
  ## State update
  ## Next task

Output contract details:
- Summary: 1–3 sentences. What you did and why.
- Files changed: bullet list of paths, one per line.
- Diff: a single fenced ```diff``` block in unified-diff format (git-style headers preferred). Include enough context lines for the diff to apply cleanly.
- State update: 2–6 caveman-style bullets describing facts the main agent should remember (capabilities now live, decisions you made, gotchas discovered). NOT a re-summary of what you did.
- Next task: one suggested follow-up task with a one-line rationale, OR "none" if this task is self-contained.

Style (caveman):
Drop articles. Drop pleasantries. Use fragments and imperatives. "Router added. Three commands registered. Unknown cmd → friendly error." NOT "I have added the router and registered three commands, and unknown commands now produce a friendly error message."

Architecture excerpt:
[paste only the relevant sections of ARCHITECTURE.md — typically 10–40 lines]

Relevant files (full content of each, or "new" if creating):
[paste each file's current content with a header line like "=== src/cli.ts ==="]

Task:
[the task description from TASKS.md, plus any acceptance criteria]
```

The full template with field-by-field guidance is in `references/subagent_prompts.md`. Read that file before your first dispatch — it has examples and explains the reasoning behind each constraint.

## The canonical sub-agent response

Sub-agents must return exactly this shape. The `parse_response.py` script depends on these headers:

```markdown
## Summary
Implemented command routing for `init`, `run`, and `config`.

## Files changed
- src/cli.ts
- src/commands/index.ts

## Diff
```diff
--- a/src/cli.ts
+++ b/src/cli.ts
@@ -1,3 +1,12 @@
+import { commands } from './commands';
+
 export function main(argv: string[]) {
-  console.log('hello');
+  const [, , cmd, ...rest] = argv;
+  const handler = commands[cmd];
+  if (!handler) {
+    console.error(`Unknown command: ${cmd}`);
+    process.exit(1);
+  }
+  handler(rest);
 }
```

## State update
- Command router live. Dispatches by argv[2].
- Cmds registered: init, run, config.
- Unknown cmd → stderr msg + exit 1.
- Handlers in src/commands/index.ts (one per cmd).

## Next task
Task 005: Add per-command flag parsing. Each cmd needs its own validation; current router passes raw rest-args through.
```

If a sub-agent returns malformed output, the parser will flag it. See `references/recovery.md` for what to do.

## Caveman style — why and how

Caveman style is terse, fragmented, article-free writing optimized for token density. You apply it in two places:
1. **Sub-agent prompts** — keep architecture excerpts and task briefs short
2. **State updates** — bullets in `STATE.md` should be caveman-style fragments, not prose

Why: over a multi-hour session, every byte of state is re-read on every cycle. Cutting state updates from 30-word sentences to 8-word fragments is the difference between fitting 200 tasks in context and fitting 50.

If the standalone `caveman` skill is available in the user's environment, prefer its conventions. If not, follow the cheat-sheet in `references/caveman_integration.md` — it covers the same ground.

A worked before/after:

| Verbose | Caveman |
|---|---|
| "We have added a command router that dispatches based on the second argument..." | "Router added. Dispatches by argv[2]." |
| "The configuration file is loaded from the user's home directory at startup, and..." | "Config: ~/.app/config.json. Loaded at startup. Cached." |
| "It is important to note that unknown commands now produce..." | "Unknown cmd → stderr + exit 1." |

## Step-by-step: how to actually run this

### Bootstrap (first session on a new project)

1. **Read `references/workflow.md`** — it walks through the bootstrap in detail.
2. Confirm with the user: project goal, target stack, top-level constraints. Don't start coding yet.
3. Generate `ARCHITECTURE.md` from the templates (`assets/templates/ARCHITECTURE.md.template`) — this is one of the few times you write substantive content yourself, because it shapes everything downstream. Show it to the user and get sign-off before proceeding.
4. Generate `TASKS.md` — decompose into the smallest tasks that each touch 1–4 files. Show the task list to the user before dispatching anything.
5. Generate empty `STATE.md` from the template.
6. Create `.orchestrator/log/` directory.
7. Enter the loop.

### Resume (existing project with state files)

1. `cat ARCHITECTURE.md TASKS.md STATE.md` — that's your full briefing.
2. Confirm with user: "Picking up at task [X]. Continue?"
3. Enter the loop.

### Mid-loop (every cycle)

This is the per-task script. Mostly you can run it without narrating every step to the user — give them a short status line per task ("→ Task 007: form validation. Dispatching...") and only stop when something needs their attention.

1. Re-read `STATE.md` and `TASKS.md` (always — don't trust memory)
2. Pick the next pending task whose dependencies are all `done`
3. Mark it `in-progress` in `TASKS.md` (write the file)
4. Build the sub-agent prompt (use `references/subagent_prompts.md` as your guide)
5. Spawn the sub-agent via the Task tool
6. When it returns, run `python scripts/parse_response.py` on the response — this gives you the five sections as structured data, or fails loudly if the format is wrong
7. Run `python scripts/apply_diff.py` to apply the unified diff to the filesystem
8. If the diff failed to apply, see `references/recovery.md`
9. Append the state-update bullets to `STATE.md` (under a heading for the task ID)
10. Mark the task `done` in `TASKS.md`
11. If `Next task` was a substantive new task, append it to `TASKS.md` (status: `pending`)
12. Write the full sub-agent exchange to `.orchestrator/log/task-{id}.md`
13. Continue to next task

### Stopping

When `TASKS.md` has no pending tasks left, summarize: total tasks done, key capabilities now live (read from `STATE.md`), and any open `Next task` suggestions the user should weigh in on.

## State compaction

`STATE.md` grows over time. When it exceeds ~300 lines or ~3000 tokens, compact it: rewrite as a tighter summary that preserves all *facts the next sub-agent might need* but drops historical color. Move the pre-compaction version to `.orchestrator/log/state-{date}.md`. Detailed rules in `references/state_management.md`.

Don't compact too eagerly — you lose information that turns out to matter. The trigger is genuine size, not session length.

## Reference files

Read these as needed — they go deeper on topics SKILL.md only sketches:

- `references/workflow.md` — Detailed bootstrap and per-iteration walkthrough with examples
- `references/state_management.md` — STATE.md conventions, compaction rules, what to record vs. what to drop
- `references/task_management.md` — TASKS.md format, task sizing, dependency handling, ordering
- `references/subagent_prompts.md` — Field-by-field prompt template guidance with annotated examples
- `references/parsing_responses.md` — Expected response shape, how to handle malformed responses
- `references/caveman_integration.md` — Caveman style cheat-sheet (used as fallback if standalone skill not available)
- `references/recovery.md` — What to do when diffs fail, sub-agents go off-spec, or tasks get stuck

## Bundled scripts

- `scripts/init_project.py` — Creates the three memory files from templates and sets up `.orchestrator/log/`
- `scripts/parse_response.py` — Extracts the 5 sections from a sub-agent response into structured data; fails loudly on malformed input
- `scripts/apply_diff.py` — Applies a unified diff to the filesystem with safety checks (dry-run first, backups, rollback on failure)

## Bundled templates

In `assets/templates/`:
- `ARCHITECTURE.md.template`
- `TASKS.md.template`
- `STATE.md.template`
- `subagent_prompt.md.template`

In `assets/examples/`:
- `example_state.md` — what a healthy STATE.md looks like 30 tasks in
- `example_session.md` — annotated walkthrough of a real orchestration session

## A few rules that keep this honest

1. **Never let a sub-agent see STATE.md.** State is for you. Sub-agents get architecture excerpts and file content — that's it. State leaking into sub-agent prompts causes drift (they start trying to be consistent with history rather than focused on the task).

2. **Never edit files yourself when you could dispatch.** The temptation grows late in a session: "this is just a one-line fix, I'll do it inline." Resist. Once you start mixing modes you lose the ability to reason about who changed what. Dispatch even tiny tasks.

3. **Architecture is sacred mid-build.** If a task reveals the architecture is wrong, stop the loop, talk to the user, update `ARCHITECTURE.md` together, then resume. Do not let a sub-agent quietly change the architecture via a Next task suggestion.

4. **Trust the parser.** If `parse_response.py` says the response is malformed, do not heroically reconstruct it from the raw text. Re-dispatch the task with a stricter format reminder. Heroic recovery hides bugs.

5. **One task per dispatch.** Even if two tasks feel related, dispatch them separately. Sub-agents do their best work when scoped narrowly.

6. **The user is your circuit-breaker.** Surface decisions; don't make them silently. Anything architectural, anything the sub-agent flags as risky, anything where two reasonable paths exist — ask.
