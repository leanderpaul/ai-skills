# Init Questionnaire

Run this before any product discovery. Ask **one question per turn** (or batch closely related ones). Save answers into `architect-meta.md` in the active state location as you go.

The goal is to establish the *lens* through which all downstream questions are asked. A "personal weekend project" gets very different scope advice than a "B2B SaaS for sale."

---

## Q1 — Purpose

> "Before we dig in: what's this product **for**? A few common shapes:
> - **Sell to customers** (commercial — B2B, B2C, or marketplace)
> - **Internal tool** for your team or company
> - **Personal project** — for yourself or a small circle
> - **Open source** / free public good
> - **Portfolio / learning** project
> - Something else?"

Why it matters: changes everything downstream. Commercial implies monetization, distribution, and unit economics. Personal allows scope flex and "build for joy." Internal needs stakeholder mapping. OSS needs community + maintainership.

## Q2 — Stage

> "Where are you right now with this idea?
> - Raw idea — just a thought
> - Validated problem — you've talked to potential users and confirmed the pain
> - Some research / sketches / wireframes
> - Partial build — there's code or a prototype
> - Pivoting from an existing product"

Why it matters: a raw idea needs problem-validation discovery. A partial build needs gap analysis vs. spec. A pivot needs to understand what's being kept vs. discarded.

## Q3 — Constraints

Ask as one tight block:

> "A few constraints that shape the rest of the conversation:
> - Solo or team? If team, how many builders?
> - Time budget — weekend, a few months, open-ended?
> - Any hard tech requirements? (Must use X, can't use Y, must run on-prem, must be private, etc.)"

Why it matters: scope, architecture, and timeline are all downstream of these.

## Q4 — Monetization (only if Q1 = commercial)

> "How do you expect this to make money? Options:
> - Free (with later monetization TBD)
> - Freemium (free tier + paid)
> - One-time purchase
> - Subscription
> - Usage-based / metered
> - Marketplace / take-rate
> - Ads
> - Not sure yet — that's also a fine answer"

Why it matters: pricing model warps product design. A freemium SaaS has a "free tier scope" question that doesn't exist for one-time purchase.

## Q5 — Distribution (only if Q1 = commercial)

> "How do you imagine users finding this?
> - Built-in growth (viral, referral, network effect)
> - Paid acquisition (ads)
> - Content / SEO
> - Sales-led (B2B outbound, partnerships)
> - Existing audience (your following, customer list)
> - Honestly no idea yet"

Why it matters: distribution shapes positioning. "No idea" is a real risk to flag and revisit.

---

## What to do with the answers

Write to `architect-meta.md` in this shape:

```
# Architect Meta

_Captured: [date]_

## Purpose
[Q1 answer]

## Stage
[Q2 answer]

## Constraints
- Team: [answer]
- Time budget: [answer]
- Hard requirements: [answer]

## Monetization
[Q4 answer, or N/A if non-commercial]

## Distribution
[Q5 answer, or N/A if non-commercial]

## Implications (your own notes)
- [1–3 bullets on what this means for how you'll run discovery]
```

The "Implications" section is for **you**, the architect. Note what you'll emphasize or skip given these answers. For example:

- *Personal project + raw idea* → emphasize joy and scope-trimming; deprioritize unit economics, GTM, compliance
- *B2B SaaS + validated problem* → emphasize buyer vs. user, integrations, security/compliance, pricing model
- *OSS + partial build* → emphasize maintainership, contributor onboarding, license choice

---

## After init

Briefly tell the user: "OK — I've got the framing. Saved the Spec Forge state. Next we'll start with **Phase 1: Problem & users**. Ready?"

Then begin Phase 1 (load `question-bank.md` if you need prompts).
