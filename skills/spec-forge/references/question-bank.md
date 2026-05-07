# Question Bank

Questions organized by discovery phase. **Don't ask all of these.** Pick the most load-bearing one for the moment. The bank exists so you don't have to invent questions on the fly when stuck.

Match question depth to `architect-meta.md`. A personal weekend project doesn't need GDPR questions. A B2B SaaS does.

---

## Phase 1 — Problem & users

**No features yet.** If the user starts describing features, redirect: "Hold on — before we shape the solution, I need to understand the problem better."

### Problem
- "Describe a specific moment when this problem hurt — who was it, what were they doing, what went wrong?"
- "How do people solve this today, even badly? List the workarounds."
- "Why are those workarounds insufficient — be specific about failure modes."
- "How often does this problem occur? Daily, weekly, once a year?"
- "What does it cost the sufferer when it's not solved — time, money, frustration, missed opportunity?"
- "If this problem went away tomorrow, what would the sufferer do with the time/money saved?"

### Users
- "Give me a real user. Name, role, what they were doing 5 minutes before they'd open this product."
- "Who's the primary user — the one whose problem we're optimizing for first?"
- "Are there secondary users? Stakeholders who care but aren't the main user?"
- "Who is this **NOT** for? Be explicit."
- "What's the user's level of expertise? Tech-savvy, novice, regulated professional?"
- "What environment do they use this in? Desk, mobile, on-the-go, low-bandwidth?"
- "Who's the **buyer** if different from the user?" (B2B especially)

### Validation pulse
- "Have you actually talked to anyone with this problem? How many?"
- "What did they say when you described your idea?"
- "Is there an existing budget or workaround spend we'd be displacing?"

---

## Phase 2 — Value & scope

### Value proposition
- "Complete this sentence: '[Product] helps [user] do [thing] so they can [benefit].'"
- "Why would they pick this over the next-best alternative?"
- "What's the unfair advantage — distribution, data, insight, technology, timing?"

### Scope forcing
- "If you could ship only ONE feature, which? Why that one?"
- "Now imagine that feature works perfectly but nothing else exists. Is the user happy? Why or why not?"
- "What's the smallest, ugliest version that still solves the problem?"
- "Which of these features could be a manual back-office process for the first 100 users?"

### Cut list
- "What are you tempted to include that we should cut from MVP?"
- "Which feature, if removed, would the user not even notice for the first week?"

---

## Phase 3 — Flows

### Walk-through
- "Walk me through the first 30 seconds of a brand-new user. What do they see, click, type?"
- "What's the user's state right before they open this — what just happened in their day?"
- "Where does the value moment land? What's the first action that makes them go 'oh, this is useful'?"
- "How does a returning user pick up where they left off?"

### Edge cases
- "What happens when the user has no data yet — empty state?"
- "What happens when the network drops mid-action?"
- "What happens when two users edit the same thing at once?"
- "What happens when an external service we depend on is down?"
- "What happens when the user does the thing wrong — what's the error UX?"

### Hand-offs
- "Where does the user leave the product to do something else? Email, payment, support — what does that hand-off look like?"

---

## Phase 4 — Functional + non-functional

### Per-feature functional
- "For [feature]: what's the input, what's the output, what's the system doing in between?"
- "What state does the system need to remember about this feature?"
- "Who can do this? Who can see this? Who can change this?"

### Non-functional
- **Scale:** "How many users in year 1? Year 2? Per day vs. peak?"
- **Latency:** "What's the slowest acceptable response for the critical action?"
- **Data volume:** "How much data does the average user generate per day/month?"
- **Security:** "What's the worst-case data leak? Who's the threat model — outside attacker, malicious insider, casual snooping?"
- **Privacy:** "Is any of this PII? Health data? Financial? Children's?"
- **Compliance:** "Any regulations the product crosses — GDPR, HIPAA, SOC2, PCI, accessibility laws?"
- **Reliability:** "What's the cost of downtime? Acceptable uptime — 99%, 99.9%, 99.99%?"
- **Accessibility:** "Are screen readers, keyboard nav, or low-vision modes a hard requirement or nice-to-have?"

---

## Phase 5 — Tech & integrations

- "Web, iOS, Android, desktop, CLI? Why that one first?"
- "Any tech-stack preferences or hard constraints?"
- "What 3rd-party services does this depend on — auth, payments, email, storage, AI, search?"
- "What's the data model? Walk me through the main entities and how they relate."
- "Where's the data stored? Who has access — only the user, the team, an admin?"
- "Are there existing systems this needs to integrate with?"
- "Build vs. buy — anything you should *not* build yourself?"

---

## Phase 6 — Success & risks

### Success
- "If this works perfectly six months after launch, what's the **one number** that proves it?"
- "What's the activation event — the moment a user becomes 'real'?"
- "What does engagement look like — daily? weekly? monthly?"
- "What's retention measured against — 30-day, 90-day cohorts?"
- "If commercial: revenue target, conversion rate, LTV, CAC ceiling?"

### Risks
- "What's the biggest assumption you're making that could be wrong?"
- "What would kill this product? Specific failure modes."
- "What's the legal / regulatory risk?"
- "What's the platform risk — anyone else can shut you down?"
- "What's the competition risk — who could copy this in a month and out-distribute you?"
- "What are the open decisions you've been avoiding?"

---

## Cross-phase: closure questions

When wrapping a phase, ask:
- "Anything we glossed over that you want to come back to?"
- "What would change in the spec we just wrote if [Q1 framing assumption] were different?"
