# Embedding a Rust cdylib into an Android Gradle build via JNI (NDK)

Class of work: a Rust crate shipped inside an Android library Gradle module as
`lib<name>.so` in jniLibs, called from Kotlin through JNI. Used for the NeXX fork's
`rustcore` module (proxy-config parsers, AES-256-GCM/PBKDF2/SHA-256, BIP39).

## Module layout

```
rustcore/                     — module root == crate root
  Cargo.toml                  — [lib] crate-type = ["cdylib", "rlib"]  (rlib for host tests)
  build-rust.sh               — cross-compile script (below)
  build.gradle.kts            — com.android.library + kotlin.android (versions from root pluginManagement)
  src/lib.rs, crypto.rs, ...  — Rust sources (cargo)
  src/main/AndroidManifest.xml — EMPTY (namespace lives in gradle on AGP 8)
  src/main/java/com/.../RustCore.kt — Kotlin external declarations
  src/main/jniLibs/<abi>/lib<name>.so — built artifacts (gitignored)
```

Wire-up: `include(":rustcore")` in settings.gradle.kts;
`implementation(project(":rustcore"))` in the consumer's androidMain dependencies.

## Cross-compile script (build-rust.sh)

- `rustup target add aarch64-linux-android armv7-linux-androideabi x86_64-linux-android` first.
- Per ABI set the linker via env var (name = triple uppercased, dashes→underscores):
  `CARGO_TARGET_AARCH64_LINUX_ANDROID_LINKER=$NDK/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android26-clang`
  (armv7 → `armv7a-linux-androideabi26-clang`; x86_64 → `x86_64-linux-android26-clang`; API level = minSdk).
  Also set `CC_<triple>` / `CXX_<triple>` for build scripts.
