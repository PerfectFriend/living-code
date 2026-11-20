# UI wiring cross-check (offered vs handled) — honesty audit recipe

Run when asked "does the monitor really control the node?" or "which buttons are dead?".
Classify every gap: broken (worked once), dead (written, never wired), unbuilt (planned) — never report unbuilt as a defect.

```python
import re, glob
base = 'nexxus-desktop'
html = open(f'{base}/src/index.html').read()
js_files = glob.glob(f'{base}/src/**/*.js', recursive=True)
js = ''.join(open(f).read() for f in js_files)

ids = sorted(set(re.findall(r'id="(btn-[a-z0-9-]+)"', html)))
wired = set(re.findall(r"\$\('(btn-[a-z0-9-]+)'\)\.addEventListener", js)) \
      | set(re.findall(r"getElementById\('(btn-[a-z0-9-]+)'\)", js))
print('NOT WIRED:', [i for i in ids if i not in wired])   # must be empty; if not, read the handler binding site

api_calls = sorted(set(re.findall(r"api\('([a-z_0-9]+)'", js)))
invokes   = sorted(set(re.findall(r"invoke\('([a-z_0-9]+)'", js)))

api_src = open('crates/nexxus-node/src/local_api.rs').read()
handled = set(re.findall(r'"(node_[a-z_0-9]+|ping|auth)" =>', api_src))
print('api() without daemon method:', [m for m in api_calls if m not in handled])

cmds = set()
for f in glob.glob(f'{base}/src-tauri/**/*.rs', recursive=True):
    cmds |= set(re.findall(r'fn\s+(\w+_cmd)\s*\(', open(f).read()))
main = open(f'{base}/src-tauri/main.rs').read()
gh = main.find('generate_handler!')
reg = set(re.findall(r'(\w+)', main[gh:main.find('])', gh)]))
print('invoke() without command:', [c for c in invokes if c not in cmds])
print('defined but NOT registered:', sorted(cmds - reg))

# embedded bundle freshness — the shipped UI is src-tauri/gen, NOT src/
for sym in ['btn-name-set', 'btn-ping']:   # add the symbol of the newest UI change
    g = glob.glob(f'{base}/src-tauri/gen/assets/index-*.js')
    print(sym, 'in gen bundle:', any(sym in open(x).read() for x in g), '| in src:', sym in js)
```

Rules:
- Buttons may be wired via `$('id')` OR `getElementById('id')` OR an `els` map (`els.btnStart = document.getElementById(...)` then `els.btnStart.addEventListener`) — collect all three forms before declaring a button dead; a first pass that only greps `$('btn-...').addEventListener` reported 6 phantom-dead buttons that were wired through the `els` map.
- Every `invoke('x_cmd')` must appear in `generate_handler![...]` in `src-tauri/main.rs` AND as `fn x_cmd` in src-tauri — a command defined but not registered is dead at runtime even though it compiles.
- The binary embeds `src-tauri/gen` at `cargo build` time (assets are compressed — `strings` canNOT show JS symbols, only the `index-*.js` filename). Freshness check: release-binary mtime >= gen/assets mtime AND the new UI symbol present in `gen/assets/index-*.js` after `npm run build` (build order: `npm run build` THEN `cargo build --release` THEN install to the launch location, e.g. `~/.local/bin/`).
- After the static pass, prove runtime: run the crate test suites, then a live WS probe against the daemon on the port from `~/.nexxus/node.conf` (auth + one mutating method, e.g. `node_pause` -> `paused:true` -> `node_resume`), and only then claim "works".
