# PXStoreExchange — межагентный конвейер доставки APK (v1.1, 2026-08-25)

Owner-approved protocol for multiple LLM "forge" sessions building guest apps
for Paranoid Android Store. Full spec: /home/thomas/XAudit/PXStoreExchange/PROTOCOL.md

## Roles
- ПРОРОК (owner): assigns TASK.md, resolves disputes
- КУЗНИЦА: agent session (a model) builds guest APK per task; signs work with its model name
- ТЕТИРОВЩИК: ALWAYS a different model than the author, round-robin A→B→C→A
- ПРИЁМЩИК (Пикси Нода): contract check + cleanliness + production

## Directory layout
PXStoreExchange/{tasks/<app-id>/TASK.md, submissions/<app-id>/<model>-vN.{apk,meta.json,notes.md},
reviews/<app-id>/<tester>-on-<author>-vN.md, verdicts/...json, rc/<app-id>/<model>-RC1/, LEDGER.md}
LEDGER.md is append-only; forging/deleting entries = REJECT both parties.

## Guest contract (mandatory)
```kotlin
object GuestEntrypoint {
    @JvmStatic fun createGuestView(ctx: Context): View
    @JvmStatic fun onGuestResume()/onGuestPause()/onGuestDestroy()
}
```
meta.json must carry app_id, version, author_model, built_from, apk_sha256,
permissions_needed (must be empty — guests are zero-permission).

## Hard rules (any ❌ = automatic REWORK)
- ZERO system IME: all text input via PxSecureTextField/PxImeKeyboard
- Zero permissions requested by guests (host provides network/VPN/notifications)
- Zero telemetry/analytics
- UI from code/Compose; no reliance on own Activity themes/resources
- State only in ContainerManager.guestFilesDir(ctx, appId)

## RC stage (v1.1)
Forge copies whole project to rc/<app-id>/<model>-RC1/, strips debug logs/
dead commented code/stubs (keep license headers + non-obvious logic comments),
builds APK FROM THAT FOLDER, writes LEDGER marker «RC ГОТОВО» — without it the
receiver does not open the APK. Receiver spot-greps `Log.d|println|TODO|FIXME|debugger`.

## Production pipeline (receiver, after ACCEPT)
cleanliness check → install into store container → copy to /home/thomas/ApkExport/<AppName>.apk
(owner installs via Telegram!) → catalog.json entry → feedback file
rc/<app-id>/NEXT-VERSION.md with [P1] review bugs / [P2] real-use issues /
[P3] ideas → forge builds RC2. Status markers in LEDGER:
RC ГОТОВО / REVIEW / ACCEPT→PROD / REWORK:<list> / FEEDBACK SENT.

## Anti-collusion (owner runs 3 models deliberately)
Reviewer never reads the other forge's TASK; reports signed by model name;
suspiciously identical defects across forges = collusion signal for owner;
receiver may request sources (built_from) to diff against APK.

## v1.2 proposals (pending owner approval)
forge reputation counter in LEDGER; competition for catalog slots;
MUST/NICE feature freeze in TASK.md; accept.sh automated receiver script.
