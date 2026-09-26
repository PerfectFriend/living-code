# XAudit — skill for auditing projects in /home/thomas/XAudit/

**Trigger:** `skill_view(name="x-audit")` or invoke via `skill_manage(action="create", name="x-audit")`

**Purpose:** Fast audit of new projects dropped into `/home/thomas/XAudit/<name>/`. Run audit in parallel across Python / Go / frontend stacks, output structured MD report, send to Telegram topic 252, optionally fix CRITICAL guards and tests.

**Core workflow:**

```
1. rsync -a --exclude={node_modules,.venv,.git,bin} /source/ /home/thomas/XAudit/<name>/
2. Detect stack: go.mod? -> Go audit. Python scripts? -> Python audit. Node/TS? -> Frontend audit.
3. Run automated checks:
   - go build ./... / go vet ./... / go test ./...
   - python3 -c "import ast; [ast.parse(open(f).read()) for f in scripts/*.py]"
   - grep -rnriE '(password|secret|token|key)\s*[:=]\s*["\'][A-Za-z0-9]{16,}["\']' .
   - check for hardcoded Host header bypasses, path traversal, empty catch blocks
4. Apply fixes (CRITICAL first): middleware guards, deleteConfigFile path traversal, test rewrites.
5. Run final build+vet+test suite.
6. Generate /home/thomas/XAudit/<name>/AUDIT_REPORT.md in Russian.
7. Prompt user: deliver via `hermes send --to telegram "MEDIA:/absolute/path/to/AUDIT_REPORT.md"` to topic 252.
```

**Delivered reports** include sections: architecture summary, CRITICAL/HIGH/MEDIUM findings with file:line, refactoring priority list, evolution roadmap to RC, guard patches applied, test modifications.

**Example invocation:**
```
skill_manage(action="create", name="x-audit",
  content="# XAudit skill...")
```

Then: `bash run_xaudit.sh /home/thomas/SuperGuard/` will auto-discover the stack, run checks, apply fixes, and deliver the report.

---

*Created: 2026-08-22. Based on audit patterns for SuperGuard Alarm and PXNode ParanoidX.*