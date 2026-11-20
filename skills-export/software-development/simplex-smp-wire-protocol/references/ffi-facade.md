# FFI facade recipe (feature `ffi`) — exposing smp-rs to Android/iOS clients

Goal: a cdylib/uniffi-ready layer over the SMP/XFTP agent core with zero env access and no panics across the boundary.

## Wiring

```toml
# Cargo.toml
[features]
ffi = []
```

```rust
// src/lib.rs
#[cfg(feature = "ffi")]
pub mod ffi;
```

Verify both configs after every change:

```bash
cargo check --offline --no-default-features   # lib without probes/ffi deps
cargo check --offline --features ffi           # facade compiles
cargo test --offline -- --test-threads=1       # default suite stays green
```

## Contract rules

- **Opaque handles, not objects.** `static AGENTS: OnceLock<Mutex<HashMap<u64, Agent>>>`; `next_id()` from a separate counter; `create_contact(...) -> (u64, String)`, `join_contact(...) -> u64`, `drop_agent(id)` removes. Never return `&Agent` or a Rust enum across FFI.
- **Hex for binary, String for errors.** keyHash/body in as hex (`unhex`/`hex` helpers), every fallible fn returns `Result<T, String>` — uniffi maps this to exceptions on the Kotlin side; never `unwrap`/`expect` on the FFI path.
- **No `std::env` on the FFI path.** Every toggle (host, port, keyHash, profile, E2E flag) is an explicit parameter. Env gates (`SMP_E2E`, `SMP_STRICT`) are CLI/test-only; if a feature must be configurable from mobile, add a parameter and store it on the handle, don't read env lazily.
- **Threading.** `std::sync::Mutex` is fine (short critical sections, no await inside); the future async engine goes behind `AsyncSmpClient` (tokio `spawn_blocking`), and the FFI layer calls it via a runtime handle — don't block a UI thread on `recv`: expose `try_recv` + poll, mirroring the JNI `smpPoll` 300–400 ms read-timeout rule.

## Skeleton

```rust
use std::collections::HashMap;
use std::sync::{Mutex, OnceLock};

fn agents() -> &'static Mutex<HashMap<u64, Agent>> {
    static A: OnceLock<Mutex<HashMap<u64, Agent>>> = OnceLock::new();
    A.get_or_init(|| Mutex::new(HashMap::new()))
}

pub fn create_contact(host: &str, port: u16, key_hash_hex: &str, profile: &str)
    -> Result<(u64, String), String>
{
    let kh = hex_to_32(key_hash_hex)?;               // explicit param, no env
    let client = Client::connect_plain(parse_addr(host, port)?, &kh)?;
    let (agent, link) = Agent::create_contact(client, host, port, &kh, profile)?;
    let id = next_id();
    agents().lock().unwrap().insert(id, agent);
    Ok((id, link))
}
```

## Pitfalls

- Forgetting `#[cfg(feature = "ffi")]` on the module makes the default Android build pull the facade's deps; forgetting the feature in `[features]` makes `--features ffi` a resolution error.
- Returning `Result<T, String>` is required — `panic = "abort"` cdylibs plus an `unwrap` = a crashed Android process, not a Kotlin exception.
- Hex-decoding user input without length check: validate exactly 32 bytes for keyHash before `try_into`, return `"keyhash must be 32 bytes"`.
- Storing agents in a plain `static mut`/`lazy_static` without a mutex: uniffi calls come on arbitrary threads; `OnceLock<Mutex<..>>` is the minimal correct registry.
- Blocking recv on the caller thread: always pair a handle with `try_recv`/poll semantics on mobile; see the read-timeout rule in SKILL.md (UI-thread poll must use 300–400 ms timeouts to avoid ANR).
