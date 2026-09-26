---
name: paranoidx-dev-sync
description: Keep ParanoidX internals synced between live and dev.
category: devops
---

Use when developing ParanoidX and need to keep the internal packages in sync between the live node (`~/.local/share/ParanoidX`) and the development copy (usually `~/XAudit/ParanoidX`) to avoid build failures caused by missing directories or outdated imports.

## Why
The live node contains updated internal code (e.g., `internal/vpnchain`, `internal/audit`, `internal/sdk`) that may not be present in the development fork. Building the fork without these leads to compile errors.

## Steps
1. **Identify missing directories**  
   Compare the live internal tree with the dev copy:
   ```bash
   diff -r --brief ~/.local/share/ParanoidX/internal ~/XAudit/ParanoidX/internal 2>/dev/null | grep "Only in"
   ```
2. **Copy missing directories**  
   For each missing directory (e.g., `vpnchain`, `audit`, `sdk`):
   ```bash
   cp -r ~/.local/share/ParanoidX/internal/<dir> ~/XAudit/ParanoidX/internal/
   ```
3. **Fix import paths**  
   Replace any `github.com/PerfectFriend/ParanoidX` imports with the local `ParanoidX/internal` equivalent:
   ```bash
   find ~/XAudit/ParanoidX -name '*.go' -exec sed -i 's|github.com/PerfectFriend/ParanoidX|ParanoidX/internal|g' {} +
   ```
4. **Add missing methods**  
   If the build complains about missing methods (e.g., `ShortState` on `*store.DB`), add them to the relevant file (see `references/add-shortstate.md` for an example).
5. **Verify the build**  
   From the development copy root:
   ```bash
   cd ~/XAudit/ParanoidX && go build ./...
   ```
   Ensure no errors remain.

## Pitfalls
- Forgetting to copy the `internal/sdk` directory leads to undefined types like `Config` or `DB`.
- Leaving `github.com` imports causes the compiler to look for external modules that are not available.
- Adding a method with the wrong signature (e.g., missing pointer receiver) will still cause compile errors.
- The `dataDir` flag may need a third empty string argument for `BinDir` when calling `paths.NewLinuxPaths`.

## Verification
After completing the steps, run the node in a test mode to confirm it starts without panics:
```bash
~/XAudit/ParanoidX/cmd/ParanoidX/ParanoidX -data /tmp/paranoid-test &
```
Check logs for startup messages.

## References
- `references/add-shortstate.md` – example of adding the `ShortState` method to `store.DB`.
- `references/import-fix-pattern.md` – sed pattern for import replacement.