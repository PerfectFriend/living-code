# PXNode Keyboard / ParanoidAndroid Store Audit — 2026-08-24 session notes

## Session outcome
Hybrid IME built: Nemotron's IME shell (manifest BIND_INPUT_METHOD + method.xml RU/EN)
+ own reducer logic. 22/22 JVM tests green. Commit 930210c in /home/thomas/XAudit/PXNode.

## New pitfalls found this session (beyond ime-service-hardening.md)

1. **detectTapGestures duplicate fire** — `onPress` + `onTap` both set = key fires twice.
   Use only onPress (`pressed=true; tryAwaitRelease(); pressed=false; action()`).
   Also `detectTapGestures` has no `onLongPressEnd` parameter.

2. **Kotlin redeclaration** — `object PxInputLogic` and new `data class PxInputLogic`
   in one file = compile error. Rename legacy object (PxInputLogic→PxBufferLogic),
   update test call sites with sed.

3. **Gradle/AGP on system Gradle 9.1** — library-module plugins block needs explicit
   versions (`com.android.library" version "8.5.0"`), else "plugin not found".
   local.properties: `sdk.dir=/home/thomas/Android/Sdk`. Long builds → background=true.

4. **Store catalog location rule** — ParanoidAndroid store apps live ONLY in the
   ParanoidStack monorepo (/home/thomas/XAudit/ParanoidStack): android/N2|N3|Nexus,
   store/, keyboard-ime/. User corrected an agent that scanned unrelated disk
   projects (SuperGuard/Royal-Isle) instead.

## Catalog status table

| App | applicationId | Keyboard |
|---|---|---|
| N2 backgammon+chat | com.notgammon.app(.secure) | own MatrixKeyboard; 2 OutlinedTextField IME leaks (SimpleXChatScreen.kt ~1299, ~1573) |
| Nexus messenger | com.nexuschat.app | NO UI layer; MainActivity = WebView stub |
| N3 | com.n3.app | NO UI layer; WebView MainActivity |
| ParanoidStore module | lib | doc claims MatrixKeyboard integration, none in code |
| BackgammonDemo | demo | OutlinedTextField leak in P2PMatchmakingScreen.kt |

## Onion key policy (HARD RULE, owner decision)

Hidden-service keys IMMUTABLE without explicit owner command. Rotation paused until
guaranteed client-side config delivery exists (offline clients make address push
impossible — candidate scheme generate-new-but-serve-old was rejected for this reason).
Live keys ~/.local/share/ParanoidX/tor/hidden_services/, backup tor-keys-backup
verified byte-equal (hostname + secret_key diff clean). ADD_ONION reuse saved
private_key, never NEW:BEST for existing services. Policy doc:
PXNode docs/ONION-KEYS-POLICY.md. /home/thomas/ParanoidX is a LIVE production node —
never archive/modify it.

## Planned phases (owner-approved)

1. SDK finalization (AAR) 2. Store-app audit vs PA protocol (this catalog!) 
3. Per-app APK builds 4. Real-device adb testing 5. N2 as backgammon w/ hidden
messenger (SimpleX chat over node SMP onion), then Nexus/N3 UI layers later.
