# Lesson: Verify Working Directory Before Audits

Always confirm the canonical working directory before starting project audits or refactoring work. This ensures:
- All operations occur in the intended project context
- Path searches and modifications are scoped correctly
- No accidental work on wrong project copies or backups

## Verification Steps
```bash
# 1. Confirm you're in the correct project root
pwd
# Should match expected project path (e.g., /home/thomas/XAudit/MatrixX)

# 2. Verify key project files exist
ls -la | grep -E "(build.gradle|pom.xml|Cargo.toml|go.mod|package.json|\.git)"

# 3. Check for unintended path scopes
# Ensure you're not in a backup, archive, or temporary directory
pwd | grep -v -E "(backup|archive|temp|tmp|\.trash)" || echo "WARNING: Possible incorrect directory"

# 4. For multi-project environments, confirm project identity
# Example for MatrixX:
grep -q "MatrixX" build.gradle.kts || echo "WARNING: May not be MatrixX project"

# 5. Document the verified context for audit logs
echo "Audit performed in: $(pwd)" >> audit-log.txt
```

## Why This Matters
- Prevents working on stale backups or wrong project copies
- Ensures path abstractions are applied to the correct codebase
- Maintains traceability for debt resolution and audit trails
- Follows the principle of keeping all code in ONE folder (user requirement)

## Related to Debt Resolution
When updating DEBTS.md or other ledger artifacts, always verify:
- You're in the project context the debt belongs to
- The debt description matches the actual code state
- Any verification commands are run from the correct directory