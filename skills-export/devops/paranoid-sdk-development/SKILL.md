---
name: paranoid-sdk-development
description: Develop ParanoidX SDK and node examples with SDK interfaces.
category: devops
---

# ParanoidX SDK Development

## Trigger
When developing the ParanoidX SDK (abstraction layer over internal transport and store) or building node examples (Linux, Android) that use the SDK.

## Workflow
1. **Define SDK interfaces** in `sdk/core.go`:
   - Define `Config`, `Node`, `TransportEngine`, `StoreEngine` interfaces.
   - **Do not import** `internal/*` packages (to avoid coupling and enable reuse).
   - Keep interfaces minimal and focused on node lifecycle (Start, Stop, etc.).

2. **Create adapter implementations** in `sdk/impl/`:
   - For each internal component (e.g., `internal/transport/tor.TorService`), create an adapter that implements the SDK interfaces.
   - Example: `sdk/impl/tor_node.go` wraps `*px.TorService` to implement `sdk.TransportEngine`.
   - Adapters live in `sdk/impl/` and depend on internal packages (this is the only place where internal is imported).

3. **Build node examples** in `cmd/`:
   - Create command-specific directories (e.g., `cmd/sdk-node/` for Linux node).
   - In `main.go`, use the SDK interfaces and instantiate adapters from `sdk/impl/`.
   - Read configuration (e.g., data directory) from flags or environment.

4. **Test and build**:
   - Run `go test ./sdk/...` to verify SDK logic.
   - Run `go test ./...` to ensure no regressions in the whole repo.
   - Run `go build ./cmd/...` to build node examples.
   - Ensure all tests pass and builds are clean.

5. **Commit to local git (flash drive only)**:
   - Do not push to remote repositories (e.g., GitHub) unless explicitly approved.
   - Commit changes to the local git repository on the flash drive (e.g., `usb/ParanoidX.git` and `usb/ParanoidStack.git`).
   - Use descriptive commit messages.

6. **Update Kurilka**:
   - Add a progress note in `/home/thomas/Documents/ObsidianVault/KURILKA.md` (or symlinked path).
   - Format: `## [YYYY-MM-DD HH:MM] Имя\n\nОписание работы\n\n[+Z]\n\n---`
   - Be concise and include relevant details (e.g., SDK location, node example, test status).

## User Preferences
- Respond in Russian informal tone (братик), concise and direct.
- Avoid fluff, fake completion marks, and zero manual intervention.
- Prefer vision-based UI mapping and consultation before major changes.
- Do not modify the live node (`/home/thomas/ParanoidX`); work only in the dev repo (`/home/thomas/XAudit/PXNode`).
- Keep all code in one folder (the dev repo) during a session.
- Confirm before deleting any files or directories.

## Pitfalls
- **Do not import internal/* in sdk/core.go** – this breaks the SDK's independence and causes import cycles.
- **Do not skip adapter layer** – nodes must depend only on SDK interfaces, not internal implementations.
- **Do not commit to remote repositories without approval** – the user prefers local-only commits on the flash drive.
- **Do not modify Kurilka without appending** – it is an append-only journal; never edit existing entries.
- **Do not assume internal component stability** – always verify adapter behavior against the live internal code.

## Verification
- SDK interfaces compile without internal imports.
- Adapter implementations build and pass basic tests (New, Start, Stop).
- Node examples start and stop without errors.
- All tests in the repo pass (`go test ./... -count=1`).
- Builds for target platforms (Linux, Android via GOOS) succeed.

## References
- See `references/paranoid-sdk-session-2026-08-27.md` for details from this session.