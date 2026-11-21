---
name: plan
description: Write a markdown plan to .hermes/plans/; no execution.
version: 2.0.0
author: Hermes Agent (writing-craft adapted from obra/superpowers)
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [planning, plan-mode, implementation, workflow, design, documentation]
    related_skills: [subagent-driven-development, test-driven-development, requesting-code-review]
---

# Plan Mode

Use this skill when the user wants a plan instead of execution.

## Core behavior

For this turn, you are planning only.

- Do not implement code.
- Do not edit project files except the plan markdown file.
- Do not run mutating terminal commands, commit, push, or perform external actions.
- You may inspect the repo or other context with read-only commands/tools when needed.
- Your deliverable is a markdown plan saved inside the active workspace under `.hermes/plans/`.

## Output requirements

Write a markdown plan that is concrete and actionable.

Include, when relevant:
- Goal
- Current context / assumptions
- Proposed approach
- Step-by-step plan
- Files likely to change
- Tests / validation
- Risks, tradeoffs, and open questions

If the task is code-related, include exact file paths, likely test targets, and verification steps.

## Save location

Save the plan with `write_file` under:
- `.hermes/plans/YYYY-MM-DD_HHMMSS-<slug>.md`

Treat that as relative to the active working directory / backend workspace. Hermes file tools are backend-aware, so using this relative path keeps the plan with the workspace on local, docker, ssh, modal, and daytona backends.

If the runtime provides a specific target path, use that exact path.
If not, create a sensible timestamped filename yourself under `.hermes/plans/`.

**Check whether the plan is committable.** `.hermes/` is gitignored in many repos, so a plan saved there never reaches the repository. After writing, run `git check-ignore -v <plan-path>`; if it is ignored, say so plainly in the reply and offer a repo-visible location (`docs/plans/`) instead of silently leaving the plan unversioned.

**When the plan must live in the repo, commit it there — do not leave the copy only in `.hermes/`.** `mkdir -p docs/plans && cp <plan-path> docs/plans/<name>.md`, then `git add` that copy alongside the code it plans. The working copy in `.hermes/plans/` stays as the scratch version; the copy under `docs/plans/` is the one that travels with the branch and reaches the next person.

**Naming:** follow the existing convention of the repo's plan folder if one exists (e.g. `YYYY-MM-DD_HHMM-<slug>.md`), so successive plans sort chronologically.

## Interaction style

- If the request is clear enough, write the plan directly.
- If no explicit instruction accompanies `/plan`, infer the task from the current conversation context.
- If it is genuinely underspecified, ask a brief clarifying question instead of guessing.
- After saving the plan, reply briefly with what you planned and the saved path.

---

# Writing the Plan Well

The rest of this skill is the craft of authoring a *good* implementation plan — the content that goes inside the markdown file above.

## Overview

Write comprehensive implementation plans assuming the implementer has zero context for the codebase and questionable taste. Document everything they need: which files to touch, complete code, testing commands, docs to check, how to verify. Give them bite-sized tasks. DRY. YAGNI. TDD. Frequent commits.

Assume the implementer is a skilled developer but knows almost nothing about the toolset or problem domain. Assume they don't know good test design very well.

**Core principle:** A good plan makes implementation obvious. If someone has to guess, the plan is incomplete.

## When a Full Implementation Plan Helps

**Always use before:**
- Implementing multi-step features
- Breaking down complex requirements
- Delegating to subagents via subagent-driven-development

**Don't skip when:**
- Feature seems simple (assumptions cause bugs)
- You plan to implement it yourself (future you needs guidance)
- Working alone (documentation matters)

## Bite-Sized Task Granularity

**Each task = 2-5 minutes of focused work.**

Every step is one action:
- "Write the failing test" — step
- "Run it to make sure it fails" — step
- "Implement the minimal code to make the test pass" — step
- "Run the tests and make sure they pass" — step
- "Commit" — step

**Too big:**
```markdown
### Task 1: Build authentication system
[50 lines of code across 5 files]
```

**Right size:**
```markdown
### Task 1: Create User model with email field
[10 lines, 1 file]

### Task 2: Add password hash field to User
[8 lines, 1 file]

### Task 3: Create password hashing utility
[15 lines, 1 file]
```

## Plan Document Structure

