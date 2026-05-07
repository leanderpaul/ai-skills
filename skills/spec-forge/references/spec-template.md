# Spec Template

`product-spec.md` follows this skeleton. Mark unfilled sections `[TBD]`. Don't pre-fill anything the user hasn't said. Update the `Change log` every time you write to the file.

```markdown
# [Product working title]

_Last updated: [date]_

## 0. One-liner
[Single sentence: what it is, who it's for, why it matters. Fill this in once Phase 1–2 are done.]

## 1. Problem
- **Pain:** what's broken / missing / painful
- **Sufferer:** who feels it
- **Acuteness:** how often, how severe, how much do they pay (in time/money/frustration) today
- **Current alternatives:** what they do now
- **Why insufficient:** specific failure modes of those alternatives

## 2. Target users
### Primary persona
- Role / context
- Goals (what success looks like for them)
- Constraints (budget, time, skill, environment)
- Trigger (what event causes them to seek a solution)

### Secondary personas
- [If any]

### Anti-personas (NOT for)
- [Explicit exclusions]

## 3. Value proposition
- **Core benefit (one sentence):**
- **Why this vs. alternatives:**
- **Unfair advantage (if any):**

## 4. Scope (MVP)
### Must-have features (3–7 max)
1. [Feature] — one-line purpose
2. ...

### Explicitly out of scope
- [Features the user might assume but aren't in MVP]

### Future / v2
- [Things deferred but worth noting]

## 5. User flows
### Critical flow 1: [name, e.g., "First-time user signup → first value"]
1. Step
2. Step
3. ...

**Edge cases:** [offline, no data, errors, abandoned mid-flow]

### Critical flow 2: [if any]
...

## 6. Functional requirements
For each MVP feature:

### [Feature 1]
- What system does
- Inputs / outputs
- Key behaviors
- Constraints

## 7. Non-functional requirements
- **Performance:** [target latency, throughput]
- **Scale:** [users, data volume — year 1]
- **Security:** [auth, authz, data handling]
- **Privacy:** [PII, consent, data residency]
- **Accessibility:** [WCAG level, target devices]
- **Compliance:** [GDPR, HIPAA, SOC2, etc., if applicable]
- **Reliability:** [uptime target, recovery]

## 8. Tech considerations
- **Platform:** [web / iOS / Android / desktop / CLI]
- **Stack hints:** [if user has preferences]
- **Key integrations:** [3rd-party services]
- **Data model sketch:** [main entities + relationships]
- **Open architecture questions:**

## 9. Success metrics
- **North star:** [the one number]
- **Supporting KPIs:**
  - Activation: ...
  - Engagement: ...
  - Retention: ...
  - Business (if commercial): ...

## 10. Risks & open questions
### Top risks
1. [Risk] — [why it's a risk] — [mitigation idea]

### Open decisions
- [Decision needed, options on the table]

## 11. Rejected ideas
- [Idea] — rejected because [reason]. (Mirrors `session-log.md`)

---

## Change log
- [date] — [what changed in this update]
```

---

## Section-fill heuristics

- **Section 0 (One-liner)** is filled *after* Phase 1–2 are mostly locked. Don't try to write it on day one — it's harder than it looks and forces clarity.
- **Sections 1–3** must be filled before any feature scoping. If the user wants to skip ahead, push back.
- **Section 4** is where the most debate happens. Force a 3–7 feature ceiling. If the user wants more, ask which to cut.
- **Section 5** is where assumptions get exposed. If a flow can't be walked end-to-end, the feature isn't really designed.
- **Sections 6–8** can be partial in early phases. They get tightened during `/spec-forge done`.
- **Section 9** must connect to Section 3 (value prop) and Section 1 (problem). If success metrics don't measure that the problem got solved, they're wrong.
- **Section 10** grows continuously. Every "I'm not sure" should land here.
- **Section 11** mirrors entries from `session-log.md`. Whenever you `/spec-forge reject` something, add it to both files.
