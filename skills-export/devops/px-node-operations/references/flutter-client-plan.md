# Flutter Client Development Plan - Simplex Chat for PX Node

## Overview
Build a Flutter client for SimpleX Chat that connects to the PX Node bridge via WebSocket.

## Architecture

```
Flutter Client ──WS──> Bridge (simplex-chat-island CLI) ──SMP──> SMP Server (onion)
                                    │
                                    └─ XFTP ──> XFTP Server (onion)
                                    └─ Coturn ──> WebRTC calls (onion)
```

## Project Structure

```
apps/simplex_client/
├── lib/
│   ├── core/
│   │   ├── api_client.dart       # HTTP + WebSocket to Go API
│   │   ├── tor_proxy.dart        # SOCKS5 Tor routing
│   │   ├── state/                # Riverpod/Bloc state management
│   │   └── crypto/               # E2EE helpers
│   ├── features/
│   │   ├── chat/                 # Messages, contacts, groups
│   │   ├── bridge/               # Bridge status, QR, reconnect
│   │   ├── contacts/             # Add via invite/QR
│   │   ├── files/                # XFTP media transfer
│   │   ├── calls/                # WebRTC via Coturn
│   │   └── settings/             # Tor, identity, notifications
│   └── main.dart
```

## Phase 1: Foundation (Week 1)
- [ ] Project setup with Riverpod + GoRouter
- [ ] HTTP client with Tor SOCKS5 proxy support
- [ ] WebSocket client for bridge connection
- [ ] State management (Riverpod)
- [ ] Basic theming (dark/light, CSS variables from dashboard)

## Phase 2: Core Chat Features (Week 2)
- [ ] **Bridge Connection** - WS to `ws://localhost:5230`, auto-reconnect
- [ ] **Contact Management** - Add via invite link/QR, `/contacts` sync
- [ ] **Messaging** - Send/receive text, `/send` via SimplexCmd
- [ ] **Message History** - SSE stream `/api/chat/stream`, local SQLite cache
- [ ] **E2EE** - Use SimpleX protocol (built into simplex-chat-island CLI)

## Phase 3: Media & Calls (Week 3)
- [ ] **XFTP Integration** - File upload/download via `xftp://` onion
- [ ] **WebRTC Calls** - Coturn ICE servers via `ice_onion:3478`
- [ ] **Voice Messages** - Record → XFTP upload → send link

## Phase 4: Tor & Identity (Week 4)
- [ ] **Tor Routing** - All HTTP/WS via SOCKS5 `127.0.0.1:9050`
- [ ] **Onion Addresses** - QR codes for SMP/XFTP/Dashboard/ICE
- [ ] **Identity** - Local keypair, fingerprint verification

## Phase 5: Polish (Week 5)
- [ ] **Notifications** - FCM/local push for new messages
- [ ] **Offline Support** - Local DB, sync on reconnect
- [ ] **Themes** - Dark/light, custom accents
- [ ] **Multi-account** - Multiple profiles

## API Integration Points

| Feature | Endpoint | Method |
|---------|----------|--------|
| Bridge Status | `/api/chat/status` | GET |
| Bridge Reconnect | `/api/chat/connect` | POST |
| Bridge QR | `/api/chat/qr` | GET |
| Send Message | `/api/chat/send` | POST |
| Message History | `/api/chat/history` | GET |
| SSE Stream | `/api/chat/stream` | GET |
| Contacts | `/api/chat/contacts` | GET |
| Own Address | `/api/chat/address` | GET |
| Dashboard | `http://onion/` | GET |
| ParanoidX Health | `/api/paranoidx/status` | GET |

## Bridge Connection Flow
1. App starts → connect to `ws://localhost:5230`
2. Bridge connects to `simplex-chat-island` CLI via WS
3. CLI connects to SMP server via Tor onion
4. All traffic routes through Tor SOCKS5 `127.0.0.1:9050`

## Dependencies
- `riverpod` - State management
- `go_router` - Navigation
- `web_socket_channel` - WebSocket
- `http` + `socks5_proxy` - Tor routing
- `sqlite3` - Local message cache
- `flutter_webrtc` - WebRTC calls
- `qr_flutter` - QR codes
- `image_picker` - Media