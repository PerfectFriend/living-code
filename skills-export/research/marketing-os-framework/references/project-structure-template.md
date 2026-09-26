# Project Structure Template for Marketing OS Projects

> **Usage:** Copy this structure when starting a new marketing project analysis or GTM design.

---

## Complete File Tree

```
project-name/
├── README.md                    # Unified integration guide & quick start
├── theory/                      # Conceptual framework (marketingos.ru concepts)
│   ├── 5-layers.md             # 5 layers: Meanings → Audience → Channels → Economics → Team/Processes
│   ├── vs-strategy-plan.md     # Comparison: Strategy vs Plan vs Marketing OS
│   ├── build-order.md          # Bottom-up build order with dependencies
│   ├── ai-role.md              # AI role in each layer (executor, not replacement)
│   ├── symptoms-checklist.md   # 6-point checklist: signs system doesn't exist yet
│   └── practical-example.md    # Coffee/JTBD walkthrough
├── github-framework/            # Operational framework (itsapola/marketing-os)
│   ├── operating-model.md      # 10 stages + Human-AI model + Decision Rights + Workflow Standard
│   ├── philosophy.md           # "AI is Infrastructure", "Context Is Strategic Asset", Compounding Returns
│   ├── principles.md           # 6 Core Principles (Systems > Tasks, AI Amplifies Judgment, etc.)
│   ├── human-ai-model.md       # 4-level responsibility model with examples
│   ├── workflow-standard.md    # 13-field workflow design standard
│   └── decision-rights.md      # Decision ownership table
├── playbooks/
│   └── website-audit.md        # 12-step website audit playbook with AI/Human responsibilities
├── workflows/
│   └── competitive-intelligence.md  # Competitive monitoring workflow
├── agents/
│   └── brand-strategist.md     # Brand strategist agent specification
├── templates/
│   ├── marketing-brief.md      # Marketing brief template (context, objectives, audience, constraints)
│   └── website-audit-report.md # Full 15-section audit report template with scoring
├── cases/
│   └── metadata-case.md        # B2B Marketing OS case study ($1.25M/mo Metadata)
├── integration-guide.md        # How to apply Marketing OS to this specific project
└── project-notes.md            # Scratchpad for insights, decisions, open questions
```

---

## Quick Start Commands

```bash
# Create structure for new project
mkdir -p project-name/{theory,github-framework,playbooks,workflows,agents,templates,cases}
touch project-name/README.md
touch project-name/integration-guide.md
touch project-name/project-notes.md
```

---

## README.md Template

```markdown
# Project Name — Marketing OS Analysis

> **Status:** [Discovery / Design / Execution / Scale]
> **Date:** YYYY-MM-DD
> **Owner:** [Name]
> **Framework:** Marketing OS 10-Stage Model

## Quick Links
- [Integration Guide](integration-guide.md) — How to apply Marketing OS to this project
- [Theory](theory/) — Core concepts (5 layers, JTBD, build order)
- [Framework](github-framework/) — Operational model (10 stages, 4 AI levels, playbooks)
- [Playbooks](playbooks/) — Ready-to-use workflows
- [Templates](templates/) — Briefs, reports, checklists
- [Cases](cases/) — Reference case studies

## Current Stage
[ ] Stage 1: Business Objectives
[ ] Stage 2: Market Understanding
[ ] Stage 3: Strategic Choices
[ ] Stage 4: Planning
[ ] Stage 5: Production
[ ] Stage 6: Review
[ ] Stage 7: Distribution
[ ] Stage 8: Measurement
[ ] Stage 9: Learning
[ ] Stage 10: System Improvement

## Key Decisions Log
| Date | Decision | Owner | Rationale |
|------|----------|-------|-----------|
|      |          |       |           |

## Open Questions
- [ ] Question 1
- [ ] Question 2
```

---

## Integration Guide Template

```markdown
# Integration Guide: [Project Name]

## How Marketing OS Applies Here

### Stage 1: Business Objectives
- Objective: [Specific, measurable, revenue-tied]
- Success criteria: [Metrics]
- Key assumptions: [List]

### Stage 2: Market Understanding
- JTBD: [Job To Be Done]
- ICP Segments: [Priority table with LTV/CAC]
- Competitive Map: [3-5 competitors with positioning]
- Keyword Research: [Top 10 keywords with KD]

### Stage 3: Strategic Choices
- Positioning: [One sentence]
- Differentiation: [3 unique claims with proof]
- Channel Prioritization: [Primary → Secondary → Tertiary]
- Strategic Exclusions: [What we won't do]

### Stage 4: Planning
- Campaign Briefs: [Link to templates/marketing-brief.md]
- RACI: [Roles table]
- Timeline: [Milestones]
- Measurement Framework: [Leading/lagging indicators]

### Stage 5: Production
- AI-Human Level per workflow: [Level 1-4 table]
- Templates to use: [List from templates/]
- Quality Gates: [Rubrics, fact-checks, brand voice]

### Stage 6: Review
- Review Process: [Steps, owners, timeline]
- Rubrics: [Link or embedded]

### Stage 7: Distribution
- Channel Strategy: [Primary channel + viral loops + affiliate]
- Launch Calendar: [Events, spikes, evergreen]
- KPIs per channel: [Table]

### Stage 8: Measurement
- Revenue-First Metrics: [MRR, ARR, ARPU, LTV, CAC, Churn]
- P&L Attribution: [How marketing spend maps to revenue]
- Cohort Analysis: [Monthly cohorts, retention curves]

### Stage 9: Learning
- Retrospective Cadence: [Weekly/Monthly/Quarterly]
- Insight Documentation: [Where, format]
- Playbook Updates: [Trigger, process]

### Stage 10: System Improvement
- Workflow Audit Schedule: [Monthly/Quarterly]
- Prompt Evaluation: [A/B test framework]
- Automation Opportunities: [Level 2→3 candidates]
```

---

## Per-Project Customization Checklist

- [ ] Replace `[Project Name]` throughout
- [ ] Fill Stage 1-3 in integration-guide.md
- [ ] Add project-specific ICP segments to theory/practical-example.md
- [ ] Adapt website-audit.md playbook for project's web properties
- [ ] Create marketing-brief.md from template for first campaign
- [ ] Set up AI agent configs in agents/ based on project needs
- [ ] Add project-specific case studies to cases/
- [ ] Configure gate criteria in integration-guide.md