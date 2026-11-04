# Tauri 2.x Config Gotchas

## Field Renames from Tauri 1.x → 2.x
| Tauri 1.x | Tauri 2.x | Notes |
|-----------|-----------|-------|
| `distDir` | `frontendDist` | Built frontend output directory |
| `devPath` | `devUrl` | Dev server URL |
| `externalBinary` | `externalBin` | External binary path |
| `icon` (string) | `icon` (array) | Icon paths as array |
| `systemTray` | inside `tauri` object | Moved structure |
| `security.csp` | inside `tauri.security` | Nested under security |

## Required Fields
- `frontendDist` — MUST point to built output, not source
- `devUrl` — for `tauri dev` mode
- `build.distDir` — Rust side build output
- `windows[].url` — optional, defaults to app URL

## Common Mistakes
- Pointing `frontendDist` at `src/` instead of `gen/` or `dist/` → WebView shows blank or 404
- Missing `type="module"` on script tag → ESM imports fail
- No `window.show()` in setup → Window created but hidden
