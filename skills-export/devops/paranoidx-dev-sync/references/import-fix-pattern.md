# Import replacement pattern for ParanoidX development

When syncing the live node internal packages to the development copy, you'll often find leftover `github.com/PerfectFriend/ParanoidX` imports that need to be replaced with local `ParanoidX/internal` paths.

## Recommended sed command

```bash
find ~/XAudit/ParanoidX -name '*.go' -exec sed -i 's|github.com/PerfectFriend/ParanoidX|ParanoidX/internal|g' {} +
```

## Why this works
- The live node uses absolute internal paths (e.g., `ParanoidX/internal/store`) while the development fork may still have external module references.
- This replacement ensures the compiler looks for packages in the local workspace rather than trying to download external modules.
- The `g` flag replaces all occurrences in each file.
- Using `-i` edits files in place; `-exec` applies the command to each `.go` file found.

## Verification
After running the command, verify no external imports remain:
```bash
grep -r "github.com/PerfectFriend/ParanoidX" ~/XAudit/ParanoidX || echo "No external imports found"
```

## Alternative: per-file patch
If you prefer more control, you can edit files individually:
```bash
sed -i 's|github.com/PerfectFriend/ParanoidX|ParanoidX/internal|g' path/to/file.go
```