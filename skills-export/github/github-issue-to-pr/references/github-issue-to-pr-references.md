---
type: textbook-entry
topic: "GitHub Issue to PR Conversion: Complete Reference Guide"
status: "🟢 Изучено"
learned: "2026-08-15"
source: "https://github.com/harry0703/MoneyPrinterTurbo, https://github.com/clientIO/joint, https://github.com/withoneai/cli"
tags: ["#github-issue-to-pr", "#pr-conversion", "#ci-verification", "#issue-sweep", "#regression-testing"]
---

# GitHub Issue to PR Conversion: Complete Reference Guide

## Key Principles

1. **Never skip the issue thread read** - The live issue context (comments, maintainer decisions) is more important than the original issue body
2. **Always verify PR quality** - CI must pass, tests must be written, and the PR must represent a complete solution
3. **Fix the class, not just the symptom** - Address the root cause across all related code locations
4. **Document the fix** - Update the issue with PR link and key changes

## Step-by-Step Process

### 1. Read the Live Issue
```bash
# Read issue with full context
gh issue view <ISSUE_NUMBER> --comments

# Check for:
# - Latest issue comments (maintainer responses, new info)
# - Previous PR attempts (merged or open)
# - User clarifications or follow-up questions
# - Repository contribution guidelines
# - Issue template requirements
```

### 2. Sweep for Duplicates
```bash
# Check for existing PRs on the same issue
gh pr list --search "#<ISSUE_NUMBER>" --state all

# Check for similar issues by symptom
gh pr list --search "<ISSUE_SYMPTOM>" --state open

# Check recent commits to related files
git log --oneline -20 -- <relevant_files> | grep -i "<ISSUE_KEYWORDS>"
```

### 3. Validate Premise Against Current Code
```bash
# Reproduce the issue
gh issue view <ISSUE_NUMBER> --comments > issue_context.txt

# Create test to verify the problem exists
# (Use search_files to find relevant code paths)

# Check design intent
git log -p -S "<ISSUE_SYMBOL>" -- <relevant_files>
```

### 4. Define Acceptance Criteria
```markdown
## Acceptance Criteria
- [ ] All acceptance criteria from issue are met
- [ ] Tests added for new/changed functionality
- [ ] CI passes completely
- [ ] No new warnings/errors introduced
- [ ] Backward compatibility maintained
- [ ] Rollback plan documented
```

### 5. Implement & Verify
```bash
# Create branch
git checkout -b fix/<ISSUE_NUMBER>-<short-description>

# Write regression tests first
# (Use pytest, Jest, etc. as appropriate)

# Implement fix
# (Follow systematic debugging approach)

# Run full test suite
# Verify all related functionality still works

# Verify CI passes
# Check PR diff for unintended changes
```

### 7. Shepherd CI Honestly
```bash
# Check CI status
gh pr checks <PR_NUMBER>

# If CI fails:
#   - Check logs immediately
#   - Reproduce failure on default branch
#   - Fix and retry
#   - Never mark as "green" without verification

# Close the loop
gh issue comment <ISSUE_NUMBER> "PR #<PR_NUMBER> - fixed and verified"
```

## Pitfalls to Avoid

- [ ] Skipping duplicate PR sweep
- [ ] Implementing before validating premise
- [ ] Missing regression tests
- [ ] Not fixing sibling sites with same issue
- [ ] Not documenting PR link in issue
- [ ] Not verifying CI state before declaring success