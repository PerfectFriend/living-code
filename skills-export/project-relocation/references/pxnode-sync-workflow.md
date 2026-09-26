# PXNode Synchronization Workflow

Specific workflow for synchronizing the XAudit/PXNode copy with the live ParanoidX node.

## When to Use
When you notice that the XAudit/PXNode copy is missing internal directories present in the live ParanoidX node (vpnchain, audit, sdk) causing build failures.

## Step-by-Step Process

1. **Identify missing directories**
   ```bash
   # Compare internal directories
   ls -la /home/thomas/ParanoidX/internal/
   ls -la /home/thomas/XAudit/PXNode/internal/
   ```

2. **Copy missing directories from live node**
   ```bash
   cp -r /home/thomas/ParanoidX/internal/vpnchain /home/thomas/XAudit/PXNode/internal/
   cp -r /home/thomas/ParanoidX/internal/audit /home/thomas/XAudit/PXNode/internal/
   cp -r /home/thomas/ParanoidX/internal/sdk /home/thomas/XAudit/PXNode/internal/
   ```

3. **Fix hardcoded imports**
   Replace github.com imports with local paths:
   ```bash
   # In Go files
   sed -i 's|github.com/PerfectFriend/ParanoidX/internal|ParanoidX/internal|g' $(find . -name "*.go")
   ```

4. **Fix function calls**
   Update function calls that changed signature:
   ```bash
   # Example: NewLinuxPaths now takes 3 parameters
   sed -i 's|NewLinuxPaths(\*dataDir, \*dataDir)|NewLinuxPaths(\*dataDir, \*dataDir, "")|g' $(find . -name "*.go")
   ```

5. **Add missing methods**
   Ensure required methods exist in internal packages (e.g., ShortState in store.DB)

6. **Verify build**
   ```bash
   cd /home/thomas/XAudit/PXNode && go build ./...
   ```

## Verification
After synchronization, verify that:
- All internal directories are present
- No github.com/PerfectFriend/ParanoidX/internal imports remain
- Go build succeeds without errors
- The node can start and maintain connections

## Pitfalls
- Forgetting to copy all three internal directories (vpnchain, audit, sdk) - all are needed
- Missing import replacements in deeply nested files
- Not updating function calls when signatures change between live and copy
- Overlooking that the live node may have additional methods or struct fields

## Related Skills
- project-relocation: General codebase relocation and de-hardcoding
- pxnode-node-development: Specifics of PXNode development workflow