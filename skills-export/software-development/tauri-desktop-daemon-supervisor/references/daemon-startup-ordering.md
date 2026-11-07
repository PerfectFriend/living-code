# Daemon Startup Ordering & Log Capture Contract

The supervisor's job is to observe the daemon. Two of the most common "the daemon is broken" symptoms are actually **ordering** and **capture** faults in the daemon or in the spawn call. This file is the reusable contract.

---

## 1. Bind listeners before slow bootstrap

A daemon that awaits a slow external dependency before spawning its listener tasks is unreachable for the entire bootstrap. The window is often minutes when the network is slow, and it looks exactly like "the daemon crashed" to every client.

**Contract**: the daemon spawns its listener tasks first, then performs slow init inside a background task that publishes progress through a status API method.

Why the ordering matters: a listener that exists but reports `not ready` is a *diagnosable* state — a client can show "connecting…", poll, and surface a real error. A listener that does not exist gives every client the same opaque "connection refused", whether the daemon is booting, crashed, or was never started.

**Pattern (Rust/Tokio)**:

```rust
// Spawn listeners first — they must be listening within milliseconds.
let p2p = tokio::spawn(async move { api::serve_p2p(addr, ctx).await });
let ws  = tokio::spawn(async move { api::serve_ws(addr, ctx).await });

// Slow init afterwards, in its own task, publishing status via the API.
tokio::spawn(async move {
    match tor::TorSession::new().await {
        Ok(session) => { ctx.set_tor(session.publish_onion().await); }
        Err(e) => { ctx.set_tor_error(e.to_string()); }
    }
});
```

**Consequence for the UI**: the slow subsystem legitimately reports `enabled=true, connected=false, address=null` during startup. That is a normal state, not a fault — render it as "bootstrapping", never as an error badge.

**Test for it**: start the daemon against a scratch store and assert the port is `LISTEN` within seconds, independently of whether the slow subsystem finished. If the assertion depends on the bootstrap, the ordering is wrong.

---

## 2. The supervisor must capture the child's output

If the daemon writes diagnostics to stderr and the supervisor spawns it with `Stdio::null()`, two things break at once:

- The daemon's own log file never appears, so its `logs` subcommand reports "no log file" — which reads like "the daemon never started" but actually means "nobody captured the output".
- The supervisor has no evidence to hand the user when diagnosing a crash.

**Contract**: redirect both stdout and stderr into the daemon's log path in append mode, and set the daemon's log-path env var to that same path, so the daemon's internal reader and the captured stream agree.

```rust
let log = OpenOptions::new().create(true).append(true).open(LOG_PATH)?;
Command::new(DAEMON_PATH)
    .arg(STORE_PATH)
    .env("DAEMON_LOG", LOG_PATH)
    .stdout(Stdio::from(log.try_clone()?))
    .stderr(Stdio::from(log))
    .spawn()?;
```

Append mode matters: two supervised generations must not overwrite each other's diagnostics.

---

## 3. Symptom → cause table

Run this before touching any code. The webview's "connection refused" is the *last* hop in the chain; fix the earliest broken link.

| Observation | Fault | Next probe |
|---|---|---|
| Process absent (`pgrep -f`) | Never started, or crashed instantly | Read the supervisor's captured log |
| Process alive, no `LISTEN` for its port (`ss -tln`) | Startup ordering — listener not yet spawned, or bootstrap blocks before spawn | Check whether the daemon awaits something before spawning listeners |
| Process alive, `LISTEN` present, API handshake fails | Wrong port/address, or the API task crashed after binding | Confirm the port the supervisor dials matches `NEXXUS_API_ADDR` |
| API answers, one method times out | Handler-level bug in that method | Call the method directly with the JSON-RPC client |
| API answers, webview still fails | Webview-side: missing `custom-protocol`, CSP without `connect-src` for the ws:// URL, or a stale binary | `G_MESSAGES_DEBUG=all` prints the URL actually being loaded |
| Two supervisor instances running | Store lock contention — the second daemon cannot initialise and serves nothing | `pgrep -af` both levels, kill the orphan, retest |

The last row is worth internalising: a duplicate supervisor is indistinguishable from a broken daemon at the socket level, and it silently invalidates every measurement taken while it is running.

---

## 4. systemd: the daemon must outlive the supervisor's unit lifecycle

A supervisor that spawns the daemon as a child process places it in the same control group. The unit default `KillMode=control-group` then kills the daemon on every `systemctl stop`/`restart` of the supervisor — the opposite of "the daemon outlives the monitor".

Set `KillMode=process` so only the supervisor is signalled; the supervisor's own restart logic then governs the daemon's fate.

Pair this with `Restart=on-failure` on the supervisor, and make sure the supervisor cannot exit cleanly on a routine UI action: a Tauri app whose last window closes ends its event loop and exits 0, which `Restart=on-failure` deliberately does not resurrect. In Tauri 2.x, intercept it:

```rust
let app = Builder::default().build(generate_context!())?;
app.run(|_handle, event| {
    if let tauri::RunEvent::ExitRequested { api, .. } = event {
        api.prevent_exit();   // keep the tray alive
    }
});
```

`App::run` returns `!`, so it must be the last statement — it cannot be chained into `.and_then(...)` after `build()`. A tray-only app should also intercept the window's close request and `hide()` instead of letting it destroy the last window.
