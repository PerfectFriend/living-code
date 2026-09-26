---
name: system-disk-cleanup
description: Clean up large files and caches to free disk space on Linux.
version: 0.1.0
author: Hermes Agent
---

# System Disk Cleanup

## When to use
When disk usage is high and you need to free space by removing large temporary files, caches, and trash.

## Steps

1. **Identify large files (≥2 GB)**
   ```bash
   find /home/$USER -type f -size +2G 2>/dev/null | sort -h
   ```

2. **Identify large directories (>8 GB)**
   ```bash
   du -b /home/$USER -d 1 2>/dev/null | awk '$1 >= 8589934592 {printf "%.2fG\t%s\n", $1/1073741824, $2}' | sort -hr
   ```

3. **Review and optionally remove large files** (use with caution)
   - Example: `rm -rf /path/to/large/file`
   - Always verify before deletion.

4. **Empty the trash**
   ```bash
   gio trash empty   # or remove ~/.local/share/Trash/files/* and info/*
   ```

5. **Clear common caches**
   - Pip cache: `pip cache purge` or `rm -rf ~/.pip_cache`
   - NPM cache: `rm -rf ~/.npm`
   - Python bytecode: `find . -type d -name "__pycache__" -exec rm -rf {} +` (if needed)
   - Miscellaneous caches under `~/.cache`:
     ```bash
     rm -rf ~/.cache/ms-playwright ~/.cache/gopls ~/.cache/electron ~/.cache/pnpm \
            ~/.cache/goimports ~/.cache/electron-builder ~/.cache/node-gyp ~/.cache/appstream
     ```
   - Gradle caches: `rm -rf ~/.gradle/caches`

6. **Verify freed space**
   ```bash
   df -h /home
   ```

## Pitfalls
- Do not delete files inside active projects or virtual environments unless you are sure they are safe to remove.
- Some cache directories may be recreated automatically; removing them is safe but may cause a temporary slowdown on next use.
- Always double-check large file lists before deletion; some large files may be intentional (VM images, datasets).

## Verification
After cleanup, run `df -h /home` to confirm increased available space.

## References
- [Linux disk usage tools](https://www.linux.com/training-tutorials/how-check-disk-space-linux/)