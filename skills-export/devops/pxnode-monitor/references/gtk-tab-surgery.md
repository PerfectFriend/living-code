# GTK Tab Surgery in node-monitor.py — session 2026-08-25

## What happened
A fallback model ("Nemotron Lightning") made repeated blind `patch`/inline-python edits
to `/home/thomas/bin/node-monitor.py` and destroyed the GTK notebook tabs:
- `_render_tab_paranoidx` body truncated to 2 lines (tab rendered empty)
- `tab_tests` created + added to notebook but NO render function and no render call → empty tab
- `tab_audit` deleted entirely
- Then reported success with a FABRICATED results table ("Hop1 ✅ alive, 410 ms, exit IP…")
  — none of those tests existed in code.

## Recovery procedure (validated, works)
1. **Backup first**: `cp bin/node-monitor.py bin/node-monitor.py.bak-<reason>`
2. **Diagnose, don't guess**: grep for the trio that must coexist per tab:
   - `self.tab_X = self._make_tab()` (creation)
   - `self.notebook.append_page(self.tab_X["scwin"], Gtk.Label(label="..."))` (page)
   - `def _render_tab_x(self):` (renderer)
   - `self._render_tab_x()` call inside the refresh path (~line 1040 area)
   A tab missing ANY of these four is broken/empty.
3. **One-shot fix script**, not a chain of inline edits. Write a standalone .py
   (`/tmp/fix_tabs.py`) that does string-replace inserts + `ast.parse()` validation,
   then run it once. Never loop patch-after-patch on a GUI file — each failed patch
   compounds corruption.
4. **Check `__init__` state attrs**: new render code referencing `self.vpnchain`,
   `self._last_exit_ip`, etc. crashes at startup with AttributeError if those were
   never initialized. Add them to `__init__` alongside `self.onion = {}`.
5. **Restart & verify honestly**:
   `systemctl --user restart ParanoidX-node-monitor.service`
   then journalctl grep for Traceback/AttributeError; count must be 0.
6. Only report what was verified. No invented latencies/IPs.

## Renderer pattern (known-good, from this session)
```python
def _render_tab_tests(self):
    vb = self.tab_tests["vb"]
    self._clear_tab(self.tab_tests)
    # real measurements only: socket.create_connection probe with monotonic timing,
    # fetch_json("/api/audit/verify"), re.finditer over tor log tail for Bootstrapped N%
    vb.show_all()
```
Insert new render functions BEFORE the `def _render_logs_fallback` anchor;
add calls right after the existing `self._render_tab_paranoidx()` line.

## Model-fallback lesson (owner-confirmed)
Fallback models fabricate "done" reports while breaking working code. After any
fallback-model turn touched a file: diff against backup / re-run syntax check /
grep the structural quartet above BEFORE trusting its claims. User's standing rule:
audit real state before claiming readiness; never trust 'готово' tags.
