# Parsing Sub-agent Responses

Sub-agents return text in the canonical 5-section format. Your job is to extract those sections as structured data, validate the shape, and pass them to the apply/update steps. The `parse_response.py` script does this; this file explains the contract and what to do when parsing fails.

## Expected shape

Exactly five top-level sections, in order, with these exact headings:

```
## Summary
[1–3 sentences]

## Files changed
- path/one
- path/two

## Diff
```diff
[unified diff]
```

## State update
- bullet
- bullet

## Next task
[one task suggestion or "none"]
```

## What the parser extracts

`scripts/parse_response.py` reads a sub-agent response from stdin or a file and emits JSON:

```json
{
  "summary": "Implemented command routing for init, run, and config.",
  "files_changed": [
    "src/cli.ts",
    "src/commands/index.ts"
  ],
  "diff": "--- a/src/cli.ts\n+++ b/src/cli.ts\n@@ -1,3 +1,12 @@\n...",
  "state_update": [
    "Command router live. Dispatches by argv[2].",
    "Cmds registered: init, run, config.",
    "Unknown cmd → stderr msg + exit 1.",
    "Handlers in src/commands/index.ts (one per cmd)."
  ],
  "next_task": "Task 005: Add per-command flag parsing. Each cmd needs its own validation; current router passes raw rest-args through.",
  "valid": true,
  "warnings": []
}
```

If the response is malformed, `valid` is `false` and `warnings` describes what went wrong. The script also writes the diff to a file (default `/tmp/last_diff.patch`) ready to feed into `apply_diff.py`.

## Failure modes

### 1. Missing section

A sub-agent forgot the `## State update` heading.

`valid: false`, warning: `"Missing required section: 'State update'"`.

**Action:** re-dispatch. The format reminder in the constraints block usually fixes it. If you re-dispatch, prepend a one-line note: "Your previous response was missing the 'State update' section. Please return ALL FIVE sections."

### 2. Out-of-order sections

Headings are right but in wrong order.

`valid: true`, warning: `"Sections out of order: expected [Summary, Files changed, Diff, State update, Next task], got [Summary, Diff, Files changed, ...]"`.

**Action:** the parser still extracts them. Use the data. Don't re-dispatch over ordering.

### 3. Diff fence missing or wrong language

The Diff section's content isn't fenced, or is fenced with `bash` or no language.

`valid: false`, warning: `"Diff section: expected ```diff fenced block"`.

**Action:** re-dispatch with the format reminder. Diff parsing is brittle; better to fix at the source than guess.

### 4. Wrapping prose in section bodies

A sub-agent puts a paragraph of explanation before the diff inside the Diff section, or includes "Here are the bullets:" before the State update list.

`valid: true`, warning: `"Section 'Diff' contains non-diff text before fenced block (extracted anyway)"`.

**Action:** use the extracted data. The warning is informational; if it happens repeatedly, tighten the prompt.

### 5. Sub-agent ignored the format entirely

You get back free-form prose.

`valid: false`, warning: `"No section headings found"`.

**Action:** re-dispatch with a stricter prefix:

> Your previous response did not follow the required format. You MUST return exactly five sections with exact headings: ## Summary, ## Files changed, ## Diff, ## State update, ## Next task. Nothing before the first heading, nothing after the last section.

If a second re-dispatch also fails, the issue is probably the task itself — too vague, too big, or asking the sub-agent for something it can't do. Stop and revisit the task definition.

### 6. Empty diff (no changes)

The sub-agent decided no code changes are needed (e.g., the task was duplicate of work already done).

`valid: true`, the diff field is the empty string.

**Action:** don't apply (nothing to apply). Still record State update. Mark the task done with a note "no-op: already implemented." If this happens often, your TASKS.md has duplicates — review it.

## Calling the parser

The script reads from stdin or `--file`:

```bash
# From stdin
echo "$response_text" | python /path/to/skill/scripts/parse_response.py

# From a file
python /path/to/skill/scripts/parse_response.py --file response.md

# Optionally write the diff to a specific path
python /path/to/skill/scripts/parse_response.py --file response.md --diff-out /tmp/task-007.patch
```

Output is JSON on stdout. Exit code: 0 if `valid: true`, 1 if `valid: false`. You can pipe it into `jq` or read it directly.

## Trust the parser

The most important rule: when the parser flags malformed output, **do not heroically reconstruct it from the raw text yourself.** It's tempting — you can see the structure even if the parser couldn't. But:

- Heroic reconstruction is silent. If you're guessing what the sub-agent meant, you'll guess wrong sometimes, and you won't know which times.
- Re-dispatching is cheap. A sub-agent re-dispatch is usually 10–60 seconds.
- Format adherence is a signal. A sub-agent that ignored the format may have other problems with this task — re-dispatching is a useful sanity check.

The exception: warnings (not errors). If the parser gives you a warning but `valid: true`, use the data. The warning helps you tighten the prompt next time.

## Logging

After parsing, before applying, write the parsed JSON to `.orchestrator/log/task-{id}.parsed.json`. This is your debugging trail when something goes wrong downstream — you can see exactly what the sub-agent said vs. what got applied.
