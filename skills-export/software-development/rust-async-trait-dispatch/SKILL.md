---
name: rust-async-trait-dispatch
description: "Use enum wrapper instead of Box<dyn> for async Rust traits."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [rust, async-trait, enum-dispatch, provider-pattern, object-safety]
    related_skills: [test-driven-development, systematic-debugging]
---

# Rust async trait dispatch via enum wrapper

## Class
Implementing async Rust traits that must be stored in collections, passed through rotation logic, or returned from factories — where `Box<dyn Trait>` is impossible because async methods make the trait non-object-safe.

## When to Use

Use this skill when implementing a new async trait in Rust that needs to be:
- Stored in a `Vec` or `HashMap` (requires `dyn` or enum)
- Passed through factory functions or rotation logic
- Returned from functions that need to hide the concrete type
- Mocked or swapped at runtime

Do NOT use this for sync traits (those can use `Box<dyn Trait>`) or when only one concrete implementation exists (no dispatch needed).

## Always-on rules

1. **Never use `Box<dyn AIProvider + Send + Sync>` for async traits.** Async methods in a trait make it non-object-safe; `dyn` is not permitted on stable Rust. Use an `enum` wrapper instead.

2. **Enum wrapper pattern: define `AnyProvider` enum with one variant per concrete provider, implement the trait by delegating to each variant.** Each concrete provider struct derives `Debug, Clone`. The enum derives `Clone`.

3. **Factory function returns the enum, not `Box<dyn Trait>`:** `pub(crate) fn create_provider(config: &ProviderConfig) -> AnyProvider { AnyProvider::from_config(config) }`. Match on `config.provider_type` to construct the right variant.

4. **Add new providers in 4 places:** (a) `ProviderType` enum variant, (b) `Display` impl, (c) `default_endpoint()` and `auth_description()` match arms, (d) `AnyProvider` enum variant + `from_config()` + all delegation match arms (`provider_type`, `endpoint`, `chat_completion`, `test_connection`, `list_models`, `is_retriable_error`).

5. **`ChatResponse` has no `id` or `created` fields.** It has `content`, `model`, `provider`, `tokens_used`, `latency_ms`. Do not construct with missing fields.

6. **`ChatRequest` requires `stream: bool` field.** Always include it when constructing test requests.

7. **`thiserror` `#[error(...)]` templates cannot format `Option<u16>` with `{status}`.** Convert to `Option<String>` via `.map(|s| s.as_u16().to_string())` and use `{status:?}` in the format string.

8. **`tokio::sync::RwLock::write()` returns `RwLockWriteGuard` directly, not `Result`.** Do not call `.unwrap()` on it; use `.await` directly. Same for `read()`.

9. **`rusqlite::Connection::close()` returns `Result<Connection, Connection>`, not `()`.** The error type does not implement `Display`. Map with `|_e| AIError::Database("...".to_string())` — do not interpolate the error.

10. **`rusqlite::query_map()` returns `Result<MappedRows>`, not an iterator.** Chain `.unwrap().map(|row| row.unwrap()).collect::<Vec<_>>()`.

11. **`getrandom::getrandom(&mut buf)` for random bytes**, not `OsRng::gen_vec()` or `OsRng::fill()` (removed from `aes_gcm::aead`). Add `getrandom = "0.2"` to dependencies.

12. **`thiserror` `From` impls enable `?` conversion.** Implement `From<reqwest::Error>`, `From<rusqlite::Error>`, `From<std::io::Error>`, `From<serde_json::Error>`, `From<base64::DecodeError>` for `AIError` so `?` works in async fns returning `Result<_, AIError>`.

## Procedure

1. Add `ProviderType::NewProvider` variant to the enum in `lib.rs`.
2. Add `Display`, `default_endpoint()`, `auth_description()` match arms for the new variant.
3. Create `src/providers/newprovider.rs` with `NewProvider` struct (`Debug, Clone`), `Client`, `endpoint` fields, and full `AIProvider` impl.
4. Add `mod newprovider;` and `pub use newprovider::NewProvider;` to `providers/mod.rs`.
5. Add `NewProvider(NewProvider)` variant to `AnyProvider` enum; add match arms in `from_config()` and all 6 delegation methods.
6. Add `NewProvider` to the `pub use` re-export list in `lib.rs`.
7. Run `cargo check -p w420-ai` after each change; fix non-exhaustive match errors before proceeding.
8. Run `cargo test -p w420-ai` to verify unit tests.
9. Run `cargo build --release` to verify full workspace.

## Pitfalls

- `Box<dyn AIProvider>` with async methods → compile error (not object-safe). Fix: enum wrapper, never `dyn`.
- `thiserror` `{status}` where `status: Option<u16>` → "trait bounds not satisfied" for `AsDisplay`. Fix: `Option<String>` + `{status:?}`.
- `RwLock::write().unwrap()` → `RwLockWriteGuard` is not `Result`, `.unwrap()` fails. Fix: `.await` without `.unwrap()`.
- `Connection::close()` error doesn't implement `Display` → `format!("{e}")` fails. Fix: ignore the error or use a static string.
- `query_map().collect()` → `MappedRows` is not an iterator. Fix: `.map(|row| row.unwrap()).collect()`.
- `OsRng` from `aes_gcm::aead` removed → use `getrandom::getrandom`.
- Missing `stream: bool` in `ChatRequest` literal → E0063 missing field. Fix: add `stream: false`.
- Constructing `ChatResponse` with `id`/`created` fields → E0560 no such field. Fix: use only `content`, `model`, `provider`, `tokens_used`, `latency_ms`.

## Verification

- `cargo check -p w420-ai` — exit 0, no errors
- `cargo test -p w420-ai` — all tests pass
- `cargo build --release` — full workspace compiles

## References

None yet.
