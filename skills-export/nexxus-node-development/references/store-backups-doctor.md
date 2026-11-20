# Store backups & doctor (NeXXus RC1 task R3)

Module: `crates/nexxus-node/src/backup.rs`. UI: «Бэкапы хранилища» + «Здоровье — doctor» panels in the settings tab of `nexxus-desktop`.

## Model

- **Backup** = file-level copy of the redb store into `<store_dir>/backups/<name>/store.redb` plus `manifest.json`:
  `name, created_at, store_file, sha256, size_bytes, chunk_count, merkle_root (of chunk hashes), encrypted_at_rest, nexxus_version`.
- File copy of a LIVE store is a consistent snapshot: redb is copy-on-write with a single writer, so the file on disk is always valid. Copy target gets mode 0600; manifest is written atomically (tmp + rename).
- **redb 2.x has NO `Database::backup()` and NO read-only open.** `ChunkStore::open` is read-write and may repair/modify the file on open. Consequences:
  - backups are plain `fs::copy` (no redb API needed);
  - `verify_backup` checks sha256 on the ORIGINAL but opens a **temp copy** in `std::env::temp_dir()` for the chunk-count check — opening the original would mutate it and make the NEXT verify fail with sha256 mismatch (this exact regression is covered by `verify_is_idempotent_and_does_not_modify_backup_file`).
- **Backup names must be unique per call**: `backup-<unix_secs>-<millis%1000>`. Two backups within the same second used to share one directory; the second copy overwrote the file while the manifest described the first → sha256 mismatch on verify.
- **Restore never touches a live store.** API `node_backup_restore {name, confirm:true}` verifies the manifest, then writes `<store>.restore-candidate.redb` next to the live store (0600) and returns `{status:"staged", candidate, note}`. The actual swap is `nexxusd restore <name> [store]` with the daemon stopped (redb flock = one process per store file).

## API surface (local WS, via `node_api_cmd` in the monitor)

| Method | Params | Returns |
|---|---|---|
| `node_backup` | — | manifest JSON |
| `node_backup_list` | — | array of manifests, newest first |
| `node_backup_verify` | `{name}` | `{name, ok, detail, sha256, chunk_count, created_at}`; names with `/` or `..` are rejected |
| `node_backup_restore` | `{name, confirm:true}` | `{status:"staged", candidate, note}`; without confirm → ERR |
| `node_doctor` | — | `{store_path, store_perms_ok, chunk_count, merkle_root, encrypted_at_rest, identity_initialized, seed_vault_exists, backups, problems[]}` |

## CLI (daemon stopped for `restore`)

```
nexxusd doctor [store]        # JSON DoctorReport, exit 1 if problems non-empty
nexxusd backup [store]        # create backup, print manifest
nexxusd backups [store]       # list + verify each: name chunks sha256 verified detail
nexxusd restore <name> [store]  # verified swap over the store file (0600)
```

## UI wiring

`nexxus-desktop/src/main.js`: `refreshBackups`, `createBackup`, `verifyBackup`, `restoreBackup` (confirm dialog), `runDoctor` — all via `api('node_*')`; buttons `btn-backup-*`, `btn-doctor`; all wired in `refreshActivePane()` under `case 'settings'` together with `refreshTgStatus/refreshIdentity/refreshVault`. Element ids must exist in `index.html` (`backup-list`, `backup-restore-name`, `backup-result`, `doctor-box`) — the npm id/invoke consistency tests catch mismatches.

## Live smoke recipe (api_probe against a freshly rebuilt+restarted daemon)

```
NEXXUS_API_ADDR=127.0.0.1:<api-port> cargo run --bin api_probe -- node_backup
# -> "name": "backup-<ts>-<ms>"
... node_backup_verify '{"name":"..."}'   # ok:true — run TWICE, both must be ok
... node_backup_restore '{"name":"..."}'  # ERR: confirm required
... node_backup_restore '{"name":"...","confirm":true}'  # status:"staged" + candidate path
ls ~/.nexxus/*.restore-candidate.redb     # exists
... node_doctor                            # encrypted_at_rest:true, identity_initialized:true,
                                           # seed_vault_exists:true, backups:1, store_perms_ok:true
```

## Tests

`backup.rs` tests (7): backup/list/verify roundtrip; tampered file detected (sha256 mismatch); bad name rejected; verify idempotent and does not modify the backup file; restore candidate written while live store bytes are unchanged; `swap_backup` restores backup state; doctor reports identity/vault/backup count.