- ALWAYS set a per-project `CARGO_TARGET_DIR` (e.g. `$HERE/target-android`) — never share one
  target dir between projects (a clean in one wipes the other's binaries; see SKILL.md pitfalls).
- `cargo build --release --target <triple>` then copy
  `target-android/<triple>/release/lib<name>.so` → `src/main/jniLibs/<abi>/`.
- cargo has its OWN registry cache — crates.io fetch works even while Gradle builds must run
  `--offline`. First fetch needs network; later builds hit `~/.cargo`.

## Gradle wiring

```kotlin
android {
  namespace = "com.nexx.rustcore"
  sourceSets["main"].jniLibs.srcDir("src/main/jniLibs")
}
val buildRust by tasks.registering(Exec::class) {
  commandLine("bash", "build-rust.sh")
  inputs.files("Cargo.toml", "build-rust.sh", "src/lib.rs", /* all .rs + assets */)
  outputs.dir("src/main/jniLibs")   // makes the task incremental
}
tasks.named("preBuild") { dependsOn(buildRust) }
```

## JNI contract rules

- `jni = "0.21"`; functions are `#[no_mangle] pub extern "system" fn Java_<pkg>_<Class>_<method>(env: JNIEnv, _: JClass, ...) -> jstring`
  (package dots → underscores, e.g. `Java_com_nexx_rustcore_RustCore_parseProxyConfig`).
- **Pass binary data across JNI as HEX STRINGS.** JVM strings are UTF-16; raw ByteArray needs
  extra plumbing. So: `aesGcmEncryptHex(keyHex, dataHex) -> hex(iv+ct+tag)`, decrypt returns hex(plaintext).
  Errors come back as JSON `{"error": ...}` — Kotlin branches on `out.startsWith("{")`.
- Kotlin side: `object RustCore { external fun ...; fun load(): Boolean = try { System.loadLibrary("nexxrust"); true } catch (...) { false } }`.
- **Bridge with fallback:** a `RustBridge` object whose `available` is lazy-loaded and whose every
  function returns null/false when the lib is missing or throws. Callers keep the old Kotlin path
  as fallback — a missing .so must never crash the app.

## Test on HOST before cross-compiling

`cargo test --release` (host target) with standard vectors — cross-compile errors are slow to
iterate, host tests are instant:
- PBKDF2-HMAC-SHA256("password","salt",1,32) = 120fb6cf…be17b; c=2 = ae4d0c95…74c43
- NIST AES-256-GCM zero vector (key=0,iv=0,pt=0^128) → ct+tag `cea7403d4d606b6e074ec5d3baf39d18d0d1c8a799996bf0265b98b5d48ab919`
  (that cea7… vector is AES-256; 0388dace… is the AES-128 one — mixing them wastes a cycle)
- SHA-256("abc") = ba7816bf…015ad
- BIP39: 16 zero bytes → 12 words ending "about"; 32 zero bytes → 24 ending "art"; corrupted last word must fail checksum
- parser goldens: ss:// SIP002 (`base64url(method:pass)@host:port#tag`) AND legacy (`base64url(method:pass@host:port)`),
  vless:// with `#fragment` remark + percent-encoding, vmess:// = base64(JSON)
- Big assets: DOWNLOAD, don't paste — BIP39 english wordlist via
  `curl -o src/english.txt https://raw.githubusercontent.com/bitcoin/bips/master/bip-0039/english.txt`
  then `include_str!`. Note: very large write_file payloads (~8K tokens) stall the stream —
  split big files into several writes or fetch by URL.

## rustc 1.99 compile fixes (hit in practice)

- non-ASCII bytes in `b"..."` literals are illegal → `"...".as_bytes()`
- `String` is not indexable by usize → `s.as_bytes()[i]`
- jboolean return: return `1`/`0` literals — `(cond as i32).into()` does not typecheck
- `a == 1 != b` is invalid (chained comparison) → `(a == 1) != b`
- aead `encrypt(nonce, payload)`: pass `&pt[..]`, not `&[0u8; N].as_ref()` (Payload: From<&&[u8]> fails)
- type inference on `collect()` feeding a match scrutinee → `collect::<Vec<_>>()` or restructure into a for loop

## Long builds: escape the tool time window with tmux

A foreground terminal call caps at ~420 s and a `terminal(background=true)` process is SIGTERM'd at ~300 s (log ends in `GRADLE_EXIT=143`) — the kill takes the whole process group, including the Gradle/Kotlin daemon, so a killed monolithic task (e.g. `:common:compileDebugKotlinAndroid` on a big KMP module) restarts from zero next run: Kotlin's incremental state is only written on task success, so repeated killed reruns never converge. Polling a log between killed reruns is NOT a workaround for builds longer than the window.

**Reliable pattern for any build expected to exceed the window:** run it inside a detached tmux session — the tmux server is outside the tool's process group and survives the kill:
```bash
tmux new-session -d -s <name> 'cd <project> && <build command> > /tmp/build.log 2>&1; echo "EXIT=$?" >> /tmp/build.log'
tmux ls                                   # confirm it is running
sleep 280; tail -1 /tmp/build.log          # poll with short foreground reads
tmux kill-session -t <name>               # cleanup when done
```
Hermes `cronjob_manage` one-shots are killed by the same window — do not use them for long builds. `background=true` + notify patterns is still fine for builds that fit in ~5 min.

## Gradle offline pitfalls when adding a NEW module

- **A new AGP library module's `extractDebugAnnotations` resolves `com.android.tools.lint:lint-gradle:<version matching the AGP>` (AGP 8.7.0 → 31.7.0). If that artifact is absent from the offline Gradle cache, the first build fails with "No cached version ... available for offline mode".** Fix: run that ONE task once without `--offline` (`./gradlew :<module>:extractDebugAnnotations`; dl.google.com is reachable) to populate the cache — afterwards `--offline` builds work. Check what is cached: `ls $GRADLE_USER_HOME/caches/modules-2/files-2.1/com.android.tools.lint/lint-gradle/`.
  *Why:* the lint configuration is resolved per-module at task execution time; offline mode resolves only cached artifacts, and a brand-new module has never resolved them.
- **Never disable `extractDebugAnnotations` to dodge the above.** `syncDebugLibJars` declares its `typedefs.txt` output as a required input and fails with "property 'typedefRecipe' specifies file ... which doesn't exist" when the producer never ran.
  *Why:* AGP wires task inputs/outputs assuming the producer executes; disabling the producer breaks the consumer instead of fixing the resolution.
- **Invoke the cross-compile script as `commandLine("bash", "build-rust.sh")` in the Exec task** — then the script needs no `chmod +x`, and a blocked foreground command cannot eat the chmod bit.
- **crates.io's API endpoint may return 403 while cargo itself works** — cargo fetches via `index.crates.io` + `static.crates.io`. Before concluding "no network for cargo", test `https://index.crates.io/config.json`.

## Build stability

- **"Gradle build daemon disappeared unexpectedly" means the daemon OOM'd.** Rerun with `--no-daemon -Dorg.gradle.jvmargs=-Xmx4g --offline --max-workers=1`.
  *Why:* the build JVM heap for a no-daemon run comes from `org.gradle.jvmargs`, not from `GRADLE_OPTS`; the default heap dies on large KMP compiles and the whole daemon vanishes mid-build.
- Pin `[profile.release]` in the crate to `lto = true, codegen-units = 1, strip = true` — the parsers+crypto+JNI crate lands at ~570 KB per ABI instead of several MB.

## Crypto migration compatibility (porting Kotlin crypto to Rust)

- **Keep the container/wire layout byte-identical when swapping the implementation** (here: AES-256-GCM output = iv(12) + ciphertext + tag(16), passed over JNI as hex) and call out any KDF semantic change in a code comment AND the work report.
  *Why:* the previous Kotlin "PBKDF2" was an iterated HMAC loop, not RFC 2898 PBKDF2 — switching to real PBKDF2-HMAC-SHA256 changes every derived key, so containers written before the switch will not decrypt after it. A silent KDF change turns a refactor into data loss; the layout stays stable so only the KDF note is needed.
- Port parsers and pure crypto as host-testable modules (`crypto.rs`, `proxy_parse.rs`, `bip39.rs`) separate from the JNI layer (`jni_api.rs`) — `cargo test --release` on host must be green BEFORE the first cross-compile, because each Android-target iteration costs minutes and each host iteration costs seconds.

## Control-plane modules (ports, health checks, routing) are host-testable too

- Keep decision logic PURE (no sockets): `route_decision(proxy_up, tor_up, target_onion, only_tor, allow_non_tor) -> "allow"/"block"` etc. — pure functions get plain unit tests.
- Socket-touching parts (SOCKS5 handshake+CONNECT, Tor control-port PARSEINFO, flock port alloc) get mock-server tests in a `*_tests.rs` module: spawn a `TcpListener` on 127.0.0.1:0 in the test, speak the minimal protocol bytes, assert the parsed result. This is how the control plane reached 30/30 host tests without a device.
- **Verify JNI symbol parity against the SHIPPED artifact, not the build dir:** extract the .so from the APK and diff its dynamic symbols against the Kotlin `external fun` list — a missing symbol is an `UnsatisfiedLinkError` only at runtime:
  ```bash
  unzip -q app.apk 'lib/arm64-v8a/libnexxrust.so' -d /tmp/so
  nm -D /tmp/so/lib/arm64-v8a/libnexxrust.so | grep -oE 'Java_[a-zA-Z0-9_]+' | sort > /tmp/rs.txt
  grep -oE 'external fun [a-zA-Z0-9]+' RustCore.kt | awk '{print $3}' \
    | sed 's/^/Java_com_nexx_rustcore_RustCore_/' | sort > /tmp/kt.txt
  diff /tmp/kt.txt /tmp/rs.txt   # must be empty
  ```

## Kotlin-side wiring pitfalls (hit when expanding the bridge)

- **Grep for ALL declarations of a class before patching it** — the fork carries duplicated classes in both `chat.simplex.app.domain...` and `chat.simplex.common.domain...` packages (e.g. two `PortAllocator`s); patching only the imported copy leaves `unresolved reference` in the other. `grep -rn "class PortAllocator" --include=*.kt common/src/androidMain`.
  *Why:* both packages compile into the same module; whichever copy a file imports is the one that must be patched, and other files may import the other copy.
- **Companion-object `private` members are invisible from top-level functions and the class body outside the companion** — hoist shared state (e.g. a `@Volatile var vpnActive` in the companion, referenced as `ClassName.vpnActive` from top-level code) instead of reaching for the instance property.
  *Why:* Kotlin resolves companion members by simple name only inside the companion; a top-level function in the same file needs the qualified `ClassName.member` form.
