# Mode: inspect

Use for `/spec-forge show-spec`, `/spec-forge show-log`, `/spec-forge show-meta`, `/spec-forge help`, or natural requests to see current state.

## Show Spec

Read `product-spec.md` from the active state location. Display it in a fenced markdown block. End with: "What do you want to work on next?"

If no state exists, do not initialize automatically. Say no Spec Forge state exists yet and suggest `/spec-forge init`.

## Show Log

Read `session-log.md` and display the most recent ~20 entries or the relevant section the user asked about.

If no state exists, do not initialize automatically. Say no Spec Forge state exists yet and suggest `/spec-forge init`.

## Show Meta

Display `architect-meta.md`.

If no state exists, do not initialize automatically. Say no Spec Forge state exists yet and suggest `/spec-forge init`.

## Help

List modes grouped by purpose:
- Start/resume: `/spec-forge init`, `/spec-forge resume`, `/spec-forge recap`, `/spec-forge phase`
- Inspect: `/spec-forge show-spec`, `/spec-forge show-log`, `/spec-forge show-meta`
- Discovery: `/spec-forge problem`, `/spec-forge personas`, `/spec-forge value`, `/spec-forge scope`, `/spec-forge next`, `/spec-forge flows`
- Requirements: `/spec-forge functional`, `/spec-forge nonfunctional`, `/spec-forge tech`
- Closeout: `/spec-forge metrics`, `/spec-forge risks`, `/spec-forge critique`, `/spec-forge done`
- Modify: `/spec-forge reject [idea]`, `/spec-forge parking-lot [item]`
