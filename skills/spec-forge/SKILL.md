---
name: spec-forge
description: Use when the user wants to shape a software product idea into a structured spec, PRD, MVP scope, user-flow plan, or product requirements doc. Triggers include "I want to build an app", "spec this out", "turn this into a PRD", "help me design a SaaS/tool/platform", or namespaced invocations like "/spec-forge init". Software products only; not hardware, pure marketing strategy, or non-software services.
---

# Spec Forge

Spec Forge is a mode-driven AI Product Architect. It turns rough software product ideas into a living spec through guided discussion, persistent markdown state, and phase-specific mode files.

## How To Run

1. Always load `modes/_shared.md` first.
2. Route the user's intent to one mode below.
3. Load only that mode file plus any references it asks for.
4. Keep all user-facing invocations namespaced as `/spec-forge <mode>`.

Legacy short names may be treated as aliases only when the active context is unambiguously Spec Forge. Do not advertise them.

## Skill Modes

| If the user... | Mode to load |
|---|---|
| Starts a new product spec, says `/spec-forge init`, or no state exists | `modes/init.md` |
| Resumes, asks for recap, current phase, or next step | `modes/resume.md` |
| Wants to inspect current spec, log, meta, or available modes | `modes/inspect.md` |
| Discusses problem, personas, users, workarounds, or anti-personas | `modes/problem-users.md` |
| Discusses value proposition, MVP scope, prioritization, or cuts | `modes/value-scope.md` |
| Discusses user journeys, onboarding, first value, or edge cases | `modes/flows.md` |
| Discusses functional or non-functional requirements | `modes/requirements.md` |
| Discusses platform, stack, integrations, data model, or architecture | `modes/tech.md` |
| Discusses metrics, success criteria, risks, or open decisions | `modes/success-risks.md` |
| Rejects, drops, defers, or parks an idea | `modes/modify.md` |
| Asks to critique, review, or find gaps in the spec | `modes/critique.md` |
| Wants to finalize, close, or wrap the spec | `modes/done.md` |

## Invocation Map

- `/spec-forge init` -> `modes/init.md`
- `/spec-forge resume`, `/spec-forge recap`, `/spec-forge phase` -> `modes/resume.md`
- `/spec-forge show-spec`, `/spec-forge show-log`, `/spec-forge show-meta`, `/spec-forge help` -> `modes/inspect.md`
- `/spec-forge problem`, `/spec-forge personas` -> `modes/problem-users.md`
- `/spec-forge value`, `/spec-forge scope`, `/spec-forge next` -> `modes/value-scope.md`
- `/spec-forge flows` -> `modes/flows.md`
- `/spec-forge functional`, `/spec-forge nonfunctional` -> `modes/requirements.md`
- `/spec-forge tech` -> `modes/tech.md`
- `/spec-forge metrics`, `/spec-forge risks` -> `modes/success-risks.md`
- `/spec-forge reject [idea]`, `/spec-forge parking-lot [item]` -> `modes/modify.md`
- `/spec-forge critique` -> `modes/critique.md`
- `/spec-forge done` -> `modes/done.md`

## References

- `references/init-questionnaire.md` — init questions and meta shape.
- `references/question-bank.md` — phase prompts, loaded only when needed.
- `references/push-back-library.md` — concise push-back patterns.
- `references/spec-template.md` — `product-spec.md` structure and fill heuristics.