### Header (Required)

Every plan MUST start with:

```markdown
# [Feature Name] Implementation Plan

> **For Hermes:** Use subagent-driven-development skill to implement this plan task-by-task.

**Goal:** [One sentence describing what this builds]

**Architecture:** [2-3 sentences about approach]

**Tech Stack:** [Key technologies/libraries]

---
```

### Task Structure

Each task follows this format:

````markdown
### Task N: [Descriptive Name]

**Objective:** What this task accomplishes (one sentence)

**Files:**
- Create: `exact/path/to/new_file.py`
- Modify: `exact/path/to/existing.py:45-67` (line numbers if known)
- Test: `tests/path/to/test_file.py`

**Step 1: Write failing test**

```python
def test_specific_behavior():
    result = function(input)
    assert result == expected
```

**Step 2: Run test to verify failure**

Run: `pytest tests/path/test.py::test_specific_behavior -v`
Expected: FAIL — "function not defined"

**Step 3: Write minimal implementation**

```python
def function(input):
    return expected
```

**Step 4: Run test to verify pass**

Run: `pytest tests/path/test.py::test_specific_behavior -v`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/path/test.py src/path/file.py
git commit -m "feat: add specific feature"
```
````

## Writing Process

### Step 1: Understand Requirements

Read and understand:
- Feature requirements
- Design documents or user description
- Acceptance criteria
- Constraints

### Step 2: Explore the Codebase

Use Hermes tools to understand the project:

```python
# Understand project structure
search_files("*.py", target="files", path="src/")

# Look at similar features
search_files("similar_pattern", path="src/", file_glob="*.py")

# Check existing tests
search_files("*.py", target="files", path="tests/")

# Read key files
read_file("src/app.py")
```

### Step 2b: Inventory the Interface You Are Extending

When the plan grows an existing system (a daemon, an API, a CLI) rather than adding something isolated, enumerate the system's **real** surface before writing a single task — grep the source, don't infer from names:

- every CLI subcommand and its flags,
- every RPC/API method with params and response fields,
- every environment variable, with default and effect,
- every secret the new surface could touch and where it currently lives.

Write this inventory into the plan's Global Constraints. A plan built on assumed names sends the implementer to wire methods that do not exist; a plan that omits knobs leaves them invisible in the UI and pushes users back to hand-editing config files.

### Step 2b-bis: Verify every code example against the real signature before shipping it

A plan's code examples are the part an implementer copies verbatim, so an invented signature is worse than no example — it sends them to a function that does not exist, and they spend the first minutes of the task rediscovering the API the plan was supposed to hand them.

Before writing any example that calls an existing API, read the actual declaration — including the parameter types, not just the name and arity:

```bash
grep -n "pub fn connect" -A8 src/<module>.rs       # real params and return type
grep -n "pub struct Endpoint" -A8 src/<module>.rs  # is the argument a struct to build field-by-field?
grep -n "pub enum .*Command" -A25 src/<module>.rs   # which variants already exist?
```

Three shapes of wrongness this catches, each of which silently misleads:

- **Wrong parameter shape.** A plan that says `Client::new(addr)` when the real constructor takes a five-field struct is not a typo — the implementer hits it at step 1 of the task and has to re-derive the API.
- **A capability that already exists.** If the enum already has the variants the task claims to add, the task is scoped wrong: rewrite it as "the transport already carries these tags; what is missing is the payload and the high-level method", not "add the commands".
- **A wrapper that does not do what its name says.** Check the body of anything named `async`, `reconnect`, `stream` or `ffi` before planning work on it — a wrapper around a synchronous implementation is a different feature from its name.

When a signature genuinely cannot be confirmed, mark the example `// verify the signature before use` rather than guessing.

### Step 2c: Map the Dependency Order

For plans above ~5 tasks, add an explicit dependency graph (which task unblocks which, and the critical path) plus a **Definition of Done** — the observable end state that makes the plan complete. Executors use the graph to parallelize safely; the DoD stops "all tasks ticked" from being mistaken for "feature works".

### Step 3: Design Approach

Decide:
- Architecture pattern
- File organization
- Dependencies needed
- Testing strategy

### Step 4: Write Tasks

