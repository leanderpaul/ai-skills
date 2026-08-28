---
name: plan-orchestrator
description: Orchestrates execution of an already-approved implementation plan by breaking it into tasks, tracking state in a gitignored scratch-pad file, dispatching sonnet or opus sub-agents per task based on complexity, sending each task's diff through a code-review sub-agent with a bounded revise loop, and committing via caveman-commit. Takes an argument of 'serial' (default) or 'parallel' — parallel runs up to 5 tasks concurrently in separate git worktrees and integrates them back via rebase + fast-forward merge. Use whenever the user says "implement the plan", "execute this plan", "build out <approved feature>", "run the orchestrator", "/implement", or invokes /plan-orchestrator, and has a plan document or an already-agreed spec to build from. Do NOT use this for a single small edit — it exists to run multi-task implementations hands-off.
argument-hint: [path-to-plan-or-plan-text] [serial|parallel]
---

# Plan Orchestrator

Turns an approved plan into shipped, reviewed, committed code with the parent
session acting only as dispatcher and integrator — it never edits
implementation files itself.

## Invocation

```
/plan-orchestrator <path-to-plan-or-plan-text> [serial|parallel]
```

- First argument: path to a plan/spec file, or inline plan text if no file is
  given. This skill is plan-agnostic — it never assumes which feature it's
  building. If no plan is identifiable in the argument or the recent
  conversation, stop and ask the user for one rather than guessing.
- Second argument: `serial` (default) or `parallel`.

## Known limitations (read before running)

- **Effort level is a prompt instruction, not an API parameter.** There is no
  model-level "reasoning effort" dial exposed to sub-agent invocations. What
  this skill calls "high effort" is an explicit block of instruction text
  telling the sub-agent to reason through edge cases before writing code. Model
  choice (sonnet/opus) is the only lever backed by an actual model swap.
- **caveman-commit only generates a message.** It does not stage files, run
  `git commit`, or amend. This skill always does the `git add` + `git commit`
  itself using that message.
- **The orchestrator is the sole writer of the state file.** Sub-agents report
  results back to the orchestrator in their final message; they never edit the
  state file directly, even in parallel mode. This avoids concurrent writes
  clobbering each other.
- **Parallel mode assumes the tasks dispatched together don't touch the same
  files.** Decide this at decomposition time (see below). If two tasks are
  likely to conflict, keep them in the same serial group even in `parallel`
  mode.
- **Rebase conflicts stop the run.** The orchestrator does not attempt to
  resolve conflicts automatically. It reports the conflicting files and task
  to the user and waits.

## Step 0 — Set up the scratch-pad

```bash
mkdir -p scratch-pad
grep -qxF 'scratch-pad/' .gitignore 2>/dev/null || echo 'scratch-pad/' >> .gitignore
```

If `.gitignore` doesn't exist, create it with that one line. Do this before
anything else — the state file must never be able to land in git history.

## Step 1 — Load and decompose the plan

Read the plan. Break it into discrete tasks, each small enough for one
sub-agent to implement and commit as a single logical unit. For each task,
record:

- A short id and one-line description
- **Complexity tier** (see table below) — judge this yourself, from the scope
  of the change (number of files/modules touched, whether it's new logic vs.
  boilerplate, whether it involves concurrency/security/data-migration/public
  API surface, and how well-specified the plan already is for that piece).
  Be honest rather than defaulting everything to the cheapest tier.
- **Parallel-eligibility**: does this task touch files/modules that another
  task in the same batch also touches, or does it depend on another task's
  output? If yes to either, it is NOT parallel-eligible with that other task —
  put them in the same serial group regardless of the `parallel` argument.

| Tier | Signals | Model | Effort instruction |
|---|---|---|---|
| Low | Boilerplate, config, single well-specified function, no ambiguity | sonnet | Standard — implement directly per spec |
| Medium | Multiple files, some design judgment, moderate edge cases | sonnet | High — "Before writing code, list the edge cases and how you'll handle each, then implement." |
| High | New architecture/abstractions, concurrency, security-sensitive, data migrations, ambiguous or under-specified plan sections | opus | High — same instruction as Medium |

Write the initial state file to `scratch-pad/<plan-slug>.state.md` using the
schema in `references/state-file-format.md`. Every task starts as `pending`.

## Step 2 — Serial execution (default)

For each task in order:

1. Mark the task `in_progress` in the state file.
2. Dispatch the task to `plan-implementer-sonnet` or `plan-implementer-opus`
   (per its tier) with: the specific task description, the relevant slice of
   the plan, the effort instruction, and the repo's current state. The
   sub-agent implements the task and returns a summary of what it changed and
   why.
3. Mark the task `in_review`. Dispatch `plan-task-reviewer` with the diff (or
   list of changed files) and the task description. It uses the code-review
   skill if one is available in this environment (e.g. `engineering:code-review`
   or an equivalent locally installed skill); otherwise it performs the same
   review checks manually. It returns either `approved` or `changes_requested`
   with specific, actionable feedback.
4. **If `changes_requested`**: mark the task `revising`, send the review
   feedback back to the *same* implementer sub-agent from step 2 (same
   sub-agent type, fresh invocation, but include the original task + its own
   prior summary + the reviewer's feedback). It either fixes the issue or
   explains why the original implementation is correct (e.g. it was
   intentional to work around a flaky dependency, or it matches an explicit
   plan requirement the reviewer missed). Go back to step 3.
   - **Cap this at 2 revision rounds.** If still not approved after 2 rounds,
     mark the task `blocked`, write the full disagreement (reviewer's concern
     vs. implementer's justification) into the state file, and stop the run.
     Surface this to the user instead of guessing who's right.
5. Once approved: dispatch a request for a commit message to caveman-commit
   for the changed files, then run `git add` on exactly those files and
   `git commit -m "<message>"` yourself. Record the commit hash in the state
   file and mark the task `committed`.
6. Move to the next task.

## Step 3 — Parallel execution

Group tasks into parallel-eligible batches of at most 5 (see eligibility rule
in Step 1). Process batches one at a time; within a batch, run the following
concurrently per task:

1. Create a worktree and branch:
   ```bash
   git worktree add .worktrees/<task-id> -b impl/<task-id>-<slug> main
   ```
2. Symlink the scratch-pad in (it's gitignored, so `git worktree add` won't
   bring it along):
   ```bash
   ln -s "$(pwd)/scratch-pad" .worktrees/<task-id>/scratch-pad
   ```
3. Run that task's full implement → review → revise loop exactly as in Step 2
   (steps 2–5), scoped to that worktree, ending with a commit on its branch.
   The sub-agents report their outcome back to the orchestrator; the
   orchestrator updates the shared state file (still the sole writer).

Once every task in the batch has committed on its branch, integrate them back
into `main` **one at a time, in the orchestrator's own working copy** — see
`references/parallel-worktree-flow.md` for the exact rebase + fast-forward
commands and conflict-handling behavior. Then start the next batch, since
later batches should rebase onto the now-updated `main`.

After a branch is merged and its worktree removed, delete the branch too.

## Failure handling

- A sub-agent that errors out or can't complete a task: mark `blocked` in the
  state file with the error, stop dispatching new tasks from that point
  forward (finish/commit whatever is already `in_review` or later), and report
  to the user.
- Never mark a task `committed` without an actual commit hash to show for it.

## Reference files

- `references/state-file-format.md` — exact schema and example for the state
  file.
- `references/parallel-worktree-flow.md` — full git command sequence for
  worktree creation, per-task cleanup, rebase, and fast-forward merge,
  including what to do on conflict.
