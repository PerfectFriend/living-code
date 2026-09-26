---
name: workspace-setup
description: Set up Hermes workspace with symlinks or directory changes.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
---

## Trigger

User needs to access files outside the default Hermes workspace (e.g., projects in `/home/thomas/XAudit`, external drives, or flash drives) while respecting Hermes' file‑system sandbox.

## How to satisfy

1. **Decide what to expose** – choose the external directory you want to work with (e.g., `/home/thomas/XAudit`, `/run/media/thomas/F2DB-14E5/backup/projects`).
2. **Create a symlink inside the Hermes workspace** – the workspace is the directory configured in `terminal.cwd` (default `~/models`).
   ```bash
   ln -s /path/to/external/dir  ~/models/external-name
   ```
   After this, you can refer to the external data via `external-name/...` in all Hermes file tools.
3. **Alternatively, change the workspace** – set `terminal.cwd` to the external directory (or a parent that contains symlinks).
   ```bash
   hermes config set terminal.cwd /path/to/desired/workspace
   ```
   Remember to also set `HERMES_HOME` if you want Hermes' internal state (config, skills, sessions) to live inside the new workspace:
   ```bash
   export HERMES_HOME=/path/to/desired/workspace/.hermes
   hermes config set terminal.cwd /path/to/desired/workspace
   ```
   You can make this permanent by editing `~/.hermes/config.yaml` or using `hermes config edit`.
4. **Set temporary directory if needed** – to avoid spilling temporary files outside the workspace, set `TMPDIR`:
   ```bash
   export TMPDIR=/path/to/desired/workspace/tmp
   mkdir -p $TMPDIR
   ```
5. **Verify access** – use `read_file` or `terminal` to confirm you can read/write files via the symlink or new workspace.
   Example:
   ```
   read_file(path="external-name/project/file.py")
   ```

## Pitfalls to avoid

- Do **not** modify protected directories such as `/home/thomas/ParanoidX` (the live relay node) – symlinks there are forbidden.
- Do not change `terminal.cwd` to a directory that Hermes does not have permission to read/write.
- Remember that symlinks must be created **inside** the Hermes workspace; pointing the workspace directly at a protected node may break internal Hermes operations.
- If you set `HERMES_HOME` to a new location, ensure the directory exists and is writable; otherwise Hermes will fail to start.
- Avoid creating circular symlinks that confuse the file‑system watcher.

## Verification

- After setting up a symlink, run `read_file` on a known file inside the target directory and confirm you get the expected content.
- After changing `terminal.cwd`, run `terminal(command="pwd")` to see the new working directory.
- After setting `HERMES_HOME`, restart Hermes (or start a new session) and check that `hermes doctor` reports the correct paths.

## Example

Suppose you want to work with your flash‑mounted repo at `/run/media/thomas/FLASH/Projects` and keep Hermes state inside your home:

```bash
# 1. Create symlink in default workspace (~models)
ln -s /run/media/thomas/FLASH/Projects  ~/models/flash-projects
# 2. Use it
read_file(path="flash-projects/some-repo/src/main.py")
```

If you prefer to keep everything under `/home/thomas/Work`:

```bash
mkdir -p /home/thomas/Work
ln -s /home/thomas/XAudit          /home/thomas/Work/XAudit
ln -s /run/media/thomas/F2DB-14E5/backup/projects /home/thomas/Work/backup
hermes config set terminal.cwd /home/thomas/Work
export HERMES_HOME=/home/thomas/Work/.hermes
export TMPDIR=/home/thomas/Work/tmp
```

Now all Hermes file tools operate relative to `/home/thomas/Work`.

---

## Related skills

- `hermes-agent` – for persistent configuration changes.
- `communication-preferences` – for tone and language preferences.

## Changelog

- 1.0.0: Initial release – workspace symlinking and `terminal.cwd`/`HERMES_HOME` guidance.