---
name: marketing-os-framework
description: "Apply Marketing OS 10-stage framework to marketing projects."
trigger: "Need to analyze a marketing project, design GTM, structure marketing ops, or apply Marketing OS framework."
---

# Marketing OS Framework Application

## When to Use
- Evaluating a marketing product/business (SWOT, JTBD, positioning, pricing)
- Designing GTM strategy for SaaS/marketing tools
- Structuring marketing operations from chaos to system
- Building AI-assisted marketing workflows (agents, pipelines, automation)
- Applying Marketing OS 10-stage model + playbooks + Human-AI Responsibility Model

## Core Framework: Marketing OS (marketingos.ru + itsapola/marketing-os)

### 10-Stage Operating Model
```
Business Objectives
        ↓
Market Understanding          ← JTBD, кастдев, competitive landscape
        ↓
Strategic Choices             ← Positioning, differentiation, audience selection
        ↓
Planning                      ← Campaign plans, RACI, briefs, channel map
        ↓
Production                    ← AI-agents, workflows, templates, content
        ↓
Review                        ← Rubrics, fact-checks, brand voice, quality gates
        ↓
Distribution                  ← Channel strategy, scheduling, viral loops
        ↓
Measurement                   ← Revenue-first metrics, P&L, unit economics
        ↓
Learning                      ← Retrospectives, updated playbooks, insights
        ↓
System Improvement            ← Workflow evolution, prompt evaluation, retirement
```

### Human-AI Responsibility Model (4 Levels)
| Level | Name | When to Apply | Examples |
|-------|------|---------------|----------|
| **1** | **Human-Led** | High judgment, sensitivity, accountability, originality | Positioning, crisis comms, executive messaging, ethics, brand direction |
| **2** | **AI-Assisted** | AI accelerates analysis/production, human review essential | **DEFAULT** — competitive analysis, campaign planning, website audits, messaging, content drafting |
| **3** | **Human-Supervised Automation** | Repeatable process, understood risks | Weekly reports, metadata, formatting, research monitoring, quality checks |
| **4** | **Automated** | Low-risk, rules-based, reversible | File naming, link validation, scheduled data pulls, routing, tagging |

> **Principle:** AI never owns a decision. Humans remain accountable for strategy, creativity, final decisions.

### 6 Core Principles
1. **Systems > Tasks** — Design systems that make every future deliverable better
2. **AI Amplifies Judgment** — AI generates possibilities; humans make decisions
3. **Reusable Beats Repeatable** — If workflow happens 2×, document; 10×, automate
4. **Context Is The Product** — AI quality depends on context quality
5. **Strategy Before Execution** — Automation accelerates thinking, not replaces it
6. **Documentation Creates Scale** — Convert individual knowledge into organizational capability

## Playbooks (Ready-to-Use)

### Website Audit Playbook (12 Steps)
Business Context → Homepage Clarity → Messaging → Audience Fit → Navigation → Content Quality → Trust Signals → Conversion → SEO → Accessibility → Competitive Comparison → Prioritized Recommendations (Impact/Effort matrix)

**AI Responsibilities:** Summarizing copy, identifying themes, finding inconsistencies, comparing competitors, drafting recommendations, scoring readability, suggesting headlines, detecting missing info, generating executive summaries
**Human Responsibilities:** Business context, strategic interpretation, brand judgment, creative direction, prioritization, stakeholder alignment, final recommendations

### Competitive Intelligence Workflow
- Trigger: Weekly cron or new competitor signal
- Steps: Source identification → Data collection → Enrichment → Analysis → Insight extraction → Distribution
- AI: Monitoring, summarization, pattern detection, comparison tables
- Human: Source credibility, interpretation, strategic implications

### Content Production Pipeline
- Input: Keywords, positioning, audience, brand voice
- AI: Research, outlining, drafting, SEO optimization, format adaptation, distribution scheduling
- Human: Strategy, creative direction, final approval, brand judgment

## Project Structure Template

```
project-name/
├── README.md
├── theory/
│   ├── 5-layers.md
│   ├── vs-strategy-plan.md
│   ├── build-order.md
│   ├── ai-role.md
│   ├── symptoms-checklist.md
│   └── practical-example.md
├── github-framework/
│   ├── operating-model.md
│   ├── philosophy.md
│   ├── principles.md
│   ├── human-ai-model.md
│   ├── workflow-standard.md
│   └── decision-rights.md
├── playbooks/
│   └── website-audit.md
├── workflows/
│   └── competitive-intelligence.md
├── agents/
│   └── brand-strategist.md
├── templates/
│   ├── marketing-brief.md
│   └── website-audit-report.md
├── cases/
│   └── metadata-case.md
└── integration-guide.md
```

## AI Marketing Agent Architecture (8-Agent System)

| Agent | Role | Output/Week | Tools |
|-------|------|-------------|-------|
| **AGENT-0 Orchestrator** | Strategy, budget, gates | Weekly review | Notion, Stripe, Plausible, Rewardful |
| **AGENT-1 Researcher** | Lead hunting 24/7 | 1000+ qualified leads/mo | Twitter/X API, Reddit, Apollo, Clay |
| **AGENT-2 Content** | SEO + Social factory | 2 articles, 20 tweets, 5 LinkedIn | Claude 3.5 Sonnet, ComfyUI, Notion |
| **AGENT-3 Outreach** | Personalized DM/Email | >40% open, >15% reply | Instantly.ai, Lemlist, GPT-4o |
| **AGENT-4 Creative** | Visual assets | 50+ variations, 10 banners, 5 Reels | ComfyUI (local GPU), AnimateDiff |
| **AGENT-5 Analytics** | Single source of truth | Auto-report in Notion Mon 09:00 | n8n, Metabase, PostHog, GPT-4o |
| **AGENT-6 Affiliate** | Partner army on autopilot | Auto-recruit, onboard, leaderboard | Rewardful API, n8n, GPT-4o |
| **AGENT-7 Email** | Autopilot funnels | 5 sequences + A/B tests | Resend, n8n, GPT-4o |
| **AGENT-8 Social** | Distribution everywhere | 10 tweets/article + Reddit + Shorts | Buffer/Typefully, Twitter API |