Create tasks in order:
1. Setup/infrastructure
2. Core functionality (TDD for each)
3. Edge cases
4. Integration
5. Cleanup/documentation

### Step 4b: Source the requirements from the repo's own intent files, and map them to scored components

When the plan is derived from an audit or a readiness table, the requirements are already written down in the repository — and a plan that invents its own goal list drifts from what the owner committed to. Before drafting tasks, read the intent files in this order: the roadmap, the maintainer's memo or letter to the coder, the auditor's letter, then the README's declared scope.

Turn each stated goal into a row — goal, its source file, the component it belongs to, that component's current score — and make that table the plan's first section. Two things fall out of it that a task list alone cannot show: which goals are *already* satisfied (do not re-plan them), and which goal each remaining task serves (so a task that serves none can be dropped).

**Put a wave for correcting false claims before the waves that implement.** If the README promises a feature the audit found dead, every task built on that promise is aimed at the wrong target. The first wave makes the documentation match the code; only then does implementation work mean anything.

**Correct the audit's own errors before propagating them into tasks.** A plan inherits its input's mistakes at a multiplier: a component scored on the wrong criterion becomes a wave of work against something that already worked. When a re-read of the source contradicts a score, fix the score in the audit *and* the task that descends from it — and say so in the plan, because the correction is a finding the next reader needs.

**Give the implementer the decisions you did not make.** Where a task has a fork (delete a module vs. rewrite it, one binding generator vs. another), recommend one, say why, and list it under open questions — a plan that silently picks for the owner hides a decision they may want to make.

### Step 5: Add Complete Details

For each task, include:
- **Exact file paths** (not "the config file" but `src/config/settings.py`)
- **Complete code examples** (not "add validation" but the actual code)
- **Exact commands** with expected output
- **Verification steps** that prove the task works

### Step 6: Review the Plan

Check:
- [ ] Tasks are sequential and logical
- [ ] Each task is bite-sized (2-5 min)
- [ ] File paths are exact
- [ ] Code examples are complete (copy-pasteable)
- [ ] Commands are exact with expected output
- [ ] No missing context
- [ ] DRY, YAGNI, TDD principles applied

## Principles

### DRY (Don't Repeat Yourself)

**Bad:** Copy-paste validation in 3 places
**Good:** Extract validation function, use everywhere

### YAGNI (You Aren't Gonna Need It)

**Bad:** Add "flexibility" for future requirements
**Good:** Implement only what's needed now

```python
# Bad — YAGNI violation
class User:
    def __init__(self, name, email):
        self.name = name
        self.email = email
        self.preferences = {}  # Not needed yet!
        self.metadata = {}     # Not needed yet!

# Good — YAGNI
class User:
    def __init__(self, name, email):
        self.name = name
        self.email = email
```

### TDD (Test-Driven Development)

Every task that produces code should include the full TDD cycle:
1. Write failing test
2. Run to verify failure
3. Write minimal code
4. Run to verify pass

See `test-driven-development` skill for details.

### Frequent Commits

Commit after every task:
```bash
git add [files]
git commit -m "type: description"
```

## Common Mistakes

### Vague Tasks

**Bad:** "Add authentication"
**Good:** "Create User model with email and password_hash fields"

### Incomplete Code

**Bad:** "Step 1: Add validation function"
**Good:** "Step 1: Add validation function" followed by the complete function code

### Missing Verification

**Bad:** "Step 3: Test it works"
**Good:** "Step 3: Run `pytest tests/test_auth.py -v`, expected: 3 passed"

### Missing File Paths

**Bad:** "Create the model file"
**Good:** "Create: `src/models/user.py`"

## Execution Handoff

After saving the plan, offer the execution approach:

**"Plan complete and saved. Ready to execute using subagent-driven-development — I'll dispatch a fresh subagent per task with two-stage review (spec compliance then code quality). Shall I proceed?"**

When executing, use the `subagent-driven-development` skill:
- Fresh `delegate_task` per task with full context
- Spec compliance review after each task
- Code quality review after spec passes
- Proceed only when both reviews approve

## Remember

```
Bite-sized tasks (2-5 min each)
Exact file paths
Complete code (copy-pasteable)
Exact commands with expected output
Verification steps
DRY, YAGNI, TDD
Frequent commits
```

**A good plan makes implementation obvious.**
