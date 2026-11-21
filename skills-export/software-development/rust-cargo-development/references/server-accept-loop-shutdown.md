# Server accept-loop & shutdown (Rust `std::net`)

Applies to any Rust server whose `serve()` loop must be stoppable: an `Engine`
bound to a `TcpListener`, a protocol relay, a local test harness used by e2e
tests.

## The defect: a shutdown flag checked only AFTER a blocking `accept()`

The canonical broken shape:

```rust
for conn in self.listener.incoming() {
    if self.shutdown.load(Ordering::Relaxed) { break; }
    // ... spawn a worker per connection
}
```

`shutdown.store(true)` then `join()` on the serve handle **hangs forever**.
*Why:* `incoming()` parks in the kernel inside `accept()` and only yields when a
client connects — the flag check after it is unreachable while the server is
idle. The flag is not "checked too late", it is **never reached**.

Symptom shape: the server works fine under test load (a client always connects
first, so the loop advances and the flag is finally observed), and hangs only in
the idle case — which is exactly the case a shutdown test exercises.

## Do NOT fix it by putting the listener in `O_NONBLOCK`

The tempting fix is `listener.set_nonblocking(true)` plus a poll loop with a
sleep. It does make the flag observable — and it silently breaks the layer
below.

*Why:* `O_NONBLOCK` lives in the socket's open file description, and on Linux
`accept()` copies that description to the new connection. **The accepted socket
inherits the listener's `O_NONBLOCK`.** Every per-connection read path then
returns `EAGAIN` ("Resource temporarily unavailable") instead of blocking.

Symptom shape: the shutdown bug disappears and the failure moves to an
*unrelated* test — typically an e2e test that now dies on a 60s read timeout,
intermittently, in a suite that was green before. The accept-loop change is
one layer away from where the failure surfaces, so it reads as a protocol or
crypto bug rather than a socket-mode regression.

If a non-blocking accept loop is genuinely required (e.g. a multiplexed
`poll()`/`tokio` reactor), the accepted socket must be explicitly switched back
to blocking with `stream.set_nonblocking(false)?` — but prefer the recipe below,
which needs no mode juggling at all.

## Recipe: blocking accept + wake-up connection

Keep the listener blocking. A watcher thread polls the flag; when it is set, it
opens a throwaway connection to the listener's own address, which makes
`accept()` return so the loop can observe the flag.

```rust
pub fn serve(&self) -> std::io::Result<()> {
    let shutdown_flag = self.shutdown.clone();
    let watcher_stop = std::sync::Arc::new(AtomicBool::new(false));
    let watcher_stop_thread = watcher_stop.clone();
    let watcher = self.listener.local_addr().ok().map(|addr| {
        thread::spawn(move || {
            while !watcher_stop_thread.load(Ordering::Relaxed) {
                if shutdown_flag.load(Ordering::Relaxed) {
                    // Wake the accept loop; the connection is dropped there.
                    let _ = std::net::TcpStream::connect(addr);
                    return;
                }
                thread::sleep(std::time::Duration::from_millis(50));
            }
        })
    });

    let result = loop {
        if self.shutdown.load(Ordering::Relaxed) {
            break Ok(());
        }
        let tcp = match self.listener.accept() {
            Ok((t, _peer)) => t,
            Err(e) => {
                if self.shutdown.load(Ordering::Relaxed) {
                    break Ok(());
                }
                eprintln!("[engine] incoming: {e}");
                continue;
            }
        };
        // The wake-up connection — or any connection arriving after the flag
        // was set — must not be served.
        if self.shutdown.load(Ordering::Relaxed) {
            break Ok(());
        }
        thread::spawn(move || {
            if let Err(e) = handle_conn(tcp) {
                if std::env::var_os("SMP_DEBUG").is_some() {
                    eprintln!("[engine] conn error: {e}");
                }
            }
        });
    };

    watcher_stop.store(true, Ordering::Relaxed);
    if let Some(w) = watcher {
        let _ = w.join();
    }
    result
}
```

Notes:
- The watcher exits on its own once it has fired, or is stopped by
  `watcher_stop` if `serve()` returned for another reason (listener error).
- The wake-up connection is accepted and immediately dropped — it must not be
  handed to a worker, or the worker sees a socket that never sends a handshake.
- The bound address must be a real port. With `127.0.0.1:0` the OS assigns the
  port at `bind()` time — read it back via `listener.local_addr()`; the watcher
  cannot connect to the literal `:0`.

## Test the shutdown path explicitly

A server whose flag is only checked after `accept()` passes every test that
connects first and hangs in the one that does not. Assert the bounded exit:

```rust
#[test]
fn shutdown_flag_stops_serve_loop() {
    let engine = Engine::bind_plain("127.0.0.1:0").expect("bind");
    let (_addr, _shutdown, shutdown, handle) = spawn_engine(engine);
    std::thread::sleep(Duration::from_millis(150));
    shutdown.store(true, Ordering::SeqCst);
    let (tx, rx) = std::sync::mpsc::channel();
    std::thread::spawn(move || { let _ = handle.join(); let _ = tx.send(()); });
    assert!(rx.recv_timeout(Duration::from_secs(3)).is_ok(),
        "PROBE FAIL: serve loop did not exit after shutdown");
}
```

Keep this probe as a permanent regression test. "It exits" is not the assertion —
the bounded exit under `recv_timeout` is.

## Verification: repetition, not one green run

A socket-mode regression is intermittent by nature (it only bites when a read
happens to land at the wrong moment). One green full-suite run proves nothing.

```bash
for i in 1 2 3; do
  CARGO_TARGET_DIR=$(mktemp -d) cargo test --offline > /tmp/loop$i.log 2>&1
  echo "run$i exit=$?"
  grep -E '^test result:' /tmp/loop$i.log | tail -3
done
```

Require the same passed/failed counts on every run before calling the flake
closed. If a run fails, do not start debugging the failing test in isolation —
re-run the whole suite first: an intermittent failure in one target is a
symptom of a shared-resource or timing regression, not necessarily a bug in
that target.

## Symptom → cause table

| Symptom | Likely cause |
|---|---|
| `join()` on the serve handle hangs with no client connected | flag checked only after blocking `accept()` |
| `failed to fill whole buffer` / EAGAIN in an e2e test, intermittent | listener was put in `O_NONBLOCK`; accepted sockets inherited it |
| A test times out at exactly the socket read timeout | same as above — the read never blocks, the peer never answers in time |
| Build says "Finished" but behavior is identical to before the edit | stale rlib in the shared `CARGO_TARGET_DIR` — re-verify in a fresh target dir |
