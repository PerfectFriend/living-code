# Auditing a keyboard library for input interception

Run BEFORE integrating any keyboard / IME-adjacent code. The threat model: the library (or the system IME it replaces) can read everything the user types. A keyboard that phones home is a keylogger.

## Checklist — all must pass

1. **Source scan.** Grep the lib's `src/` for anything that can move key text out or record it:
   ```bash
   grep -rn -i "http\|okhttp\|socket\|websocket\|\.send\|Log\.\|println\|SharedPreferences\|room\|sqlite\|ContentResolver\|AccessibilityService\|InputMethodService\|ClipboardManager\|READ_" <lib>/src/
   ```
   Any hit on a key-event path = refuse integration. (`OnCommitContentListener`/paste handling is fine — it only receives URIs the user explicitly pastes.)
2. **Manifest must be empty** of permissions, services, receivers, providers — only `<manifest xmlns:android="..." />` (namespace belongs in gradle, not the manifest, on AGP 8).
3. **API shape:** a single `onKey: (Key) -> Unit` callback; the lib stores no key text and no history. Key events must never leave the host process except through that callback.
4. **IME services are keyloggers by design** — `InputMethodService` can read ALL app input. Only accept one if that is explicitly the goal; otherwise use an in-app Compose keyboard, which never sees other apps' input.

## Verifying the built APK actually contains the vendored keyboard (not a stub)

Dex are split — scan every classesN.dex:
```bash
for i in $(seq 1 20); do d="classes$([ $i -eq 1 ] && echo '' || echo $i).dex"; unzip -p app.apk "$d" 2>/dev/null | strings | grep -q "com/example/keyboard" && echo "FOUND in $d"; done
```

## Verifying the built APK declares NO IME/Accessibility service

After replacing all text fields, the merged manifest must contain no input-method or accessibility service — otherwise Android can still route input through one:
```bash
AAPT=$(ls ~/build/android-sdk/build-tools/*/aapt2 | tail -1)
$AAPT dump xmltree --file AndroidManifest.xml app/build/outputs/apk/debug/app-debug.apk | grep -iE "BIND_INPUT_METHOD|ACCESSIBILITY_SERVICE|BIND_ACCESSIBILITY"
# must print NOTHING
```
List all declared services and eyeball them (`E: service` entries): VPN/push/camera/mlkit/room/datatransport are fine; anything input-related is not. Combine with a source-level check that no system text field remains: `grep -rnE "OutlinedTextField\(|BasicTextField\(|[^a-zA-Z]TextField\(" app/src/main --include="*.kt"` (exclude the SecureTextField wrapper itself).
