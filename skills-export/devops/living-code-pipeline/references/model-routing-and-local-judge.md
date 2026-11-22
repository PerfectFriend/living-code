# Model Routing and Local-Judge Integration

Use this reference when changing the remote LLM used by Living Code, adding a local judge, or diagnosing a model that appears in only some roles.

## Invariants

1. **One remote policy pair.** Every remote role resolves to the same approved `(model, provider)` pair unless the owner explicitly defines a second class.
2. **No hidden routes.** The engine allowlist, fallback pool, roster checker, wrapper arguments, repository cron registry, roster snapshot, global Hermes config, Hermes fallback list, live cron pins, the session compressor (`compression.compressor_model`), and MoA presets (`moa.presets.<name>.reference_models` and `.aggregator`) must agree.
3. **Local judge is a separate plane.** A local model may supply decisions, embeddings, or confidence, but it is not a remote-LLM fallback and does not justify retaining a second remote model.
4. **Preserve utility contracts.** When a remote provider lacks a capability, adapt the implementation behind the existing CLI and data shape. Do not fabricate the missing capability.
5. **Warm inference is optional.** The bridge must work cold. A warm unit may be installed, but it stays disabled and inactive until explicitly enabled.
6. **Deploy repository code before live routing.** A feature worktree is not the live runtime; merge or otherwise deploy it before changing live cron/config.
7. **Retired model ban.** When the owner bans a model (e.g., `nemotron-3.5-lightning-30b-a3b` for code destruction: empty strings, brackets, hallucinated comments), grep the entire repo, `~/.hermes/`, and all wrapper/prompt/script files for the old model id. Zero matches in active routing layers before committing.

## Routing-layer map

| Layer | Authoritative location | Change method | Verify |
|---|---|---|---|
| Engine allowlist and fallback pool | `scripts/living_code_agent_wrapper.py` | Edit the shared constants | Parse constants in tests; exercise one role |
| Roster gate | `scripts/check_roster.py` | Edit `ALLOWED_PAIRS` | Run the roster checker |
| Role wrappers | `scripts/wrappers/wrapper_*.sh` | Update the engine invocation arguments | Assert no hidden model literal remains |
| Repository cron registry | `jobs/jobs.json` | Update active `model` and `provider` fields | Parse JSON and assert every job |
| Role snapshot | `roster.json` | Update active `model` and `provider` fields | Parse JSON and assert every role |
| Global Hermes route | live `~/.hermes/config.yaml` | `hermes config set ...` | `hermes config get ...` |
| Hermes fallback chain | live Hermes config `fallback_providers` | `hermes config set fallback_providers.<i>.model/.provider` — the `fallback add`/`remove` verbs are TTY pickers, and `add` refuses the primary deployment | `hermes fallback list` |
| Session compressor | live config `compression.compressor_model` | `hermes config set compression.compressor_model <model>` | `hermes config get compression.compressor_model` |
| MoA presets | live config `moa.presets.<name>.reference_models[*]` and `.aggregator` | `hermes config set moa.presets.<name>.reference_models.<i>.model/.provider` and `.aggregator.model/.provider` | `hermes moa list`; YAML-parse every slot |
| Live per-job routes | live `~/.hermes/cron/jobs.json` | `hermes cron edit <id> --model ... --provider ...` | `hermes cron list` |
| Local judge adapter | `scripts/laya_bridge.py`, decision utilities | Keep bridge CLI stable; adapt utility internals | Contract tests plus cold-path probe |
| Installer and optional warm unit | `bin/install.sh`, `systemd/*.service` | Install venv/checkpoint; install unit without enabling it | Fresh-install test; `systemctl is-enabled`/`is-active` |

## Isolated-change workflow

```bash
git fetch origin
git status --short
git worktree add ../worktrees/<slug> -b feature/<slug> origin/main
```

If the primary checkout is dirty, do not stash or reset it. In the worktree, stage explicit paths only:

```bash
git diff --cached --name-only
git commit -m "chore(protocol): switch remote routing"
```

