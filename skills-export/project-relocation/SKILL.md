---
name: project-relocation
description: Use when relocating a codebase or de-hardcoding its paths.
---

# Project Relocation & Path De-Hardcoding

## First: resolve duplicate-copy chaos
Before ANY work in a "new" project folder, check for sibling copies:
```bash
find ~ -maxdepth 2 -iname "*<proj>*" -type d
find <old-root> -maxdepth 3 -name ".git" -type d   # which copies have real history?
```
Compare freshness: newest commit timestamps + LOC, not folder names. A folder named "audit"/"clean" may be months older than an unglamorous working copy.
**Ask the user which copy is canonical** if two exist — especially if another Hermes session may have created one. Two sessions editing two copies of the same project is a real failure mode; detect it early via divergent git logs.

## Relocation sequence
1. Inventory value vs junk per copy (`du -sh */`, `.git` presence, build artifacts).
2. Show the user a keep/delete list; get explicit confirmation before recursive deletes (approval gates will fire anyway).
3. Delete stale first: old snapshots without git, `*-work` drafts, then build junk (`.gradle/`, `build/`, `.kotlin/`, bundled gradle dists, seeds/APKs). This routinely frees hundreds of MB.
4. Copy the canonical repo into the target (`cp -r`), then strip local binaries (`*.old`, `*.prev*`, `*.test`) and verify `go build ./...` + tests BEFORE further edits.
+4.5. Verify internal directories: after copying, ensure that all internal directories present in the live node exist in the copy (e.g., internal/vpnchain, internal/audit, internal/sdk). If missing, copy them over from the live node.
5. Re-check git remotes point where the user wants.

## De-hardcoding absolute paths (Go example)
Scan after any move:
```bash
grep -rn "/home/<user>/<OldPath>" --include="*.go" --include="*.sh" \
  --include="*.kts" --include="*.yaml" --include="*.md" . | grep -v ".git/"
```
Fix in priority order:
1. **Docs/scripts**: replace with `<путь-установки>` placeholder or install-relative wording.
2. **Static assets served by handlers**: swap absolute path → relative (`dashboard/pages/login.html`) — works because the service runs from the repo root.
3. **Config/data lookups**: never hardcode; add a resolver function:
```go
func findDockerDir() string {
    if v := os.Getenv("PX_DOCKER_DIR"); v != "" { return v }
    candidates := []string{"docker"}
    if exe, err := os.Executable(); err == nil {
        exeDir := filepath.Dir(exe)
        candidates = append(candidates,
            filepath.Join(exeDir, "docker"),
            filepath.Join(filepath.Dir(exeDir), "docker"))
    }
    for _, c := range candidates {
        if st, err := os.Stat(c); err == nil && st.IsDir() { return c }
    }
    return "docker"
}
```
Env var override → binary-relative → CWD fallback. Then rebuild + full test suite + final grep must return 0 hits in *.go.

## Pitfalls
- `rm -rf` on big dirs times out silently behind approval gates — split deletions into several calls.
- Don't trust folder names or README dates for freshness; trust `git log`.
- Keep the old folder untouched until the new location builds and tests green.