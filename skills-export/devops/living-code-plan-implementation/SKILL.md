---
name: living-code-plan-implementation
description: Implement PLAN.md items top-down in Living Code projects.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [living-code, plan-implementation, evolution, top-down]
---

# Living Code PLAN Implementation

Class-level skill for implementing PLAN.md evolution items top-down in Living Code projects (e.g., elemental-life-2 cycle 28: items 51-60).

## When to Use

Use when a Living Code project's PLAN.md contains numbered, unclosed evolution items that must be implemented one at a time in numerical order, with each item fully verified before proceeding to the next.

## Trigger

Use when a Living Code project has PLAN.md with unclosed (`- [ ]`) evolution items and the next step is to implement them sequentially, top-down.

## Always-On Rules

1. **Top-down order**: Implement PLAN items strictly in numerical order (51, then 52, then 53). Never skip ahead. The user trusts the sequence.
2. **Core first**: Add the feature to the core module (`elemental_life_2_core.py` or equivalent) before touching CLI or tests.
3. **CLI second**: Add the corresponding flag to `run_elemental_life_cli.py` and wire it to the core method.
4. **Test third**: Add a pytest in `tests/test_cycleXX.py` that exercises the feature end-to-end (temp file, real assertions).
5. **PLAN.md mark**: Change `- [ ] N. Item` to `- [x] N. Item (+implementation note)` with date and what was built.
6. **Commit & push**: Commit only source files (never generated `graphify-out/` cache). Push to the project's `local-github` remote.
7. **Verify**: Run `py_compile` on the core module, then `pytest tests/test_cycleXX.py -v`. All tests must pass before declaring the item complete.
8. **No empty code**: Never insert empty strings, unclosed brackets/quotes, or placeholder comments instead of real code.
9. **Owner verification law**: After every edit, read back the changed file, grep for the old value, run syntax checks, and exercise the path live. Prove it — don't claim it.

## Step-by-Step Procedure

### Step 1 — Read PLAN.md and identify the next item

```bash
head -60 /home/thomas/LivingCode/Projects/<project>/PLAN.md
```

Find the first `- [ ]` item in numerical order.

### Step 2 — Implement in core module

Open `elemental_life_2_core.py` (or project equivalent). Add the method to the main engine class. Use static CSS/JS strings — **never f-strings for JS portions** (Python f-string `{{data.cycle}}` collides with JS template literals `${data.cycle}`). Use `.replace("'", '"')` for JSON-serializing Python dicts into HTML data attributes.

### Step 3 — Add CLI flag

In `run_elemental_life_cli.py`:
- Add `parser.add_argument("--<flag>", ...)` near other export flags
- Add `if args.<flag>:` block calling the core method
- Print confirmation with output path

### Step 4 — Write pytest

Create `tests/test_cycleXX.py`:
- Import `ElementalLife2Engine`, `ElementalLife2State`
- Build a fresh engine with known history states
- Call the method, write to temp file
- Assert file exists, contains expected markers (timeline segments, statuses, current cycle)
- Test edge case: empty history → only current state

### Step 5 — Update PLAN.md

```markdown
- [x] 51. Item name (+2026-11-03: implementation note)
```

### Step 6 — Commit and push

```bash
cd /home/thomas/LivingCode/Projects/<project>
git add PLAN.md <core_module> <cli_module> tests/test_cycleXX.py
git commit -m "..."
git push local-github master
```

## Pitfalls

- **graphify-out/ is generated cache**: Never commit it. `git add` only source files explicitly.
- **f-string + JS template literal collision**: In Python f-strings, `{{` produces `{` and `}}` produces `}`. JS `${data.cycle}` inside an f-string breaks. Solution: extract CSS and JS into static triple-quoted string variables, use f-string only for Python variable interpolation.
- **Stale model in file headers**: read the live `PROTOCOL_MODEL` from the engine (`orchestration/scripts/living_code_agent_wrapper.py`) and write that; models matching `BANNED_MODEL_SUBSTRINGS` are rejected with exit(3) before any API call — never write a banned model name into code, configs, or wrappers.
- **Partial commit**: Don't leave uncommitted changes in the working tree. Commit everything related to the item before moving to the next.
- **`--state` is both input and output**: CLI commands like `--rollback-and-branch` load state from `--state` and save the rolled-back state back to the *same* `--state` file. When testing via CLI subprocess, verify the state file was overwritten with the new state — there is no separate output file for this flag.
- **`evolve_if_allowed` returns a dict, not the engine**: It returns `{"evolved": bool, "reason": str, ...}`. When `evolved` is False, the engine state is unchanged — check `evolved` before asserting the state advanced.
- **Unverified declaration**: Don't mark a PLAN item complete until the pytest passes and you've read back the changed files.

## Example: PLAN #51 (export_timeline_html)

Reference implementation in `elemental-life-2/elemental_life_2_core.py`:
- `export_timeline_html(self, filepath)` — generates self-contained HTML with Gantt-style timeline, status color-coding, hover tooltips
- CLI flag `--export-timeline` → calls `engine.export_timeline_html(args.export_timeline)`
- Tests in `tests/test_cycle28.py` — 2 tests pass
- PLAN.md item 51 marked `[x]`

## Verification Checklist

- [ ] `py_compile` passes on all edited Python files
- [ ] `pytest tests/test_cycleXX.py -v` — all tests pass
- [ ] PLAN.md item marked `[x]` with implementation note
- [ ] Commit pushed to `local-github master`
- [ ] `git status` clean for the project
- [ ] No `graphify-out/` or other generated cache committed