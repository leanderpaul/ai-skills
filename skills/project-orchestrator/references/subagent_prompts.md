# Sub-agent Prompts

The prompt you pass to the Task tool is a contract. This file explains the canonical template field-by-field, with examples and reasoning.

## The full template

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
- State update: 2–6 caveman-style bullets describing facts the main agent should remember (capabilities now live, decisions made, gotchas discovered). NOT a re-summary of what you did.
- Next task: one suggested follow-up task with a one-line rationale, OR "none" if this task is self-contained.

Style (caveman):
Drop articles. Drop pleasantries. Use fragments and imperatives. "Router added. Three commands registered. Unknown cmd → friendly error." NOT "I have added the router and registered three commands, and unknown commands now produce a friendly error message."

Architecture excerpt:
[10–40 line excerpt from ARCHITECTURE.md]

Relevant files (full content of each, or "(new)" if creating):
[Each file with header line "=== path/to/file ==="]

Task:
[Description and acceptance criteria from TASKS.md]
```

## Field-by-field

### Goal

One line. Task ID + title. Don't elaborate here — elaboration belongs in "Task" at the bottom. The goal line is for orientation.

> Goal:
> Implement Task 007: Add form validation.

### Constraints

The four bullets are non-negotiable and apply to every task. Don't add task-specific constraints here — those go in the Task section. Keep the constraints block stable so sub-agents recognize the shape and follow it reliably.

### Output contract details

Spell out exactly what each of the five sections contains. This is repetition with the headers above, but the repetition matters: it prevents a sub-agent from inventing a sixth section, dropping the diff, or reformatting State update as prose.

The most common failure mode is sub-agents merging Summary and State update — they're different audiences. Summary is "what I did, for the human reading the log." State update is "what the next sub-agent needs to know to do its work." Spell this out.

### Style note

The caveman example is short on purpose — long style guides get skimmed. The before/after pair is enough for a sub-agent to pattern-match.

### Architecture excerpt

Paste only the sections of ARCHITECTURE.md that bear on this task. Always include:
- The "structure" or "layout" section (sub-agent needs to know where files live)
- Any sections about the subsystem being touched
- Any conventions sections relevant to the task (error handling, logging, naming)

Skip:
- Out-of-scope sections (unless the task is in a tempting adjacent area, in which case include them as guardrails)
- Sections about other unrelated subsystems

If your excerpt would be more than 40 lines, you're probably either pasting too much or the task is too broad. Either trim, or split the task.

#### Excerpt example

For a "Add form validation" task in a web app:

```
Architecture excerpt:

## Structure
- src/lib/        — pure utility modules, no React imports
- src/components/ — React components
- src/pages/      — route components, one per route

## Conventions
- Errors: typed Result<T, E> from src/lib/result.ts. No throws across module boundaries.
- Pure logic separates from React. Validators, transformers, parsers all live in src/lib/.

## Forms
- React Hook Form for state.
- Validation logic lives in src/lib/validators/, not inline in components.
- Error display: components consume {field: msg} maps from validators.
```

That's 11 lines. The sub-agent now knows: where to put validator code, how errors flow, what the consumer expects.

### Relevant files

For each file in the task's `relevant_files`:

- **Existing files:** include the full current content, with header `=== path/to/file ===`
- **New files:** include just the header `=== path/to/file (new) ===`

Why full content, not summaries? Because the sub-agent's diff has to apply against exact content. A summary saves tokens but breaks `apply_diff.py`.

If a file is huge (>500 lines) and only a small part is relevant, you can excerpt with a line range — but mark it clearly:

```
=== src/big.ts (excerpt: lines 200–280, full file is 850 lines) ===
[content]
```

The sub-agent should not modify outside the excerpted range without explicit instruction. This is a risk; default to full files unless tokens are genuinely tight.

### Task

The task description and acceptance criteria from TASKS.md, verbatim. Don't paraphrase the user's exact requirements here — quote them. You can prepend a one-line caveman expansion if the desc is terse:

```
Task:
Add form validation. Validators in src/lib/validators/. Email, URL, required.
Composable. Errors as {field: msg} maps. Tests in same dir, _test.ts suffix.

