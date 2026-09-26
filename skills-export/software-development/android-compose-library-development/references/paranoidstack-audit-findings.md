# ParanoidStack UI/Functional Audit Findings (2026-08-22)

## Overview
Full audit of ParanoidStack (Nexus, N3, N2, keyboard-ime, store, guard, sdk) revealed critical hardcoded transport configs, real STUBs in logic, and missing configuration files.

---

## Critical Hardcoded Values Across Modules

| Module | File | Hardcoded |
|--------|------|-----------|
| Nexus | `MainActivity.kt` | obfs4 IP `85.31.186.98`, meek `meek.azureedge.net`, front `www.google.com` |
| Nexus | `TorBridgeConfig.kt` | 4 obfs4 bridges + 1 meek with fingerprints/certs |
| Nexus | `DomainFronting.kt` | `www.google.com` (2 locations) |
| Nexus | `TransportManager.kt` | `check.torproject.org/api/ip`, `snowflake-broker.torproject.net` |
| Nexus | `SnowflakeTransport.kt` | broker URL, STUN servers |
| Nexus | `WebRtcBridge.kt` | 3 STUN servers (`stun.l.google.com:19302`, `stun1.l.google.com:19302`, `stun.cloudflare.com:3478`) |
| N3 | `BridgeOrchestrator.kt` | `www.google.com/generate_204` |
| N3 | `MainActivity.kt` | `smp.simplex.chat:5223` |
| N3 | `Bridges.kt` | `check.torproject.org` |
| N2 | `TorEmbeddedController.kt` | 3 static BridgeConfig lines |
| N2 | `ProtocolViewModel.kt` / `GameViewModel.kt` / `ProtocolRegistry.kt` | `stun.l.google.com:19302` (duplicated 3x) |
| SDK | `TransportObfuscator.kt` / `TransportSelector.kt` | `www.google.com`, `www.cloudflare.com` TLS SNI |
| Transport | `docker/v2ray/config.json` | Real IPs, passwords, UUID, Reality keys |

---

## Real STUBs (Not UI Placeholders)

1. **`WebRtcBridge.kt:204-206`** — `setSpeakerphone(enabled)` logs only, no `AudioManager.setSpeakerphoneOn()`
2. **`TrafficPadding.kt`** — Class exists with methods but **not integrated** in `TransportManager` (dead code)
3. **`GameEngine.kt:158`** — `return true // any dice...` placeholder in demo

---

## Missing Config Files (Must Create in `assets/`)

- `bridges.json` — obfs4, meek, snowflake, webtunnel pools with fingerprints/certs
- `stun-turn.json` — STUN + TURN with credentials
- `front-domains.json` — Domain fronting hosts with weights
- `health-checks.json` — Configurable endpoints with timeouts
- `snowflake.json` — Broker URL + STUN list

---

## Fix Pattern

```kotlin
// Loader pattern for all transport modules
object TransportConfig {
    private val bridges = loadJson<BridgesConfig>("bridges.json") 
        ?: BuiltinBridges.default()
    private val stunTurn = loadJson<StunTurnConfig>("stun-turn.json")
        ?: BuiltinStunTurn.default()
    // ...
}
```

---

## Verification

After config refactor: build all modules (`./gradlew assembleDebug`), verify no hardcoded IPs/fingerprints remain via:

```bash
grep -r "85.31.186.98\|D2B4E4F9\|stun.l.google.com" --include="*.kt" src/main/
```