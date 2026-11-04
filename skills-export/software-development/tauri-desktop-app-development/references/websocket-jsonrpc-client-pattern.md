# WebSocket JSON-RPC Client for Local Daemons

## Pattern
Open a new WebSocket connection per request (simple MVP model):

1. `connect_async(url)` → WebSocket stream
2. `split()` into sender/receiver
3. Send JSON-RPC 2.0 request with unique `id`
4. Wait for matching response with timeout
5. Close connection

## Rust Implementation
```rust
use tokio_tungstenite::connect_async;
use futures_util::{SinkExt, StreamExt};
use tungstenite::Message;
use url::Url;

let url = Url::parse("ws://127.0.0.1:4010")?;
let (ws_stream, _) = connect_async(url).await?;
let (mut sender, mut receiver) = ws_stream.split();
sender.send(Message::Text(request_json)).await?;
let msg = receiver.next().await??;
```

## Testing
Run `cargo run --bin test-api-client` against the daemon to verify all methods before frontend integration.

## Limitations
- New connection per request adds latency (acceptable for MVP)
- No connection pooling or keepalive
- Each request must handle its own timeout
|