**Infrastructure:** n8n (self-hosted) + ComfyUI (local GPU) + Airtable + Notion + Resend + Rewardful + Plausible + Stripe

## Gate Criteria (Decision Gates)

| Gate | Deadline | Continue | Pivot | Kill |
|------|----------|----------|-------|------|
| **Month 3** | Paying Customers | >30 | 10-30 | <10 |
| | MRR | >$1,000 | $300-1,000 | <$300 |
| | CAC | <$100 | $100-200 | >$200 |
| **Month 6** | Paying Customers | >100 | 50-100 | <50 |
| | MRR | >$5,000 | $2,000-5,000 | <$2,000 |
| | Churn | <4% | 4-6% | >6% |
| **Month 12** | MRR | >$20,000 | $10,000-20,000 | <$10,000 |
| | Team | 2+ contractors | 1 contractor | 0 |
| | Profitability | Break-even | -$2K/mo | -$5K/mo |

## Pitfalls & Anti-Patterns

| Pitfall | Symptom | Fix |
|---------|---------|-----|
| **Confusing OS with tool** | Searching "magic software" instead of building sense/process | Start with JTBD + positioning + economics, then tools |
| **Building layers in isolation** | Strategy ≠ economics; channels ≠ sense | Connect every layer: sense → audience → economics → channels → roles |
| **Ignoring economics** | Beautiful strategy without P&L = presentation | Every channel must have unit economics; decisions by numbers |
| **Building on one person** | No role definitions → collapse on departure | Distribute layers across people; document ownership |
| **AI on chaos** | AI amplifies mess instead of results | System first, then AI. Level 2 (AI-Assisted) is default. |
| **Changing sense quarterly** | No compound effect | Lock sense for 12+ months; iterate execution, not foundation |
| **Skipping Market Understanding** | Generic positioning, wrong audience | 10-15 customer interviews before any strategic choice |
| **WP.org policy risk** | Plugin banned for external calls | Free plugin fully functional offline; cloud = optional enhancement |
| **Recreating an existing GodMode\* skill** | User says "качай/прокачай скилл X", agent runs `skill_manage create` and duplicates it | The user's "GodMode\*" skills are **PROJECT FOLDERS**, not Hermes skills. Search `/home/thomas/GodModeCoder/Projects/`, `XAudit/`, and the vault BEFORE creating. If found, **UPGRADE it in place** — fill empty files, add missing playbooks — never duplicate. |

## User's Live Marketing Instance (IMPORTANT)
When the user says "GodModeMarketer" / "прокачай маркетинг-скилл" / "качай скилл маркетинга", they mean the **EXISTING project**, not a new Hermes skill:

- **Living skill:** `/home/thomas/GodModeCoder/Projects/GodModeMarketolog/marketing-os/` — full Marketing OS knowledge base (theory, agents, workflows, playbooks, templates, cases).
- **Vault mirror + index:** `/home/thomas/Documents/ObsidianVault/Marketing/` (copied tree + `INDEX.md`), with a symlink `GodModeMarketolog` → the live project.
- **Source material:** rich marketing notes already in vault `Учебник.md` (§20, §23) — X algorithm, Tony Robbins persuasion, MoneyPrinterTurbo, Explee AutoGTM, GlobeVis AI Marketing Machine. Mine those BEFORE generating from scratch.

**Workflow:** search for the existing folder → extend it in place (fill empty files, add missing playbooks) → mirror to vault → DONE. Do NOT `skill_manage create` a duplicate.

## Quick Start Checklist

- [ ] **Stage 1:** Define Business Objectives (specific, measurable, tied to revenue)
- [ ] **Stage 2:** Market Understanding — 10-15 customer interviews, competitive map, keyword research
- [ ] **Stage 3:** Strategic Choices — Positioning, differentiation, audience, channel prioritization, exclusions
- [ ] **Stage 4:** Planning — Campaign briefs, RACI, timelines, measurement framework
- [ ] **Stage 5:** Production — AI-assisted workflows, templates, brand voice, quality gates
- [ ] **Stage 6:** Review — Rubrics, fact-checks, brand alignment, stakeholder sign-off
- [ ] **Stage 7:** Distribution — Channel strategy, viral loops, affiliate program, launch calendar
- [ ] **Stage 8:** Measurement — Revenue-first metrics, P&L attribution, cohort analysis
- [ ] **Stage 9:** Learning — Retrospectives, updated playbooks, insight documentation
- [ ] **Stage 10:** System Improvement — Workflow audits, prompt evaluation, automation opportunities

## References
- `references/marketing-os-theory.md` — Core concepts from marketingos.ru (5 layers, JTBD, build order)
- `references/marketing-os-github.md` — Operational framework from itsapola/marketing-os (10 stages, agents, playbooks)
- `references/metadata-case.md` — B2B Marketing OS case study ($1.25M/mo, 5 unconventional channels)
- `references/globvis-analysis.md` — Real project application (VISITORS GLOBE, AI Marketing Machine)
- `references/project-structure-template.md` — File tree for new Marketing OS projects