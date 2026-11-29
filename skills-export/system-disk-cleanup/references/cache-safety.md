# Cache & state safety table

Which locations are safe to remove during disk cleanup, how to verify each one
first, and what regeneration costs. Verify, then delete — never the reverse.

| Target | Safe? | Verify before deleting | Regeneration cost |
|---|---|---|---|
| `~/.cache/huggingface/hub/blobs/*` — only unreferenced blobs | Orphans only | Resolve full symlink chain (probe below); a hub blob is orphan iff no `models--*/blobs/<etag>` symlink targets it | Re-download from HF hub |
| uv cache (`UV_CACHE_DIR`, often `~/build/cache/uv`) | Yes, via `uv cache clean` | venv files hardlinked from cache: `stat -c %h <venv-file>` shows link count > 1 | Re-download wheels |
| pip cache (`PIP_CACHE_DIR`) | Yes | — | Re-download packages |
| npm cache (`~/.npm`, `npm_config_cache`) | Yes, `npm cache clean --force` | — | Re-download packages |
| `CARGO_TARGET_DIR` | Yes | Confirm it is a shared build-artifact dir, not a project root | Full cargo rebuild |
| `GRADLE_USER_HOME/caches` | Yes; keep `wrapper/` and `daemon/` | — | Re-download Gradle deps |
| `~/.cache/ms-playwright`, `pnpm`, `electron`, `electron-builder`, `node-gyp`, `goimports`, `gopls`, `appstream`, stale browser-profile backups in `~/.cache` | Yes | — | Re-download on next use |
| `*-partial` blobs (ollama `models/blobs/`, etc.) | Yes | — | None (incomplete download) |
| `.git/objects/pack/tmp_pack_*` | Yes | — | None (interrupted pack) |
| Trash | Yes, `gio trash empty` | — | None |
| `~/.hermes/cache/scratch/` junk subdirs (`tgt-*`, `pytest-of-thomas`, `p4-ci-clone-*`) | Yes, per-subdir only | `lsof | grep <subdir>` per target; never wipe whole scratch (live TMPDIR); keep `audit/` while its browser runs | Rebuilt on next run |
| Downloads: `*.part*`, `*.part_aa`…, 0-byte files | Yes | — | None |
| Claimed "duplicate" large files | Only if `sha256sum` equal | Hash both files; keep one copy | None |
| venvs anywhere (`~/venvs/*`, `~/.venv-*`, `~/.cache/venvs/*`, `/opt/*/venv`) | Only if unreferenced | `grep -r <path>` in cron, systemd units, project scripts AND skills; `lsof` handles; `ps aux` — state.db/log mentions are historical text, not references | Recreate venv |
| Whole-dir leftover copies (transfer/snapshot dirs) | Only if nothing references the absolute path | grep configs, cron, scripts for the path | None (it is a copy) |
| apt archives (`apt-get clean` + `archives/partial`), system journal `/var/log/journal` (`journalctl --vacuum-size=200M`), coredumps `/var/lib/systemd/coredump`, `/var/crash`, disabled snap revisions | Needs sudo | obtain a sudo ticket first (`sudo -n true`, else interactive approval — password via terminal UI, never chat); if unavailable, skip and say so | Re-download on demand |
| `~/models`, project dirs, `~/.var/app`, snap dirs, `state.db` | NO | — | — |

## Correct HF orphan-blob probe

Snapshot links carry etags, hub blobs carry content sha256 — resolve the chain:

```python
import os, re
hub = os.path.expanduser("~/.cache/huggingface/hub")
hexre = re.compile(r"^[0-9a-f]{64}$")
ref = set()
for m in os.listdir(hub):                       # per-model dirs
    if not m.startswith("models--"): continue
    bdir = os.path.join(hub, m, "blobs")
    if os.path.isdir(bdir):
        for f in os.listdir(bdir):
            p = os.path.join(bdir, f)
            if os.path.islink(p):
                ref.add(os.path.basename(os.readlink(p)))   # content hash
orphans = []
for d in os.listdir(os.path.join(hub, "blobs")):
    sub = os.path.join(hub, "blobs", d)
    if os.path.isdir(sub):
        for f in os.listdir(sub):
            if hexre.match(f) and f not in ref:
                orphans.append(os.path.join(sub, f))
# delete orphan, orphan.lock, orphan.refs; then prune empty subdirs
```

Sanity check after any deletion: count symlinks whose target is missing —
`find models--* -type l ! -exec test -e {} \; -print` must not grow.
