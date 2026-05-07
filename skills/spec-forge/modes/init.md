# Mode: init

Use for `/spec-forge init`, a new product idea, missing state, or a user asking to restart framing.

## Workflow

1. Create the active state directory if needed.
2. Create `architect-meta.md`, `product-spec.md`, and `session-log.md` if missing.
3. Initialize `product-spec.md` from `references/spec-template.md`; leave unknowns as `[TBD]`.
4. Initialize `session-log.md` with headings:
   - Decisions
   - Rejected ideas
   - Open questions
   - Parking lot
5. Read `references/init-questionnaire.md`.
6. Ask one init question per turn and save answers as they arrive.

## Completion

After purpose, stage, constraints, and conditional commercial questions are captured:
- Add 1-3 architect implications to `architect-meta.md`.
- Tell the user the framing is saved.
- Route next to `problem-users.md` and begin Phase 1.
