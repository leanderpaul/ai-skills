# Mode: critique

Use for `/spec-forge critique`, "review the spec", "what's wrong with this?", or fresh-eyes quality checks.

## Workflow

Read `architect-meta.md` and `product-spec.md`. Use a subagent for a bounded critique only if available and useful; otherwise inspect inline.

Check:
1. Problem is specific and measurable.
2. Primary persona is concrete.
3. Value proposition ties to the problem.
4. MVP is minimal, with 3-7 must-have features.
5. Each MVP feature appears in a user flow.
6. Success metrics prove the problem was solved.
7. Non-functional requirements match purpose and stage.
8. Sections contradict each other.
9. Biggest assumption is recorded as a risk.

## Output

Return findings first, capped at 5 bullets unless the user asks for more. Include exact section names and a recommended next mode.
