# Publishing a Rust crate to crates.io — metadata, verification, CI

## Required `[package]` metadata

```toml
[package]
name = "<crate>"
version = "0.99.1"
edition = "2021"
rust-version = "1.87"          # in [package], NOT [lib]
license = "MIT"
description = "One or two sentences, no marketing adjectives."
readme = "README.md"
repository = "https://github.com/<owner>/<repo>"
homepage = "https://github.com/<owner>/<repo>"
documentation = "https://docs.rs/<crate>"
keywords = ["kw1", "kw2", "kw3"]              # max 5
categories = ["network-programming", "cryptography"]  # max 5
exclude = ["simplexmq/", "spec/", "docs/", "scripts/", ".github/"]
```

- `rust-version` under `[lib]` is **silently ignored** (cargo warns `unused manifest key`) — crates.io then
  records no MSRV.
- `keywords` / `categories` have a hard limit of 5 each; excess values are a hard error, not a warning.
- `exclude` keeps vendored reference trees, spec dumps and scripts out of the published tarball.

## MSRV — derive it, don't guess it

The MSRV must be the highest version the code actually needs, including the constructs a linter rewrote you
into:

- `u32::is_multiple_of(n)` stabilized in **1.87** — clippy's `manual_is_multiple_of` lint rewrites
  `x % n != 0` into it, so accepting that suggestion silently raises the floor.
- Check with the compiler, not with memory: `cargo +<old-toolchain> check` against the candidate version.

## Verification sequence (run before every publish and in CI)

```bash
# 1. metadata sanity + what the tarball will contain
cargo package --allow-dirty --no-verify --list > package-list.txt
! grep -q '^simplexmq/' package-list.txt      # assert each excluded tree is gone
! grep -q '^spec/'       package-list.txt

# 2. the real gate: compiles the PACKAGED crate (with the excludes applied)
cargo package --allow-dirty
```

`cargo package` runs a verification build of the packaged crate — that is what catches a source file that only
existed because of an untracked local path. `--no-verify` skips it and is only useful for the `--list` step.

## CI matrix for a published crate

```yaml
jobs:
  test:          # matrix: default | <feature> | <other-feature>
  no-default-features:   # cargo check --no-default-features  (mobile / NDK path)
  strict:        # the strict-transport suite under its env gate
  audit:         # rustsec/audit-check@v2 — blocking
  fuzz:          # the in-repo mutation harness (no nightly needed)
  package:       # cargo package --allow-dirty --no-verify --list + content assertions
```

Rules the matrix must satisfy:

- **Lint every feature config, not just the default build.** A `[[bin]]` with `required-features` is *skipped*
  in the default build, so its warnings only appear under its own feature — a default-only clippy run looks
  green while the probe bins are full of warnings.
- **Fuzz job:** if `cargo-fuzz` / `libfuzzer-sys` is not available in the environment, run the in-repo
  deterministic seeded mutation harness instead (it needs no nightly) and record coverage-guided fuzzing as
  still-open rather than implying it is covered.
- **Audit job must be blocking** (`rustsec/audit-check` with the repo token), not a scheduled advisory check.
- **Package job must assert the excludes**, so a future `include`/`exclude` edit cannot silently ship the
  vendored reference tree.

## Live publish execution (the upload path)

`cargo package` proves the crate builds; only the upload proves it is on the registry.

```bash
# 1. dry run first — it needs NO token and exercises packaging + metadata
cargo publish --dry-run

# 2. commit the tree: cargo refuses a dirty one
git add -A && git commit -m "chore: prepare publish"

# 3. the real upload — token in the env for THIS command only
CARGO_REGISTRY_TOKEN='<token>' cargo publish
```

Token handling:
- The token comes from crates.io → Account Settings → API Tokens → new token with the `publish` scope.
  It is shown **once**; copy it at creation time.
- Pass it as an env var for the single command. Never write it into `Cargo.toml`, a repo config, a shell
  profile, or a task file.
- CI takes the same variable name as a repository secret:
  `gh secret set CARGO_REGISTRY_TOKEN --repo <owner>/<repo> --body '<token>'`.
- A token that has passed through a chat transcript is already exposed: use it once, then tell the owner to
  rotate it and update the CI secret afterwards.

Server-side gates (read the error verbatim — the crate cannot fix them):
- `A verified email address is required to publish crates.io` → the crates.io **account** must confirm its
  email address. No manifest change satisfies this; the publish is retried after the owner verifies.
- `The following category slugs are not currently supported on crates.io: <slug>` → the slug is absent from
  crates.io's category list. Fetch the authoritative list
  `GET https://crates.io/api/v1/categories?per_page=100` (the default page returns only 10 entries) and pick
  from it. Limit: 5 categories, 5 keywords.
- `N files in the working directory contain changes that were not yet committed into git` → commit the tree
  (or pass `--allow-dirty` deliberately); this guard exists so the published tarball matches a commit.

Verify the release independently of cargo's output:
```bash
# a) read the crate back from the registry API
curl -s -H 'User-Agent: <project>' https://crates.io/api/v1/crates/<crate> \
  | python3 -c "import sys,json; c=json.load(sys.stdin)['crate']; print(c['max_version'], c['downloads'])"

# b) prove it is consumable: a scratch project resolving it FROM THE REGISTRY
#    (Cargo.lock must show source = "registry+https://github.com/rust-lang/crates.io-index")
```
- (b) is the real gate: a crate that cannot be resolved, compiled and called by an outside project is merely
  uploaded, not released.
- docs.rs builds asynchronously — a 404 right after publishing is normal; re-check later.
- Tag and release: `git tag -a v<version> -m "..."`, push the branch as `git push origin HEAD` (the local
  branch is often NOT named `main`), push the tag, then
  `gh release create v<version> --verify-tag --notes-file <notes.md>`.
