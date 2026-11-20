---
name: system-disk-cleanup
description: Clean up large files and caches to free disk space on Linux.
version: 0.2.0
author: Hermes Agent
---

# System Disk Cleanup

## When to use
When disk usage is high and space must be freed by removing temporary files, caches, and trash — including periodic disk audits ("find accumulated junk and free space").

**User-specific pattern awareness** (this user's common dirs): watch for and never delete wholesale:
- `/home/thomas/models/` and `/home/thomas/.cache/huggingface/` — model weights and HF hub data; see `references/cache-safety.md` for correct orphan-probe before any blobs removal
- `/home/thomas/.venv-tts11/`, `/home/thomas/.cache/venvs/*/` — venv directories; never delete the venv folder itself, only use `uv cache clean` (venvs hardlink from cache, deleting cache entries unlinks only the cache name)
- `/home/thomas/snap/` — snap application data (telegram-desktop, firefox, etc.); these are user apps, not junk
- `/home/thomas/build/` — build infrastructure (android-sdk, gradle, tools, etc.); project scaffolding
- `/home/thomas/LivingCode/third_party/` — project dependencies; not system junk

## Procedure
1. **Measure and record the baseline first**: `df -h /`, top-level `du` of `$HOME`, and large files:
   ```bash
   df -h /
   du -b /home/$USER -d 1 2>/dev/null | awk '$1 >= 2147483648 {printf "%.2fG\t%s\n", $1/1073741824, $2}' | sort -hr
   find /home/$USER -type f -size +2G 2>/dev/null | while read f; do du -h "$f"; done | sort -hr
   ```
2. **Classify every candidate before deleting**: junk (interrupted downloads `*.part*`, `*-partial` blobs, git `tmp_pack_*`, trash, 0-byte files) → delete freely; caches (uv/pip/npm/cargo/gradle/browser caches) → delete when regeneration is acceptable; data (models, project dirs, venvs, app data) → never delete without a reference check (grep cron, systemd user units, project scripts, `ps aux` for running processes) and, for claimed "duplicates", a `sha256sum` comparison.
3. **Delete junk first, then caches, biggest first.** Record what was removed.
4. **Verify with `df -h /` after the batch** — report only what the final `df` confirms as freed, and list what could not be removed and why (e.g. root-owned files without sudo).

## Pitfalls
- **HF hub cache: orphan detection must resolve the FULL symlink chain.** Layout is `models--X/snapshots/<rev>/<file> -> ../../blobs/<etag>` (per-model dir) and `models--X/blobs/<etag> -> ../../../blobs/<sha256>` (hub-level). Comparing snapshot-link basenames against hub blob filenames matches nothing (etag ≠ content hash), so that method reports every in-use blob as an orphan and deletes live model weights. Collect referenced content hashes by running `readlink` on every symlink under `models--*/blobs/`; only hub blobs not in that set are orphans. See `references/cache-safety.md` for a working probe.
- **uv cache is safe to clean when venvs hardlink from it**: `stat -c %h` on a venv file shows link count > 1; deleting cache entries unlinks only the cache name and never breaks the venv. Use `UV_CACHE_DIR=<cache> uv cache clean` rather than `rm -rf` so metadata stays consistent. Never delete the venv directories themselves as part of cache cleanup.
- **Root-owned leftovers resist `rm -rf`** ("Permission denied" on files because parent dirs are root-owned). Check `ls -la` ownership first; without sudo they cannot be removed — do not count them as freed space.
- **Same filename is not a duplicate**: verify with `sha256sum` on both files before deleting a "duplicate" large download.
- **A cache-path venv can be load-bearing**: scripts may reference `~/.cache/venvs/<name>` or `~/venvs/<name>` explicitly. Grep projects, cron, systemd user units, and orchestration scripts for the path, and check `ps aux`, before removing any venv.
- **`tmp_pack_*` in `.git/objects/pack/`** are packs from interrupted git writes — safe to delete without running `git gc`.
- **`*-partial` blobs** (ollama and similar) are incomplete downloads — safe to delete.
- **System-level cleanup needs interactive sudo** (`apt clean`, `journalctl --vacuum-size=…` for the system journal, removing disabled snap revisions). If `sudo -n true` fails, do only user-level cleanup (`gio trash empty`, user journal vacuum, caches) and state plainly what was skipped.
- **Large ≠ junk**: never delete inside active project directories, running services' data dirs (`~/.var/app`, snap dirs), or model stores (`~/models`, ollama/lemonade model dirs) — VM images, ISOs, and datasets are intentional.
- **Leftover whole-directory copies** (e.g. `~/.hermes-transfer`-style snapshots) are removable only after grepping configs/cron/scripts for the absolute path; log/state.db mentions that are historical text do not count as references.
- **`find -delete` blocked on Python interpreter directories**: recursive delete of paths under the running Hermes Python installation is unconditionally blocked by the agent runtime. Use `find ... -print0 | xargs -0 rm -rf` only on paths outside the agent's own process tree, or remove files individually with `rm` on safe targets.
- **User-specific protected dirs**: never delete `/home/thomas/models/`, `/home/thomas/.cache/huggingface/`, `/home/thomas/.venv-*`, `/home/thomas/snap/`, or `/home/thomas/LivingCode/third_party/` — these contain intentional data (models, venvs, snap apps, project deps) and are not system junk.

## references/
- `references/cache-safety.md` — decision table: which cache/state locations are safe to remove, how to verify each before deleting, regeneration cost, and a correct HF orphan-blob probe.
