# Flutter PXNodeApp Development — ParanoidX Security Policy Enforcement

## Session Context (2025-08-20)
Created complete Flutter app structure for PXNodeApp with mandatory **VPN → Tor** network stack enforcement.

## Key Architecture: ParanoidXNetworkStack

### Singleton Enforcement in main.dart
```dart
// lib/main.dart — CRITICAL: Must initialize BEFORE runApp()
void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await _initializeParanoidXStack();  // VPN → Tor → Verify
  
  await windowManager.ensureInitialized();
  // ... window setup
  runApp(const ProviderScope(child: ParanoidXApp()));
}

Future<void> _initializeParanoidXStack() async {
  try {
    await ParanoidXNetworkStack.instance.initialize(
      attackMode: VPNAttackMode.stealth,  // VLESS+Reality default
    );
  } catch (e) {
    if (!const bool.fromEnvironment('PARANOIDX_DEV_MODE')) {
      exit(1);  // Hard fail in production
    }
  }
}
```

### ParanoidXNetworkStack Implementation
**File**: `lib/core/network/paranoidx_stack.dart`

**Responsibilities:**
1. Extract embedded binaries (`sing-box`, `tor`) from Flutter assets
2. Generate configs (sing-box JSON + torrc)
3. Sequential startup: **sing-box FIRST → Tor SECOND** (Tor only accessible via VPN)
4. Chain verification: `curl --socks5 127.0.0.1:9050 https://check.torproject.org`
5. Network policy enforcement (platform-specific: iptables/nftables/NetworkExtension/WFP/VpnService)
6. Health checks for monitoring

**Ports:**
- VPN local SOCKS5: 1080 (sing-box inbound for Tor)
- Tor SOCKS5: 9050 (only accessible via VPN)
- Tor Control: 9051
- DNS proxy: 5353

**VPN Attack Modes:**
- `stealth` — VLESS+Reality (default, most censorship-resistant)
- `performance` — WireGuard
- `censorship` — Hysteria2 + obfs
- `maximum` — All protocols simultaneously

### Security Policy (HARDCODED - NO EXCEPTIONS)
```
App → VPN (sing-box) → Tor → Destination
         ↑ MANDATORY      ↑ MANDATORY
```

**Forbidden Patterns:**
- ❌ Direct Tor connections
- ❌ Direct clearnet connections
- ❌ Google Play / App Store / Microsoft Store
- ❌ System VPN/Tor — ONLY embedded binaries
- ❌ Firebase / Analytics / Crashlytics / Play Integrity

## Flutter App Structure

### Dependencies Added
```yaml
# pubspec.yaml additions
go_router: ^14.2.0  # Navigation
```

### Core Providers (Riverpod)
- `themeProvider` — Dark/light mode + accent color
- `appInitProvider` — Initialization progress state
- `protocolRegistryProvider` — 8 protocol configurations
- `binaryManagerProvider` — Embedded binary management
- `apiClientProvider` — API + WebSocket client

### Features Implemented
| Screen | Status | Description |
|--------|--------|-------------|
| Dashboard | ✅ | Network stack health, onion addresses, quick actions |
| Protocols | ✅ | 8 protocols, config editor, test connection, add to chain |
| Chain Builder | ✅ | Visual chain editor (ReorderableListView), sing-box config gen |
| SimpleX Chat | ✅ | Contact list, chat UI, QR scanner stub |
| Settings | ✅ | Theme, VPN attack mode, binaries, notifications |
| System Tray | ✅ | Menu, notifications (stub) |

### Protocol Registry (8 Protocols)
```dart
// lib/core/protocol/protocol_registry.dart
static const List<ProtocolConfig> defaultProtocols = [
  ProtocolConfig(id: 'vless', name: 'VLESS', type: 'vless', ...),
  ProtocolConfig(id: 'vmess', name: 'VMess', type: 'vmess', ...),
  ProtocolConfig(id: 'trojan', name: 'Trojan', type: 'trojan', ...),
  ProtocolConfig(id: 'shadowsocks', name: 'Shadowsocks', type: 'shadowsocks', ...),
  ProtocolConfig(id: 'wireguard', name: 'WireGuard', type: 'wireguard', ...),
  ProtocolConfig(id: 'hysteria2', name: 'Hysteria 2', type: 'hysteria2', ...),
  ProtocolConfig(id: 'tuic', name: 'TUIC', type: 'tuic', ...),
  ProtocolConfig(id: 'shadowtls', name: 'ShadowTLS', type: 'shadowtls', ...),
];
```

