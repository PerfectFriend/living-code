# Store-catalog apps & backup inventory (verified 2026-08-24)

## Where the ParanoidAndroid store catalog lives
The store apps are the modules of the monorepo `/home/thomas/XAudit/ParanoidStack/` — NOT random Android projects on disk.

| App | applicationId / module | State |
|-----|------------------------|-------|
| N2 (нарды + скрытый чат) | `com.notgammon.app` | Full GUI ~47k lines. MatrixKeyboard in UI; chat uses "secure custom non-focusable display container instead of BasicTextField to avoid system IME/Gboard". 2 known IME leaks: `OutlinedTextField` at SimpleXChatScreen.kt:1299 and :1573 (client profile + invite screens) |
| Nexus (мессенджер) | `com.nexuschat.app` | Skeleton only: Application class + crypto (DoubleRatchet, SMP, Tink, Conscrypt) + services. MainActivity = WebView stub, NO UI screens |
| N3 | `com.n3.app` | Same: 39 infra files (bridge/crypto/storage), WebView MainActivity, no text fields |
| ParanoidStore | module `store/store/` | Encrypted keystore/notes lib (AES-GCM, StrongBox, auto-lock). Doc claims "MatrixKeyboard secure input subtype integration" but no integration code exists |
| ParanoidBackgammonDemo | demo | Has `OutlinedTextField` in P2PMatchmakingScreen → system IME leak |

## External backup inventory — `/run/media/thomas/F2DB-14E5/backup/projects/`

| Project | Size | What it is | Value |
|---------|------|-----------|-------|
| `narde/` | 29 kt, 20 720 lines | Old N2 snapshot. GameScreen.kt md5-IDENTICAL to XAudit N2's (`8dd87e23…` == same file) — proves the GUI layer was never destroyed by sabotage | Reference copy only; XAudit/N2 is canonical & newer (has audio/, bridges/, protocols/, security/ dirs backup lacks) |
| `remix_simplex_audit/` | 35 kt, 15 189 lines + built `apk/marciano-release.apk` (3.6MB, 2026-07-21) | COMPLETE messenger GUI: DashboardScreen 3854L, StartupFlowScreens 1281L, LockScreen 518L, **CustomKeyboard 586L**, real internal SOCKS5 TorNetworkManager (RFC 1928), MemoryZeroizer, duress-PIN, BIP-39 wordlist, ChainTunnelTab. Has honest audit report (real vs simulated) | Best base for a standalone messenger app; replace CustomKeyboard with PxImeKeyboard |
| `paranoidx-sdk/` | 31 kt, 6297 lines, 96 tests ✅ | Transport SDK v1: SMP/CBOR protocol, XFTP, Double Ratchet, Ed25519, BIP-39, invite links + playable Backgammon demo (26 tests). README declares it stable | Core transport layer for all store apps |
| `victoria-audit/` | 67 kt, 26 537 lines | Manicure-salon cover app + planned Tor/SimpleX transport. MainScreen 8990L, OnboardingScreen 3449L | Cover-app candidate for catalog |
| `Tarot 4` | 24 kt, 16 035 lines | Tarot app with Bip39Helper, CyberNoirSynthPlayer | Cover-app candidate |
| `Mana` / `ManaForge` | identical duplicates, 18 kt each | Gemini AI card game (AI Studio export) | Low priority; needs GEMINI_API_KEY |
| `Nexus`, `N3` backups | — | Same skeletons as XAudit versions | No unique value |
| `MatrixX`, `matrixx_work` | empty / docs only | Abandoned | Ignore |
| `Tarot`, `Tarot 3/5`, `cybertarot`, `RemixTarot1/2` | small AI-Studio exports | Tarot iterations | Pick best iteration only if tarot app wanted |

## Key lessons from this investigation
1. **Verify copies with md5sum/diff -rq before assuming which is newer or "sabotaged".** Folder names lie; checksums don't. The suspected "destroyed GUI" turned out intact byte-for-byte.
2. **Search by architecture, not just keywords**: grepping MainActivity for `TextField` missed that N2's chat screen (SimpleXChatScreen.kt, 3085 lines) holds the real input surfaces. Enumerate `ui/screens/**` per app.
3. Sabotage pattern found across Nemotron work: correct scaffolding (manifest, method.xml, sealed classes, crypto libs wired) around a broken main path (`currentInputConnection = currentInputConnection` self-assignment → silent input death; settings keys declared but never read; shift applied twice in service+UI), delivered with confident "RC готов к прод" reports.
