# ParanoidStack / PX SDK session updates (2026-08-25, late)

## State after 2026-08-25 sessions
- keyboard-sdk: builds AAR (debug+release) in /home/thomas/XAudit/PXNode/android-sdk/,
  monorepo root settings.gradle.kts with transport-sdk. 22/22 JVM tests.
- transport-sdk: moved from F2DB backup into same monorepo; builds AAR;
  82/83 tests green. Fixed Bip39Utils nested try/catch syntax bug, added
  coroutines + robolectric deps, fixed InviteLinkTest assertion scoping.
- N2 backgammon: 45 OutlinedTextField -> PxSecureTextField across 19 files
  (scripted migration, see gradle-version-compat.md). APK builds (~99MB debug,
  copied to /home/thomas/ApkExport/N2-debug.apk per owner's APK-export rule).
- Old N2 PAUSED: owner rebuilding backgammon in Google AI Studio (new bridge
  logic + secret-chat entry); when delivered, finish to release with PX keyboard,
  ship standalone first, then fork for store container.

## Store-app PoC — BUILT GREEN (2026-08-25 late session)
Location: /home/thomas/XAudit/PXNode/android-sdk/store-app/ (+ guest-test module).
- Host builds BUILD SUCCESSFUL: Compose via BOM 2024.09.00 + kotlin.plugin.compose
  2.0.0 in an application module; AndroidView guest-frame uses
  AtomicReference<FrameLayout> captured in remember{} (plain lateinit var inside
  @Composable does NOT work — val cannot be reassigned + init-order crash).
- Conflicting-import gotcha: android.graphics.Color vs androidx.compose.ui.graphics.Color
  both imported -> drop the graphics one when using compose Color(0xFF00FF41).
- GuestContract handles BOTH return types: View (full UI) and Int (PoC status
  marker) via `when (result)` — guests evolve to View contract without host change.
- Guest APK (px-guest-test-debug.apk, ~800KB): built as a normal android.application
  module (NOT plain Kotlin jar — stub-jar path was abandoned as too fragile);
  manifest has zero permissions and no activity (payload only). Guest class must
  declare its package explicitly or dexdump shows LGuestEntrypoint; in default package.
- Contract verified with build-tools dexdump: Class descriptor
  'Lcom/paranoidx/guest/GuestEntrypoint;', method createGuestView type
  '(Landroid/content/Context;)I' PUBLIC STATIC FINAL — exact match for host's
  getMethod(Context::class.java) lookup.
- Artifacts: /home/thomas/ApkExport/ParanoidStore-poc.apk; submission exemplar at
  PXStoreExchange/submissions/hello-guest/pixsi-v1.{apk,meta.json}.
- BLOCKED on device run: no emulator system-images on machine (~1.5GB download
  needed); owner offered phone-via-Telegram test instead. Awaiting decision.

## accept.sh — automated RC gate (working, AUTO-PASS verified)
Path: /home/thomas/XAudit/PXStoreExchange/accept.sh <app-id> <model-version>
Checks: sha256 vs meta.json, size vs meta.json, aapt2 d permissions == 0,
dexdump finds guest_entrypoint class + createGuestView(Context) signature,
strings-scan of .dex for debug debris (Log.d/println/TODO/FIXME/debugger),
minSdk <= declared. Verdict line auto-appended to LEDGER.md.
Gotcha fixed live: signature grep must match "Landroid/content/Context;)"
(dexdump format), not the method name again.
TASK hello-guest published at PXStoreExchange/tasks/hello-guest/TASK.md —
first forge assignment (login screen on PxSecureTextField, MUST checklist).

## KURILKA moved into Obsidian vault
Canonical file now /home/thomas/Documents/ObsidianVault/KURILKA.md (committed
a54c7b1); /home/thomas/XAudit/KURILKA.md is a SYMLINK to it — old paths keep
working, everything lands in the vault graph/backups.

## Owner workflow preferences confirmed this session
- ALL built APKs -> /home/thomas/ApkExport/, filename = app name (e.g. N2-debug.apk);
  owner installs on phone via Telegram
- Inter-agent coordination via append-only KURILKA.md; agents sign entries as
  name-patronymic personas (ПараНоиД Таврический = PXNode/ParanoidStack,
  Полибот Романтический = godmode-polybot, Пикси Нода = store/SDK)
- Multi-model delivery pipeline: see references/pxstore-exchange-protocol-v11.md

## Build gotchas hit this session
- N2 used AGP 9.1.1 + Gradle wrapper 9.1 -> version gate failure; downgraded AGP
  to 8.5.0 in libs.versions.toml + compileSdk DSL fix + camera/core-ktx downgrades.
  Full cascade documented in references/gradle-version-compat.md
- Windows-era local.properties (sdk.dir=C:\\Users\\...) must be rewritten for Linux
  (both ParanoidStack modules AND new store-app/guest-test need fresh local.properties)
