# State file format

Path: `scratch-pad/<plan-slug>.state.md`

The orchestrator is the only writer. Sub-agents never touch this file
directly — they report results in their final message and the orchestrator
records them here.

## Template

```markdown
# Plan: <plan title>
Source: <path to plan file, or "inline">
Started: <ISO timestamp>
Mode: serial | parallel

## Tasks

### <task-id> — <one-line description>
- Complexity: low | medium | high
- Model: sonnet | opus
- Effort: standard | high
- Parallel-eligible: yes | no (reason if no)
- Status: pending | in_progress | in_review | revising | blocked | committed
- Branch: <branch name, parallel mode only, or "n/a">
- Revision rounds: <n>
- Commit: <hash, once committed>
- Notes: <review feedback, implementer justification, or blocker detail>

### <next task-id> — ...
...
```

## Status transitions

```
pending → in_progress → in_review → committed
                            ↓  ↑
                        revising  (max 2 loops through here)
                            ↓
                         blocked  (after 2 failed revision rounds, or a hard error)
```

## Example entry

```markdown
### t3 — Add rate limiting middleware to /api/orders
- Complexity: medium
- Model: sonnet
- Effort: high
- Parallel-eligible: no (touches same router file as t2)
- Status: committed
- Branch: n/a
- Revision rounds: 1
- Commit: 4a1c9de
- Notes: Reviewer flagged missing 429 response body on first pass;
  implementer added a JSON error body with retry-after seconds. Approved
  on round 2.
```

Keep entries append-only within a run — don't delete history of what
happened, even for blocked/superseded tasks. If the same plan is re-run
later, start a fresh state file rather than overwriting; the old one is
useful history and it's gitignored anyway, so it costs nothing to keep.
