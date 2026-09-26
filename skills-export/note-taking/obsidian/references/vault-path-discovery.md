# Obsidian Vault Path — Session Discovery

**Context**: This skill (note-taking/obsidian) was used in a session where the actual Obsidian vault was discovered at `~/Documents/ObsidianVault` (no space), while the documented fallback path is `~/Documents/Obsidian Vault` (with space).

**Key Finding**: When `OBSIDIAN_VAULT_PATH` is unset:
1. First try: `~/Documents/ObsidianVault` (no space) — **this session's actual path**
2. Second try: `~/Documents/Obsidian Vault` (with space) — documented fallback
3. Last resort: terminal resolution via `hermes config` or manual check

**Why this matters**: File tools do not expand shell variables (`$OBSIDIAN_VAULT_PATH`). Always resolve to a concrete absolute path before calling `read_file`, `write_file`, `patch`, or `search_files`.

**Verification command**:
```bash
ls -la ~/Documents/
# Look for: ObsidianVault (no space) or Obsidian Vault (with space)
```

**Update this entry** if you relocate the vault or discover a different path in a future session. Append the new path below with the discovery date.