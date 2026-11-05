---
name: codebase-audit
description: Use when auditing a codebase and reporting findings.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [audit, codebase, tauri, desktop]
    related_skills: []
---

## When to Use

Use this skill when you need to audit a software project's codebase and produce a verified findings report covering structure, tech stack, build state, tests, security posture, and gaps. It applies to any project with source files, build scripts, and configuration — not just Tauri apps.

## Always-on rules

- Start from intent files: README.md, install scripts, THIRD_PARTY_NOTICES.md, and config/*.json before touching source. They tell you what the project claims to be.
- Check both app/src/ and app/dist/ for frontend assets. Tauri apps often build to dist/ and ship nothing under src/. Never conclude a file is missing until both locations are checked.
- Verify build state against install.log and the actual target directory, not against what scripts claim. Paths in launch scripts may diverge from CARGO_TARGET_DIR used during build.
- Check git status but handle a missing .git directory gracefully — it is not an error condition.
- Mark every finding as verified (from logs, test output, or running binaries) or claimed (from docs only). Do not present claimed behavior as verified.
- When the audited project is mid-development, classify every gap as **broken** (regression), **dead** (written but not wired in), or **unbuilt** (planned, not implemented) — never report an unbuilt item as a defect.
- Verify every fix twice before claiming it: an automated test that failed first and passes after (RED→GREEN), plus a live re-probe of the running artifact.
- Distinguish real features from simulations: look for [SIM]/[live] tags, placeholder stubs, and SIM-marked UI. Report them separately.
- Never include credentials, keys, or secrets in the report. Redact anything found with [REDACTED].

## Procedure

1. Read top-level project files: README.md, THIRD_PARTY_NOTICES.md, install.sh / install.ps1 / install.bat, launch.sh / launch.bat.
2. Read app configuration: package.json, Cargo.toml, tauri.conf.json, rust-toolchain.toml, w420.config.json.
3. Read backend source: all modules under src-tauri/src/ (lib.rs, main.rs, bridge.rs, tor.rs, sysops.rs, updates.rs, harden.rs, etc.).
4. Read frontend source: check app/src/ first, then app/dist/ for index.html and .js modules. Read scripts referenced from index.html.
5. Read tooling: tools/fetch-sidecars.mjs, tools/sidecars.lock.json, tools/grant-tun.sh, tools/tests/*
6. Check build artifacts: git status (if repo exists), src-tauri/target/ or CARGO_TARGET_DIR, install.log for build/test outcomes.
7. Verify claimed test results against install.log and any test fixtures under tests/fixtures/.
8. Live-smoke any restored or running service: start the binary on a COPY of its data directory with non-default ports (env-overridden listen/API addrs), probe its API end to end, then stop it by exact process name (`pgrep -x <binary>`; never `pkill -f` a pattern that can match your own shell).
9. Compile the audit report: project identity, tech stack, verified state, unverified claims, problems found, verdict.

## Pitfalls

- Tauri frontend may be in app/dist/ not app/src/ — check both before concluding files are missing. Assuming src is the source fails on built projects where dist/ is the shipped frontend.
- install.sh launch paths may reference app/src-tauri/target/release/ while the build used a different CARGO_TARGET_DIR — verify the target path matches what launch.sh/launch.bat actually exec, or the shipped shortcut will point at nothing.
- read_file truncates large files at ~120 lines; use offset and limit to page through the rest rather than assuming you saw the whole file.
- ls -la may exit non-zero on some paths; use targeted directory listings instead of broad recursive listings.
- A missing .git directory makes git commands fail — handle gracefully with 2>/dev/null and continue; do not treat absence of git as a project defect.
- A JSON-RPC-over-WebSocket API that closes the connection after one reply needs ONE CONNECTION PER CALL in probes — a shared connection times out after the first response because the server sends Close and breaks its loop.
- When patching files whose old_string comes from a compacted conversation, re-read the exact region first — text reconstructed from memory does not match; the matcher needs the real current bytes.
- Foreground terminal commands reject `&` backgrounding — start daemons with background=true and health-check them in a separate call.
- Install scripts may run full system updates (e.g. pacman -Syu on Arch) — note as an operational consideration, not a bug.

## references/

- references/tauri-app-structure.md — Tauri v2 project layout: what to check in each layer (Rust backend, frontend, configs, binaries, tests).