Deploy into the primary before flipping live routing: the live runtime is the primary checkout behind the `~/.hermes/scripts` symlink, so a committed feature worktree is still invisible to cron. `git merge` refuses while a dirty file overlaps the merge; when the primary's uncommitted foreign edits and your branch edits share a file, merge that one file by hand — `git merge-file` with the primary's working copy as ours, the merge-base blob as base, your branch's blob as theirs — and take the remaining files from the branch. Hunks in disjoint regions combine cleanly and the foreign edits survive byte-for-byte.

## Write invariant tests before editing

Prefer structured parsing over text search.

- Parse Python constants with `ast` instead of importing modules that may have side effects. A literal helper must handle `frozenset({...})`; plain `ast.literal_eval` rejects the constructor call and the test errors before asserting the invariant.
- Parse JSON registries with the JSON parser and compare every active `(model, provider)` pair.
- Parse YAML config with the YAML parser and assert both the primary route and fallback entries.
- Scan wrapper source for engine calls and assert the approved pair is present and no retired pair is passed.
- For an adapted utility, fake the judge adapter at its module boundary and assert the public return shape; separately test that the real adapter invokes the expected bridge CLI.

A useful repository switch test has these independent checks:

```python
assert wrapper_allowlist == frozenset({approved_pair})
assert wrapper_free_pool == (approved_pair,)
assert wrapper_default_pair == approved_pair
assert all(job_pair(job) == approved_pair for job in registry_jobs)
assert all(wrapper_pair(path) == approved_pair for path in role_wrappers)
assert config_primary_pair() == approved_pair
assert config_fallback_pairs() == [approved_pair]
assert not any('lightning' in str(job.get('model', '')) for job in registry_jobs)
```

Do not force `model_snapshot` or `provider_snapshot` fields to the new pair merely to make a grep clean. Classify them as archival unless current Hermes source proves they still select a route.

### Verification after any edit

After changing any routing layer, verify before declaring complete:
1. Read back the changed file
2. Grep the repo and `~/.hermes/` for the old model id — zero matches in active layers
3. Run `python3 -m py_compile` on every touched Python file
4. Exercise the affected path live (real role, real tool call)
5. Read back `hermes cron list` and `hermes config get` to confirm effective route

Do not claim the switch is done; prove it.

## Change the repository planes

1. Define the approved pair once in the engine and derive the allowlist, fallback pool, and default from it.
2. Make the fallback chain contain unique pairs. Under a one-model policy, the chain ends at that model instead of retrying the same pair indefinitely.
3. Update the roster checker from the same policy.
4. Update wrapper invocations, the repository cron registry, and the roster snapshot.
5. Update the tracked Hermes config template if the repository ships one.
6. Update documentation and model maps after code and tests are green; mark retired models as historical rather than silently deleting history.

## Change live routing

```bash
hermes config set model.default nvidia/nemotron-3.5-super-vl-120b-a12b
hermes config set model.provider nvidia
hermes fallback --help
hermes fallback list
hermes cron list
hermes cron edit <job_id> --model nvidia/nemotron-3.5-super-vl-120b-a12b --provider nvidia
```

Read back the exact target after every state-changing command.

Non-interactive editing: the `hermes fallback add`/`remove`/`clear` and `hermes moa configure` verbs are interactive TTY pickers — unusable from an agent session — and `fallback add` also refuses a deployment identical to the primary. Edit these contours with `hermes config set` on nested paths: a numeric segment addresses an existing list entry (`fallback_providers.0.model`, `moa.presets.default.reference_models.0.model`), a plain dotted path addresses scalar leaves (`compression.compressor_model`), and lists are never grown — index only entries that already exist. MoA `presets.<name>` keys shadow the legacy flat `moa.reference_models`/`moa.aggregator` at read time, but the flat keys still hold retired-model literals: update both, or the next repository-wide model grep reports a route that no longer selects anything.

Model ids are endpoint-specific, not universal: on NVIDIA NIM, nemotron ids need the `nvidia/` prefix (the bare id 404s) while partner models keep their own namespace (`minimaxai/minimax-m3.1-flash`). Copy the id from a route already proven live on that endpoint, never from another provider's catalog. Do not use `nemotron-3.5-lightning-30b-a3b` — it is banned by owner mandate.

Terminal commands can each gate on the owner's approval — run N per-job `hermes cron edit` switches as one shell-loop script so the owner approves once, not N times, and treat an approval-timeout block as a hard stop for that step: ask, do not re-run the command or reach the same outcome by another path.

