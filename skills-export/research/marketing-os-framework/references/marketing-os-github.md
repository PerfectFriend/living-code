# Marketing OS GitHub Framework (from itsapola/marketing-os)

> **Source:** https://github.com/itsapola/marketing-os
> **Description:** AI-native operating system for modern marketing teams — open framework for designing scalable, repeatable marketing systems

---

## Repository Structure

```
marketing-os/
├── docs/
│   ├── operating-model.md      # 10 stages + Human-AI model + Decision Rights + Workflow Design Standard
│   ├── philosophy.md           # "AI is Infrastructure, Not Strategy", "Context Is Strategic Asset"
│   └── principles.md           # 6 Core Principles (Systems > Tasks, AI Amplifies Judgment, etc.)
├── playbooks/
│   └── website-audit.md        # 12-step playbook with AI/Human responsibilities
├── workflows/
│   └── competitive-intelligence.md  # (placeholder)
├── agents/
│   └── brand-strategist.md     # (placeholder)
├── templates/
│   ├── marketing-brief.md      # (placeholder)
│   └── website-audit-report.md # Full report template (15 sections)
├── examples/
│   └── website-audit/          # (placeholder)
└── prompts/                    # (planned)
```

---

## Operating Model (10 Stages)

Each stage has: Primary Goal, AI Assists, Humans Own, Inputs, Outputs, Quality Standard

| Stage | Primary Goal | AI Assists | Humans Own |
|-------|-------------|------------|------------|
| **1. Business Objectives** | Define what marketing must accomplish | Synthesis, scenario exploration, briefing | Priorities, tradeoffs, accountability |
| **2. Market Understanding** | Build accurate view of market/customer/category | Research, clustering, summarization, comparison | Interpretation, source judgment, implications |
| **3. Strategic Choices** | Decide where and how to compete | Option generation, counterarguments, modeling | Positioning, audience selection, strategic decisions |
| **4. Planning** | Translate strategy into coordinated action | Drafting plans, timelines, dependencies, risk identification | Scope, sequencing, resource allocation, commitment |
| **5. Production** | Create assets and deliverables | Drafting, adaptation, formatting, versioning | Creative direction, differentiation, final quality |
| **6. Review** | Evaluate work before release | Rubric-based critique, fact checks, consistency checks | Approval, judgment, risk acceptance |
| **7. Distribution** | Deliver work through right channels | Scheduling, formatting, tagging, routing | Channel strategy, prioritization, relationship management |
| **8. Measurement** | Understand performance and outcomes | Data aggregation, pattern detection, reporting | Interpretation, causality, investment decisions |
| **9. Learning** | Convert results into reusable knowledge | Summarization, classification, documentation | Lessons, changes in belief, future decisions |
| **10. System Improvement** | Improve the workflows themselves | Workflow analysis, test generation, regression checks | Governance, redesign, retirement, ownership |

---

## Human-AI Responsibility Model (4 Levels)

### Level 1: Human-Led
Use when work requires high judgment, sensitivity, accountability, or originality.
- Positioning decisions
- Crisis communication
- Executive messaging
- Ethical decisions
- Brand direction
- Organizational tradeoffs

### Level 2: AI-Assisted (DEFAULT)
AI accelerates analysis/production while human review remains essential.
- Competitive analysis
- Campaign planning
- Website audits
- Messaging development
- Executive reporting
- Content drafting

### Level 3: Human-Supervised Automation
Repeatable process, understood risks.
- Weekly performance summaries
- Metadata generation
- Content formatting
- Research monitoring
- Quality checks
- Dashboard updates

### Level 4: Automated
Low-risk, rules-based, reversible work ONLY.
- File naming
- Link validation
- Scheduled data pulls
- Formatting
- Routing
- Tagging
- Version archiving

> **Principle:** AI should never be treated as the owner of a decision.

---

## Decision Rights Table

| Decision | Recommended Owner |
|----------|-------------------|
| Business priority | Executive leadership |
| Marketing objective | Marketing leadership |
| Audience priority | Marketing leadership with sales and product input |
| Positioning | Marketing leadership |
| Campaign strategy | Campaign owner |
| Creative direction | Brand or creative owner |
| Final asset approval | Named approver |
| Legal escalation | Legal or compliance owner |
| Channel investment | Marketing leadership |
| Performance action | Metric owner |
| Workflow maintenance | Workflow owner |

---

## Workflow Design Standard

Every workflow in Marketing OS should document:
1. **Purpose** — What problem does the workflow solve?
2. **Trigger** — When should the workflow begin?
3. **Owner** — Who is accountable for the outcome?
4. **Inputs** — What information is required?
5. **Steps** — What sequence does the workflow follow?
6. **Decision Points** — Where must a choice be made?
7. **AI Role** — What does AI assist with?
8. **Human Role** — What must a person own?
9. **Outputs** — What does the workflow produce?
10. **Evaluation** — How is quality measured?
11. **Failure Modes** — What is likely to go wrong?
12. **Escalation** — When should the workflow stop and require additional review?
13. **Feedback Loop** — How will results improve the workflow?