Acceptance:
- src/lib/validators/email.ts exports validate(value) → Result<string, string>
- Same shape for url, required
- combine(...validators) helper for chaining
- Test file per validator, ≥3 cases each
```

## Common prompt mistakes

### 1. Letting STATE.md leak into the prompt

The biggest failure mode. Sub-agents who see STATE.md try to be consistent with all of project history rather than focusing on the task. They start hedging, asking, redesigning. Architecture excerpt + relevant files + task — that's it.

### 2. Asking the sub-agent to "use its judgment"

Sub-agents do worst when given open-ended judgment calls. If the task is genuinely ambiguous, resolve it in TASKS.md before dispatching, or ask the user.

### 3. Referencing the previous sub-agent's output

"Like task 005 did with the auth module, do similar for..." The sub-agent didn't see task 005. State the contract directly: "Add a middleware that validates the JWT in `Authorization: Bearer <token>`..."

### 4. Putting acceptance criteria in the constraints

Constraints are about how to work (don't redesign, only modify listed files). Acceptance is about what to deliver. Keep them separate or sub-agents conflate them.

### 5. Forgetting the (new) marker

If a task creates a file but you list it in Relevant files without `(new)` and without content, the sub-agent might assume it exists and try to diff against an empty implicit file — leading to diff hunks that don't apply.

## Dispatching: invoking the Task tool

When you call the Task tool, the prompt above goes in the prompt argument. You may want to set:

- A short, descriptive task title for the tool's UI (e.g., "Task 007: validators")
- A reasonable max-turn budget (most tasks finish in 1 turn; allow 2–3 in case the sub-agent self-checks)

If your environment lets the sub-agent use tools (file read, bash), it might also explore the codebase. That's fine — the relevant_files block plus exploration usually beats relevant_files alone for trickier tasks. But: don't rely on exploration to substitute for a clean architecture excerpt. Explorers still need the lay of the land.

## A complete example prompt

Imagine task 007 "Add form validation." Here's the full prompt:

```
You are a stateless coding sub-agent. You start fresh, finish one task, and exit.

Goal:
Implement Task 007: Add form validation.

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
- State update: 2–6 caveman-style bullets describing facts the main agent should remember (capabilities now live, decisions made, gotchas discovered). NOT a re-summary of what you did.
- Next task: one suggested follow-up task with a one-line rationale, OR "none" if this task is self-contained.

Style (caveman):
Drop articles. Drop pleasantries. Use fragments and imperatives. "Router added. Three commands registered. Unknown cmd → friendly error." NOT "I have added the router and registered three commands, and unknown commands now produce a friendly error message."

Architecture excerpt:

## Structure
- src/lib/        — pure utility modules, no React imports
- src/components/ — React components
- src/pages/      — route components

## Conventions
- Errors: typed Result<T, E> from src/lib/result.ts. No throws across module boundaries.
- Pure logic separates from React.

## Forms
- React Hook Form for state.
- Validation logic in src/lib/validators/, not inline in components.
- Error display: components consume {field: msg} maps from validators.

Relevant files:

=== src/lib/result.ts ===
export type Result<T, E> =
  | { ok: true; value: T }
  | { ok: false; error: E };

export const ok = <T>(value: T): Result<T, never> => ({ ok: true, value });
export const err = <E>(error: E): Result<never, E> => ({ ok: false, error });

=== src/lib/validators/email.ts (new) ===

=== src/lib/validators/url.ts (new) ===

=== src/lib/validators/required.ts (new) ===

=== src/lib/validators/index.ts (new) ===

=== src/lib/validators/email.test.ts (new) ===

=== src/lib/validators/url.test.ts (new) ===

=== src/lib/validators/required.test.ts (new) ===

Task:
Add form validation. Validators in src/lib/validators/. Email, URL, required.
Composable. Errors as {field: msg} maps. Tests in same dir, .test.ts suffix.

Acceptance:
- email.ts, url.ts, required.ts each export validate(value: string) → Result<string, string>
- index.ts exports a combine(...validators) helper that runs validators in order, returns first err
- Each validator has a .test.ts with ≥3 cases (valid, invalid, edge)
```

That's the full shape. Cleanly scoped, sub-agent has everything it needs, no leakage.