## Fallback chain construction

The chain is built by the engine, not by prose. Two invariants decide its shape:

1. **Requested pair first, always.** Build it as `[requested] + local_fallbacks + cloud_tail`. A
   membership test such as `want in FREE_POOL` silently removes the local coder model from the
   chain — the run then continues on the cloud pair and reports success, so the drift is invisible
   unless the chain itself is printed.
2. **Cloud tail ordered by the owner's rating.** Sort the tail by the rating table the owner
   supplies, highest first, and exclude models that are not for the role class (translation,
   calibration, physics) regardless of their rating. Do not merge `FREE_POOL` back into the sorted
   tail: insertion order then places a lower-rated model ahead of a higher-rated one.

Local fallbacks come before the cloud tail, because the owner's policy is that coders run on local
models and the cloud is only a fallback when the local chain fails.

Pool membership is **reversible**. When the owner re-admits a model he previously removed, restore
it in the same change in: the engine allowlist, the dead-model list (if present), the roster gate
allowlist, the Hermes provider catalog (`providers.<p>.models.<id>`) and the reasoning overrides.
A removal in one layer only leaves the model half-available.

Verify the effective chain instead of trusting the code: run one wrapper with `PYTHONUNBUFFERED=1`
and grep its chain line. Python block-buffers stdout when piped, so without that variable the chain
line never reaches captured output.

A route that answers over raw HTTP but is not yet wired into the agent framework is a partially
wired route — report it as such, never as an integrated local model.

## Release-gate determinism

The release gate is a deterministic reconciliation, so its inputs must be deterministic too:

- **Count only open findings.** Counting every historical entry of a project's own defect registry
  as a fresh finding makes the gate unsatisfiable — every project stays blocked forever and the
  conveyor never ships. Scope the count to the current audit or to entries added since the previous
  audit.
- **Read pytest exit codes correctly.** `1` = tests failed, `5` = no tests collected, `4` = usage
  error (for example an unknown option like `--timeout` when `pytest-timeout` is not installed).
  Report a usage error as a broken gate script, not as a failing suite, and do not add a
  plugin-dependent flag to a gate script without checking that the plugin is present.
- **Absence of data is a failure, but stale data is not a finding.** A missing report fails the gate;
  a report from an earlier cycle must not be counted as a new defect.

## Local-judge adapter contract

A decision utility may depend on `logprobs` while the approved remote model returns only text. Probe the candidate pair raw first — one POST — and check whether the response carries `logprobs` at all; that answer decides whether the utility must move its verdict to the local judge. Keep the utility's command-line interface and output keys, but source the verdict from the local bridge:

1. Build the judge request with the existing state, question, and options.
2. Invoke the bridge in raw mode with the local Laya Python and service-policy flags already supported by the bridge.
3. Read the bridge response's choice and confidence fields.
4. Map them to the legacy public output shape deterministically.
5. Return the local model identity separately so callers can distinguish judge output from remote-model output.

Unit tests must fake the bridge boundary, not the HTTP or model layers. A separate cold-path probe must prove the same path works with the warm service stopped.

## Installer contract for an optional local model

The installer owns the complete local setup:

1. Create the dedicated virtual environment.
2. Fetch or link the required checkpoint.
3. Install the bridge and optional warm unit.
4. Do not enable or start the warm unit automatically.
5. Leave the cold bridge path operational.

Validate from a clean prefix: installation is idempotent, the bridge can answer one decision cold, and the warm unit reports disabled and inactive unless explicitly enabled.

## Verification matrix

Run all applicable checks before declaring the switch complete:

- [ ] Focused invariant tests fail before the change and pass after it.
- [ ] Repository-wide searches classify every retired-model hit as archival or prose.
- [ ] Engine, roster gate, wrappers, registry, roster snapshot, global config, fallback list, compressor model, MoA presets, and live cron all show one pair.
- [ ] `hermes cron list` confirms the live effective route.
- [ ] A real remote role returns non-empty content.
- [ ] A real tool-call role exercises at least one tool.
- [ ] The adapted decision utility preserves its CLI/output contract.
- [ ] The local judge answers with the warm service stopped.
- [ ] The optional warm unit is installed but disabled and inactive.
- [ ] The commit contains only intended files.