---

## Core Feedback Loop

```
Objective
   ↓
Decision
   ↓
Execution
   ↓
Result
   ↓
Interpretation
   ↓
Learning
   ↓
System Update
   ↓
Better Future Decision
```

---

## Operating Standard

A Marketing OS workflow is ready to use when:
- The business problem is clear
- The owner is identified
- The required context is available
- Human and AI responsibilities are defined
- The output standard is documented
- Known risks are visible
- Review points are established
- Success can be measured
- Learning can be captured
- The workflow can be improved or retired

---

## Website Audit Playbook (12 Steps)

1. **Business Context** — Company, industry, audience, model, product, conversion goal, competitors, metrics
2. **Homepage Clarity** — 10-second test, value prop visibility, audience obviousness, primary action
3. **Messaging** — Positioning, differentiation, value prop, tone, credibility, simplicity, consistency
4. **Audience Fit** — Language reflects priorities, pains understood, sophistication match, objections answered
5. **Navigation** — Menu structure, IA, page hierarchy, search, internal linking, user pathways
6. **Content Quality** — Headlines, body copy, visual hierarchy, readability, formatting, scannability
7. **Trust Signals** — Testimonials, logos, case studies, certifications, security, team, contact, social proof
8. **Conversion** — CTAs, forms, buttons, page flow, friction, microcopy, pricing visibility
9. **SEO** — Titles, meta descriptions, heading structure, internal linking, content depth, schema, speed
10. **Accessibility** — Contrast, keyboard nav, alt text, heading hierarchy, form labels, link clarity
11. **Competitive Comparison** — 3-5 competitors on positioning, messaging, product explanation, CTAs, trust
12. **Prioritized Recommendations** — Impact/Effort matrix (High/Low × High/Low)

---

## Philosophy Highlights

### "AI Is Infrastructure, Not Strategy"
- Using AI is not a strategy
- AI accelerates research, synthesis, ideation, production, analysis, documentation
- Speed alone does not create advantage
- AI becomes valuable when embedded in well-designed OS with clear objectives, defined inputs, reliable context, structured workflows, evaluation criteria, human review, feedback loops

### "Human Judgment Is the Control Layer"
- AI generates options, identifies patterns, summarizes information, simulates perspectives
- Cannot own consequences of a decision
- Humans accountable for: choosing problems, interpreting incomplete info, political/org context, taste, tradeoffs, brand protection, challenging assumptions, final approval

### "Context Is a Strategic Asset"
Quality of AI work depends on context quality:
- Company strategy, commercial objectives, customer research, audience needs, market dynamics
- Product capabilities, competitive positioning, brand voice, historical performance
- Legal/regulatory constraints, organizational realities
- Context should be documented, maintained, accessible — not in individual heads

### "Workflows Should Improve Decisions"
Many automation efforts focus on producing more outputs (articles, posts, campaigns, reports).
Volume ≠ advantage.
Strongest systems improve quality and speed of decisions.

### "Documentation Creates Organizational Memory"
Without documentation: recreate briefs, repeat research, rediscover lessons, rely on few people.
Documentation converts individual knowledge → organizational capability.

### "Systems Should Be Designed Before They Are Automated"
Before automating, teams should explain:
1. What problem the workflow solves
2. Who owns the outcome
3. What information is required
4. Which decisions require human judgment
5. What a good result looks like
6. Where failure is likely
7. How performance will be evaluated

### "Good Systems Create Compounding Returns"
Task → one output.
System → improves every future output.
Research → positioning, content, sales enablement, product strategy.
Campaign learnings → future briefs.
Prompt evaluations → reliability increases.
Documented decisions → avoid repeating debates.

---

## Principles of AI-Native Marketing Organization

An AI-native marketing organization:
- Begins with business problems, not tools
- Uses AI to expand capacity, not avoid responsibility
- Documents repeatable work
- Treats context as shared infrastructure
- Separates generation from evaluation
- Keeps humans accountable for final decisions
- Measures outcomes rather than output volume
- Tests systems before scaling them
- Automates selectively
- Builds feedback loops into execution
- Preserves space for originality, taste, and dissent
- Improves its operating model continuously

---

## The Standard

The standard is not whether AI was used.
The standard is whether the work is:
- Strategically sound
- Factually reliable
- Distinctive
- Useful
- Efficient
- Ethical
- Aligned with the brand
- Capable of improving future decisions

AI should raise that standard — not lower it.