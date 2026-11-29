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
- `/home/thomas/build/` — build infrastructure (android-sdk, gradle, tools, rustup); the toolchains themselves are protected, but `/home/thomas/build/cache/` (cargo-target, go-build, uv/pip/npm caches) is regenerable build output and is the largest safe win on this host (see Pitfalls)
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
4. **Verify with `df -h /` after the batch** — report only what the final `df` confirms as freed (`du -b` is apparent size and overestimates when hardlinks or running-binary inodes are involved; `df` is ground truth), and list what could not be removed and why (e.g. root-owned files without sudo).

## Pitfalls
- **HF hub cache: orphan detection must resolve the FULL symlink chain.** Layout is `models--X/snapshots/<rev>/<file> -> ../../blobs/<etag>` (per-model dir) and `models--X/blobs/<etag> -> ../../../blobs/<sha256>` (hub-level). Comparing snapshot-link basenames against hub blob filenames matches nothing (etag ≠ content hash), so that method reports every in-use blob as an orphan and deletes live model weights. Collect referenced content hashes by running `readlink` on every symlink under `models--*/blobs/`; only hub blobs not in that set are orphans. See `references/cache-safety.md` for a working probe.
- **uv cache is safe to clean when venvs hardlink from it**: `stat -c %h` on a venv file shows link count > 1; deleting cache entries unlinks only the cache name and never breaks the venv. Use `UV_CACHE_DIR=<cache> uv cache clean` rather than `rm -rf` so metadata stays consistent. Never delete the venv directories themselves as part of cache cleanup.
- **Root-owned leftovers resist `rm -rf`** ("Permission denied" on files because parent dirs are root-owned). Check `ls -la` ownership first; without sudo they cannot be removed — do not count them as freed space.
- **Same filename is not a duplicate**: verify with `sha256sum` on both files before deleting a "duplicate" large download.
- **A cache-path venv can be load-bearing**: scripts may reference `~/.cache/venvs/<name>` or `~/venvs/<name>` explicitly. Grep projects, cron, systemd user units, and orchestration scripts for the path, and check `ps aux`, before removing any venv.
- **`tmp_pack_*` in `.git/objects/pack/`** are packs from interrupted git writes — safe to delete without running `git gc`.
- **`*-partial` blobs** (ollama and similar) are incomplete downloads — safe to delete.
- **System-level cleanup: get a sudo ticket FIRST** — try `sudo -n true`; if that fails, trigger interactive sudo (the `-v` validation) through the terminal approval UI, which collects the password (never accept a password in chat). With a live ticket: vacuum the system journal (`journalctl --vacuum-size=200M` under `/var/log/journal`), purge the contents of `/var/lib/systemd/coredump/` and `/var/crash/` (app crash cores are pure junk), run `apt-get clean` plus `archives/partial`, and check `flatpak list --unused` / disabled snap revisions. If no ticket can be obtained, do user-level cleanup only (`gio trash empty`, `journalctl --user --vacuum-size=…` — the user journal often sits in /run tmpfs and frees no disk) and state plainly what was skipped.
- **Large ≠ junk**: never delete inside active project directories, running services' data dirs (`~/.var/app`, snap dirs), or model stores (`~/models`, ollama/lemonade model dirs) — VM images, ISOs, and datasets are intentional.
- **Leftover whole-directory copies** (e.g. `~/.hermes-transfer`-style snapshots) are removable only after grepping configs/cron/scripts for the absolute path; log/state.db mentions that are historical text do not count as references.
- **`find -delete` blocked on Python interpreter directories**: recursive delete of paths under the running Hermes Python installation is unconditionally blocked by the agent runtime. Use `find ... -print0 | xargs -0 rm -rf` only on paths outside the agent's own process tree, or remove files individually with `rm` on safe targets.
- **User-specific protected dirs**: never delete `/home/thomas/models/`, `/home/thomas/.cache/huggingface/`, `/home/thomas/.venv-*`, `/home/thomas/snap/`, or `/home/thomas/LivingCode/third_party/` — these contain intentional data (models, venvs, snap apps, project deps) and are not system junk.
- **Rust build output is the fattest junk on this host**: `~/build/cache/cargo-target*` (tens of GB) is compiler output, not a toolchain — delete it wholesale and let the next build recompile. Keep `~/build/rust/rustup` and `~/build/rust/cargo` (crate registry). Before deleting, check `pgrep -x cargo`/`pgrep -x rustc`: removing a target dir under a running build breaks that build. A daemon binary already running from the target dir is safe to unlink — the inode stays alive for the process and its blocks free only when it exits.
- **Check occupancy before deleting any directory**: `lsof | grep -c "<path>"` — many open handles mean the dir is in use. `fuser -m <dir>` on a directory reports the WHOLE filesystem and is a false positive; use `lsof`, not `fuser`, for per-directory checks.
- **`pgrep -f` self-matches your own shell**: the agent's wrapper command line contains the literal pattern, so a `pgrep -f <name>` "is it running?" gate finds your own bash and silently skips the deletion. Gate on `pgrep -x <binary>` for exact process names, or filter with `ps -eo pid,cmd | grep <pat> | grep -vE 'grep|bash -c|ps -eo'`.
- **A cache-path venv may be removed wholesale when nothing depends on it**: grep cron/systemd/scripts/skills for the path, then check `lsof` handles; with no references and no handles it is safe to delete — record that it must be rebuilt. (The uv-cache hardlink rule still applies to the cache itself: never delete the cache expecting a venv to survive by hardlink, and never delete a venv that references are found in.)
- **HF: removing a whole unused model dir beats orphan-blob surgery**: if the model is not referenced anywhere (cron, skills, config, scripts), delete `models--<org>--<name>` entirely; the elaborate blob-orphan probe (see `references/cache-safety.md`) is only needed for partially used models.
- **Flatpak: cache is disposable, config is not**: `~/.var/app/<app>/cache/*` is application cache and safe to purge; `~/.var/app/<app>/config` holds the profile/data — leave it alone.
- **Protocol scratch dirs**: enumerate `~/.hermes/cache/scratch` subdirs and delete per-subdir after a handle check (`lsof | grep <subdir>`) — never `rm -rf` the whole scratch, it is the live TMPDIR, and a running headless browser can hold `scratch/audit/`. Junk subdirs: `tgt-*` (purge when no CODER slot is running), `pytest-of-thomas`, `p4-ci-clone-*` — together tens of GB on this host.

## references/
- `references/cache-safety.md` — decision table: which cache/state locations are safe to remove, how to verify each before deleting, regeneration cost, and a correct HF orphan-blob probe.
