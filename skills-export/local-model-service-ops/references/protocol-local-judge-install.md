# Protocol Local-Judge Installation Recipe

Use this when a protocol gains a local model as a decision component (judge, verifier, router) and the
project ships an installer.

## Goal

A fresh machine that runs the project's installer ends up with a working local judge — no manual
commands, no second deployment step — while the optional warm service remains opt-in.

## Installer steps

1. **Create the venv.** Use the project's own venv layout (for example `venvs/<model>`), not a global
   Python install. Create it only if missing so re-runs are cheap.
2. **Install the bridge dependencies.** Keep them in the same venv the bridge entrypoint uses; a
   half-installed venv produces runtime import errors that look like model failures.
3. **Provide the checkpoint.** Fetch it once into a stable path and skip the download when it already
   exists. Log the final path so the bridge can be pointed at it without guessing.
4. **Install the bridge entrypoint** into the same location the protocol calls it from, and make it
   executable.
5. **Install the optional warm unit** by symlinking the repo unit file into the user systemd directory.
   Do not `enable` it and do not `start` it.
6. **Print a short status block**: venv path, checkpoint path, warm unit installed yes/no, warm unit
   enabled yes/no, warm unit active yes/no, and the exact command that would start it.

## Verification

```bash
# Cold path must work with the warm unit stopped
systemctl --user is-active <unit> || true
<bridge> --help
<judge-request>            # one real decision through the cold path

# Warm unit is installed but not enabled/started
systemctl --user is-enabled <unit> || true   # expect: disabled
systemctl --user is-active  <unit> || true   # expect: inactive
```

Then, only with explicit owner approval:

```bash
systemctl --user enable --now <unit>
systemctl --user is-active <unit>
```

## Idempotency test

Run the installer twice and assert:

- the venv directory was not recreated,
- the checkpoint was not re-downloaded (check its mtime or the marker file),
- the exit code is still 0 and the status block still reports the same paths.

## Adapter contract

If an existing utility depended on a remote-provider capability the local model does not expose
(for example per-token `logprobs`), keep the utility's public CLI and output shape and replace only the
backend:

1. Build the same request payload as before.
2. Call the local bridge in raw mode.
3. Read the bridge's own choice/confidence fields.
4. Map them onto the legacy output deterministically.
5. Return the local model identity separately so callers can tell judge output from remote output.

Unit-test the adapter by faking the bridge boundary (not HTTP, not the model), and keep one separate
cold-path probe that exercises the real bridge.
