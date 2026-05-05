# Recovery: When Things Go Wrong

The orchestration loop runs mostly mechanically, but five things can go wrong. This file covers each, with a triage decision tree.

## 1. Sub-agent response failed to parse

`parse_response.py` returned `valid: false`.

### Triage

| Warning | Action |
|---|---|
| `"No section headings found"` | Re-dispatch with stricter format reminder |
| `"Missing required section: 'X'"` | Re-dispatch with reminder; mention the missing section by name |
| `"Diff section: expected ```diff fenced block"` | Re-dispatch; emphasize fence with `diff` language tag |
| Sections all present but out of order | Use the data anyway; parser warned but accepted |

### How to re-dispatch

Build a new prompt that:
1. Has the same Goal, Constraints, Architecture excerpt, Relevant files, Task as before
2. Prepends a one-line note about the previous failure:

```
NOTE: A previous attempt at this task returned a response missing the 'State update' section. Please return ALL FIVE sections in order: Summary, Files changed, Diff, State update, Next task. Nothing before the first heading.
```

Don't reference the previous attempt's content — sub-agents are stateless, the previous attempt didn't happen from their perspective.

### When to escalate

If a second re-dispatch also fails:
- The task may be too vague — surface to user, ask for clarification
- The task may be too big — split it
- The architecture excerpt may be misleading the sub-agent — review and tighten

## 2. Diff failed to apply

`apply_diff.py` returned a non-zero exit code. The patch didn't apply cleanly.

### Triage

| Cause | Detection | Action |
|---|---|---|
| Sub-agent worked from stale file content | Patch references lines that don't exist in current file | Re-dispatch; ensure the Relevant files section had the latest content |
| Diff has wrong path (e.g., a/foo vs foo) | Apply error mentions path | apply_diff.py has a `--strip-prefix` flag; try it. If still fails, re-dispatch. |
| File listed as `(new)` but already exists | Patch tries to create existing file | Either the task is duplicate (mark done with no-op note) or there's a real conflict (surface to user) |
| Sub-agent modified files outside the listed set | Patch touches paths not in `files_changed` | Reject the diff. Re-dispatch with reminder of "only modify listed files" rule. |
| Conflict with concurrent edit | Rare in single-user single-session use | Re-dispatch with current file content |

### apply_diff.py safety rails

The script does the following before applying:

1. **Dry-run first** (`patch --dry-run` or equivalent). If dry-run fails, nothing is touched.
2. **Backup affected files** to `.orchestrator/backup/{timestamp}/` before applying.
3. **Apply.** If apply fails partway, restore from backup.
4. **Diff-vs-listed check.** Verifies the patch only touches files in `files_changed`. Aborts if not.

This means a failed apply leaves your filesystem in the pre-task state. Safe to retry.

### When to escalate

If the same task fails to apply twice with different sub-agent runs:
- The Relevant files block may be wrong (paths off, content stale)
- The architecture excerpt may be encouraging changes outside the file set
- The task may be wrong (asking for changes that conflict with current code)

Surface to the user with the patch and the apply error.

## 3. Sub-agent went off-spec (different problem from parsing failure)

The response parsed, but the content is wrong: it modified files not listed, redesigned something the architecture forbade, or its diff is dramatically larger than the task warranted.

### Detection

After parsing but before applying:

- Compare `files_changed` against the task's `relevant_files`. Any extras → off-spec.
- If diff is over 200 lines for a task you sized as ~50 lines, the sub-agent probably overreached.
- If State update mentions "I refactored X" or "redesigned Y" — off-spec.

### Action

Reject the diff. Re-dispatch with a stricter prompt:

```
NOTE: A previous attempt modified files outside the listed set: [list]. Only modify the files listed under "Relevant files." If you believe other changes are needed, return them as Next task suggestions instead of making them yourself.
```

Don't apply an off-spec diff "because it works." It pollutes STATE.md, breaks the through-line, and makes the next task harder.

## 4. Sub-agent suggests architectural changes

In its `Next task` field, the sub-agent says something like "We should switch from polling to fsnotify" or "Auth needs to be rewritten as middleware-per-route instead of global."

### Why this matters

These are not next tasks; they are architecture amendments. If you queue them as tasks and dispatch them, you've let a sub-agent quietly change ARCHITECTURE.md by proxy. The codebase drifts from the documented architecture; future sub-agents see one architecture in their excerpt and a different one in the code; everything degrades.

### Action

**Stop the loop.** Surface to the user:

```
Task 008 completed. Sub-agent suggested an architectural change:

> Switch from polling to fsnotify for lower CPU and better latency.

This isn't a normal next-task — it would change the watching subsystem's design. Want to:
(a) Update ARCHITECTURE.md to reflect this and queue tasks for the migration?
(b) Note it as a future consideration but stay with polling for now?
(c) Discuss?
```

Wait for the user's call. Then either update ARCHITECTURE.md and proceed, or note the suggestion in STATE.md under a "Considered but deferred" section and move on.

## 5. The whole session is degrading

You notice: STATE.md is growing too fast, sub-agent responses are getting fluffier, dispatches are taking longer, you're escalating more often.

### Diagnose

- **STATE.md > 300 lines or > 3000 words?** → compact (see `references/state_management.md`)
- **Architecture excerpts averaging > 40 lines?** → ARCHITECTURE.md is too verbose; tighten it
- **Tasks averaging > 100 lines of diff?** → tasks are too big; future tasks should be split
- **Sub-agents asking for clarification more often?** → check whether you're feeding them STATE.md by accident, or whether tasks have gotten vaguer

### Action

Pause the loop. Spend 5–10 minutes on hygiene:
- Compact STATE.md
- Tighten any verbose ARCHITECTURE.md sections (rewrite, don't append)
- Re-read upcoming TASKS.md entries; split anything that looks too big

Then resume. Hygiene pauses pay back many-fold.

## A general principle: surface early

The orchestration loop's job is to be unattended-but-trustworthy. When something goes wrong, the temptation is to fix it silently and keep moving so the user doesn't lose momentum. Resist this for anything that looks like a recurring or systematic issue.

Better:
- One-off transient (parser flagged it, re-dispatch fixed it): silent, status line.
- Recurring or unclear: surface, even at the cost of breaking flow.

The user's trust in the orchestrator depends on the orchestrator being honest about its limits. Hidden recoveries that turn out to have been wrong destroy that trust faster than visible pauses ever will.
