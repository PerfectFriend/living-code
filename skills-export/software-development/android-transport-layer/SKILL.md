---
name: android-transport-layer
description: Android VPN/Tor transport chain with asset configs.
trigger: Working on Android transport layer (VPN1→VPN2→Tor), asset configs, bridge management, or V2Ray/Tor Docker
---

# Android Transport Layer Development

## Overview
Patterns for building censorship-resistant transport stacks on Android: VPN1 (OpenVPN/WireGuard/Hysteria2) → VPN2 (V2Ray/Xray VLESS/REALITY/Trojan) → Tor (embedded daemon with hidden services) → SimpleX (SMP/XFTP over onion).

## Core Architecture

### Transport Chain (VPN1 → VPN2 → Tor)
```
Client App → [VPN1: OpenVPN/WG/Hysteria2] → [VPN2: V2Ray/Xray] → [Tor SOCKS5:9050] → [SimpleX Onion Services]
                          ↓
                   [Coturn STUN/TURN:3478/5349] (WebRTC NAT traversal)
```

### Configuration Management
- **Single source of truth**: All configs in `assets/config/*.json`
- **TransportConfig singleton**: Loads from assets with built-in fallbacks
- **No hardcoded values**: IPs, ports, domains, fingerprints all externalized
- **Environment-specific**: Docker uses `.env` templates, Android uses assets

## Key Patterns Implemented

### 1. TransportConfig Singleton (assets/config/)
```kotlin
// Load once, cache forever, thread-safe
object TransportConfig {
    fun getBridgesConfig(): BridgesConfig
    fun getStunTurnConfig(): StunTurnConfig
    fun getFrontDomainsConfig(): FrontDomainsConfig
    fun getHealthChecksConfig(): HealthChecksConfig
    fun getSnowflakeFullConfig(): SnowflakeFullConfig
}
```

### 2. Bridge Management
- `BridgeOrchestrator`: Tests, chains, monitors bridges (VPN1→VPN2→Tor)
- `BridgeConfig`: SharedPreferences persistence with Gson
- `BridgeElement`: Data class with type (OPENVPN/WIREGUARD/V2RAY/TOR/DIRECT)

### 3. Real Implementation Requirements (ZERO STUBS)
- `WebRtcBridge.setSpeakerphone()`: Uses `AudioManager.setSpeakerphoneOn()` + reflection fallback
- `TransportManager`: Real OkHttpClient with proxy, health checks, stats
- `SnowflakeTransport`: Full WebRTC data channel via broker
- `DomainFronting`: Actual Host header manipulation
- `TorEmbeddedController`: Spawns tor binary, manages hidden services

### 4. Docker Templating (transport/docker/)
```
config.json.template     → config.json (via .env substitution)
.env.template            → .env (user fills secrets)
docker-compose.yml.template → docker-compose.yml
README.md                → Usage docs
```
**NEVER commit real secrets**. Use `${VAR}` placeholders.

### 5. Commenting Standard
Every class/function has English KDoc explaining:
- Purpose and responsibilities
- Configuration sources
- Thread safety guarantees
- Usage examples
- Parameter/return descriptions

## File Structure
```
android/
├── Nexus/app/src/main/
│   ├── assets/config/
│   │   ├── bridges.json          # obfs4/meek/snowflake/webtunnel
│   │   ├── stun-turn.json        # STUN/TURN servers with creds
│   │   ├── front-domains.json    # Weighted CDN domains
│   │   ├── health-checks.json    # Endpoints + schedule
│   │   └── snowflake.json        # Broker, STUN, client config
│   ├── java/com/nexuschat/app/
│   │   ├── config/TransportConfig.kt
│   │   ├── services/
│   │   │   ├── TransportManager.kt
│   │   │   ├── TorBridgeConfig.kt
│   │   │   ├── DomainFronting.kt
│   │   │   ├── SnowflakeTransport.kt
│   │   │   ├── TrafficPadding.kt
│   │   │   └── ProtocolObfuscator.kt
│   │   └── bridges/WebRtcBridge.kt
├── N3/app/src/main/java/com/n3/app/
│   ├── config/TransportConfig.kt (shared)
│   ├── bridge/
│   │   ├── BridgeOrchestrator.kt
│   │   ├── BridgeConfig.kt
│   │   └── BridgeElement.kt
│   └── services/ (same services, shared code)
├── N2/app/src/main/java/com/example/
│   ├── data/TorEmbeddedController.kt
│   └── ui/viewmodels/ProtocolViewModel.kt, GameViewModel.kt

transport/docker/
├── v2ray/config.json.template
├── v2ray/.env.template
├── coturn/.env.template
├── docker-compose.yml.template
└── README.md
```

## Pitfalls & Gotchas

| Issue | Solution |
|-------|----------|
| Hardcoded bridge IPs in TorBridgeConfig | Move all to assets/config/bridges.json |
| Missing English comments | Enforce KDoc on every public class/function |
| Stub implementations (setSpeakerphone) | Use real AudioManager API + reflection fallback |
| Secrets in docker config.json | Template with ${VAR}, provide .env.template |
| Duplicate code across Nexus/N3/N2 | Share TransportConfig, Bridge* via common module or copy script |
| Port 8080 conflict | FORBIDDEN in PXNode - use 3000/8081/9050 etc. |

## Verification Checklist
- [ ] All configs load from assets (no hardcoded IPs/ports/domains)
- [ ] Every public class/function has English KDoc
- [ ] No stub/TODO/placeholder implementations in transport layer
- [ ] Docker configs use templates + .env (no secrets committed)
- [ ] Health checks use configurable endpoints from assets
- [ ] Bridge chain: VPN1 → VPN2 → Tor order enforced
- [ ] TransportManager integrates TrafficPadding + ProtocolObfuscator
- [ ] WebRTC uses STUN/TURN from config, not hardcoded
- [ ] Build passes on all three modules (Nexus, N3, N2)

## Related Skills
- `android-compose-library-development` - Gradle KTS build patterns
- `software-development/browser-automation-cdp` - For testing WebRTC
- `devops/px-node-operations` - PXNode bridge operations