### Chain Builder Algorithm
- **Graph**: Protocol compatibility matrix (VLESS↔WireGuard↔Hysteria2 etc.)
- **Pathfinding**: DFS for all paths, Dijkstra-style evaluation for best chain
- **Testing**: Parallel connection tests per protocol
- **Output**: sing-box JSON config with chained outbounds

## Embedded Binary Strategy
```
assets/bin/
├── linux-x64/      sing-box, tor, simplex-chat, coturn, v2ray
├── windows-x64/    sing-box.exe, tor.exe, simplex-chat.exe, coturn.exe, v2ray.exe
├── macos-arm64/    sing-box, tor, simplex-chat, coturn, v2ray
└── android-arm64/  sing-box, tor, simplex-chat, coturn, v2ray
```

**Extraction**: `BinaryManager` extracts to app support directory on first run, sets executable bits.

## Development Commands
```bash
# Code generation (Riverpod, Hive, Freezed)
flutter pub run build_runner build --delete-conflicting-outputs

# Analyze
dart analyze

# Build Linux
flutter build linux --release

# Build Android APK
flutter build apk --release

# Build Windows
flutter build windows --release
```

## Next Development Phase: SimpleX Auto-Bridge
**Files to create:**
- `lib/core/simplex/simplex_core.dart` — FFI bindings via `flutter_rust_bridge`
- `lib/core/bridge/auto_bridge.dart` — Bridge discovery, health monitoring, auto-failover

**Bridge Priority (Auto):**
1. Direct SMP (~50ms)
2. XFTP over VLESS (~80ms)
3. WireGuard + SimpleX (~100ms)
4. Hysteria2 + SimpleX (~120ms)
5. Tor Onion (~300ms, max anonymity)

**Auto-Failover Triggers:**
- Latency > 200ms sustained 10s
- Packet loss > 5% over 30s
- Connection timeout > 30s

## ParanoidX Store Integration
- Store browsing ONLY via VPN+Tor
- SILVER wallet integration (primary currency)
- Ed25519 signature verification on install
- Delta updates over VPN+Tor
- 90/10 revenue share (dev/store)

## Roadmap Reference
Full roadmap: `ROADMAP_RU.md` (Russian) + `README.md` (English)
- Phase 0: Foundation (current)
- Phase 1: SimpleX + Auto-Bridge
- Phase 2: ParanoidX App Store
- Phase 3: Streaming Service (OnlyFans-like)
- Phase 4: Decentralized Vault (Swarm + Torrent)
- Phase 5: Cross-app integration + SDK + DAO

## Common Pitfalls & Fixes

### 1. Missing go_router Dependency
**Error**: `Target of URI doesn't exist: 'package:go_router/go_router.dart'`
**Fix**: Add to pubspec.yaml: `go_router: ^14.2.0` then `flutter pub get`

### 2. CardTheme vs CardThemeData
**Error**: `The argument type 'CardTheme' can't be assigned to the parameter type 'CardThemeData?'`
**Fix**: Use `CardThemeData(` instead of `CardTheme(`

### 3. ThemeState Getter Name
**Error**: `The getter 'isDark' isn't defined for the type 'ThemeState'`
**Fix**: Use `isDarkMode` (the actual field name in ThemeState)

### 4. Process.kill Static Call Error
**Error**: `Instance member 'kill' can't be accessed using static access`
**Fix**: Use try-catch on process instance: `try { _process?.kill(ProcessSignal.sigterm); } catch (_) {}`

### 5. Exit Function Not Found
**Error**: `The function 'exit' isn't defined`
**Fix**: Add `import 'dart:io';` at top of file

### 6. Duplicate Variable Declarations
**Error**: `The name 'totalLatency' is already defined`
**Fix**: Use unique variable names in different scopes, or use block scoping properly

## Verification Checklist
- [ ] `dart analyze` → 0 errors (warnings OK)
- [ ] `flutter pub run build_runner build` → success
- [ ] `flutter build linux --release` → produces binary
- [ ] Network stack init: VPN port 1080 + Tor port 9050 listening
- [ ] Chain verification: `check.torproject.org` returns "IsTor"
- [ ] No DNS leaks (test via dnsleaktest.com through chain)
- [ ] System tray appears on Linux/Windows/macOS