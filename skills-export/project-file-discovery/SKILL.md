---
name: project-file-discovery
description: Find project files in Hermes when paths fail.
---

# Project File Discovery

When you cannot find a project in expected locations (e.g., /home/thomas/, /root/, etc.), follow these steps:

1. **Check common developer directories**
   - /home/<user>/projects, /home/<user>/dev, /home/<user>/code
   - /opt, /usr/local/src, /var/www
   - Use `find / -type d -name "<project-name>" 2>/dev/null | grep -v ".hermes"` to scan for directories by name.

2. **Look for version control markers**
   - Search for .git directories: `find / -type d -name ".git" 2>/dev/null`
   - Then check parent directories for project files.

3. **Use environment hints**
   - Check environment variables like PROJECT_HOME, WORKSPACE, or user-specific configs.
   - Look at running processes: `ps aux | grep -v grep | grep -E "(superguard|pxnode)"` to see binaries and infer cwd.

4. **Check mounted volumes**
   - Inspect `/mnt`, `/media`, `/run/media` for external drives or USB sticks where projects may be stored.
   - In Hermes, user often keeps backups on USB: check `/run/media/<user>/` for mounted drives.

5. **Leverage Hermes tooling**
   - Use `terminal` to run `find` or `locate` if available.
   - Use `read_file` on known config files (e.g., ~/.bashrc, ~/.zshrc) for path exports.
   - Use `search_files` for unique filenames (e.g., "Oxrana.tsx", "main.go").

6. **Ask the user**
   - If automated search fails, politely request the exact path to the project root.
   - Confirm with `ls -la <path>` and presence of key files (package.json, go.mod, Cargo.toml, etc.).

7. **Validate the project**
   - Once located, run appropriate build commands (e.g., `npm run build`, `go build ./...`) to confirm health.

## Pitfalls
- Assuming the project is in the current user's home directory without verification.
- Missing mounted external drives where user stores large projects.
- Confusing Hermes internal directories (.hermes) with user project directories.
- Overlooking case-sensitive filesystem mismatches.

## Verification
- After locating, list key files to ensure correct project.
- Run a quick health check (lint, build, or test) to confirm usability.