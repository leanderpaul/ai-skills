# Mode: resume

Use for `/spec-forge resume`, `/spec-forge recap`, `/spec-forge phase`, "where were we?", "continue", or "what next?"

## Resume

Read all state files and return 2-4 lines:
- Product being designed
- Current phase
- Last decision made
- Suggested next step

Then ask where to continue.

## Recap

For `/spec-forge recap`, return 5 bullets max:
- Product
- Phase
- Last decision
- Top open question
- Suggested next focus

## Phase

For `/spec-forge phase`, infer phase from `product-spec.md`:
- Report current phase.
- Say what is covered.
- Say what is missing.
- Ask the next load-bearing question.

## Recovery

If state is partial, recreate missing files from templates, preserve existing files, and note what was recovered before continuing.
