---
name: nexx-rust-messenger-client
description: Use when building NeXX. Rust SMP core + Android JNI interop.
version: "1.0"
author: thomas
license: AGPL-3
tags: [nexx, simplex, smp, rust, android, jni]
related_skills: [simplex-smp-wire-protocol]
metadata:
  hermes:
    tags: [nexx, simplex, smp, rust, android, jni]
    related_skills: [simplex-smp-wire-protocol]
---

# NeXX — SimpleX-совместимый мессенджер (Rust-ядро + Android)

## Гит-репозиторий

- Репозиторий проекта: **`PerfectFriend/NeXXChat`** (приватный), remote в `~/Projects/NeXX` → `https://github.com/PerfectFriend/NeXXChat.git`.
- **Git NeXX:** локальная ветка `master` — пуш `git push origin HEAD:master` (`git push origin main` падает: «src refspec main does not match any»).
- Рабочий аккаунт GitHub — **PerfectFriend** (`gh auth status --active` → PerfectFriend, keyring). Токен DarkPushkin тоже работает, но не нужен.
- **Ловушка:** глобальный `credential.https://github.com.helper = !/usr/bin/gh auth git-credential` отдаёт токен АКТИВНОГО аккаунта. Если репозиторий принадлежит другому владельцу — `git ls-remote` печатает «Repository not found», хотя репо существует. Лечится скобовым helper: `git -c credential.helper= -c credential.helper='!f() { echo "username=OWNER"; echo "password=$(gh auth token --user OWNER 2>/dev/null)"; }; f' <cmd>` (пустой helper ПЕРВЫМ — иначе keyring-помощник ответит раньше).
- `git push` в `NeXX` работает штатно (глобальный helper + PerfectFriend). Не ставить локальный `credential.helper` на другой аккаунт.

## RustSimplex (`~/Projects/simplex-rs`) — не дублировать

- `~/Projects/simplex-rs` = репо **PerfectFriend/RustSimplex**, crate `smp-rs` (lib `smp_rs`). В нём УЖЕ есть зрелая реализация SMP/XFTP/agent-протокола, проверенная live-interop против настоящих simplexmq v6.5.0.17 (SMP over TLS, XFTP over HTTP/2), 35 тестов, docs/AUDIT.md + SECURITY.md + AUDITOR-LETTER.md.
- В `NeXX/rustcore` (crate `nexxrust`) ~2500 строк дублируют `smp-rs`: `protocols/smp.rs` ↔ `smp-rs/src/protocol.rs`, `protocols/smp_wire.rs` ↔ `src/encoding.rs`+`src/protocol.rs`, `protocols/smp_client.rs` ↔ `src/client.rs`+`src/transport.rs`, `crypto.rs` ↔ `src/crypto.rs`.
- **НЕ дублируется и остаётся только в NeXX:** `keytree.rs`/`bip39.rs` (BIP32/SLIP-0010/BIP39), `jni_api.rs` (JNI-мост в Android), `control.rs` (порты/xray/tor/ss-links), `proxy_parse.rs`.
- **Есть только в smp-rs и стоит переиспользовать:** роутер/сервер (`server.rs`), agent-протокол (`agent.rs`), чат-протокол (`chat.rs`), XFTP (`xftp.rs`), `store.rs` (персистентность), `proxy.rs`, PQ-ratchet (`pq.rs`/`pqdr.rs`).
- Крипто-семантика `cryptoBox` в эталоне simplexmq — **KAT-доказано**: `cryptoBox secret nonce s = xSalsa20 secret nonce s` (~1324-1328), где `xSalsa20` (~1478) = `XSalsa.initialize 20 secret (zero16 <> iv0)` + `XSalsa.derive state0 iv1`, что эквивалентно **secretbox(key = HSalsa20(secret, 0^16), nonce)**. Т.е. pre-слой `HSalsa20(secret, нули)` обязателен: сырой DH или ключ цепочки НЕ подаётся в XSalsa20Poly1305 напрямую. Доказательство: реконструкция xSalsa20 по C-ядру cryptonite воспроизводит штатный KAT `cryptonite-0.30/tests/XSalsa.hs` (vectorsCB) и побайтово равна libsodium `crypto_box(msg,nonce,pk,sk)`; вариант `secretbox(сырой DH)` эталону НЕ равен. Реализация в NeXX: `hsalsa20()` + `crypto_box_beforenm()` в `rustcore/src/protocols/smp.rs`; регрессионный KAT `crypto_box_kat_matches_simplexmq` (вектор от libsodium crypto_box). Не убирать этот слой «для чистоты» — без него wire-формат не совместим.
- Порядок байт secretbox: `tag(16) || ciphertext` (NaCl/libsodium, в Haskell `BA.convert tag <> c`). Crate `crypto_secretbox` (RustCrypto) **уже отдаёт tag впереди** — переставлять байты НЕ надо; прежний swap `ct||tag→tag||ct` был багом и ломал формат (пойман KAT-тестом).
- При кросс-компиляции под Android учитывать: `smp-rs` тянет tokio + rustls(aws_lc_rs) + h2 — для JNI/cdylib лучше брать только `encoding`/`crypto`/`protocol` (без tokio-слоя).

## When to Use
Любая работа по проекту NeXX (`~/Projects/NeXX`): Rust-ядро протокола (`rustcore/`), JNI-мост и
UI (`app-rust/`, `apps/multiplatform/common/.../RustBridge.kt`), gradle-сборка APK, проверка
совместимости с живой сетью SimpleX, обновление отчёта проекта. Триггеры: «NeXX», «NeXX-проект»,
«совместимость с SimpleX/SMP», «собери APK NeXX», «продолжай эволюцию проекта».

## Назначение
NeXX (`~/Projects/NeXX`) — собственный клиент сети SimpleX на Rust с совместимостью по
протоколу (SMP: TLS+ALPN `smp/1`, handshake, шифрование блоков, команды очередей; XFTP).
Android-обёртка — на plain JNI, `applicationId = chat.nexx.app` (НЕ `chat.simplex.app`:
конфликт с установленным SimpleX), имя приложения `NeXX` во всех locale-ресурсах `MR/`.

## Always-on правила
- **Протокольные детали — в скилле `simplex-smp-wire-protocol`** (кодировка, handshake, крипто
  блоков, подпись ключа сессии, рецепты проверки). Читай его перед правкой любой кодировки или
  крипто; не по памяти и не по догадкам.
- **Отчёт проекта:** `~/Projects/NeXX/ОТЧЁТ-NEMOTRON-HERMES.md`. После каждого этапа обновляются
  разделы **3** (протокол и статус совместимости), **8** (APK и доставка), **9** (тесты и
  фактический вывод команд), **10** (блокеры и следующие шаги). В отчёт идёт только реальный
  вывод; непроверенное помечается явно («прогон запущен, результат не верифицирован»).
- **Только JNI, без UniFFI** (`crate jni`): вход — `app-rust/src/lib.rs`, UI — `app-rust/src/ui.rs`,
  мост — `rustcore/src/main/java/com/nexx/rustcore/RustCore.kt`.
  Новые экраны (ProxySettings, NetworkSettings и т.п.) подключаются через
  `ModalManager.showModal` из `commonMain`.
- **app-rust компилируется ТОЛЬКО под Android** (`ndk-sys` имеет `compile_error!` на не-Android
  хосте) — host-проверка `cargo build` в `app-rust` всегда падает; верифицируй UI-код
  кросс-сборкой `./build-android.sh aarch64-linux-android`.
- **openssl под Android — только vendored**: в `rustcore/Cargo.toml` openssl вынесен в
  `[target.'cfg(target_os = "android")'.dependencies]` с `features = ["vendored"]` (в NDK готовой
  libssl нет, системная сборка падает на `openssl-sys`); хост берёт системный openssl.
  После правки зависимостей: `app-rust/build-android.sh` (все 3 ABI) → скопировать
  `app-rust/target/<triple>/release/libnexxapp.so` в `app/src/main/jniLibs/<abi>/`
  (arm64-v8a / armeabi-v7a / x86_64; каталог в .gitignore — бинарники не коммитить, M5) → `gradle :app:assembleDebug` (системный gradle из
  `~/build/bin`, wrapper'а в корне репо нет) → проверить `nm -D … | grep Java_` и
  `unzip -l APK | grep libnexxapp`.
- **Аудит перед фичами (правило владельца):** перед новой фичей — внутренний аудит и дебаг
  накопленного: `cargo clippy --release --all-targets` без warning'ов, `cargo test --release`,
  живые прогоны, чистка dead code/unused imports. Техдолг не копить «на потом».
- **UI мессенджера — по правилу владельца «как Telegram»:** двухпанельный чат (список чатов
  слева, переписка справа, поле ввода снизу), максимум 3 клика от входа до отправки сообщения,
  Nothing лишнего в кадре, полезная площадь используется по максимуму. Не городить модалки,
  лишние тулбары и многошаговые мастера там, где хватает одного экрана.
- **In-app клавиатура и egui-приложение NeXX:** Compose-клавиатура
  `com.narde.keyboard.StandardKeyboard` живёт в отдельном репо `PerfectFriend/in-app-keyboard`
  (пустой манифест, нет IME/Accessibility-сервисов, весь ввод — только в хостовый `onKey`;
  privacy-аудит в `docs/PRIVACY-AUDIT.md`, см. скилл `android-inapp-keyboard`) и подключена во
  всех полях Compose-форка Narde через `SecureTextField` + глобальный оверлей. В `app-rust`
  (egui/winit, NativeActivity) ввод идёт через winit `InputConnection` — **там участвует
  СИСТЕМНАЯ IME (Gboard)**, in-app Compose-клавиатура egui-поля заменить не может. Если для
  egui-сборки критична приватность ввода — чат-UI надо собирать в Compose-форке, а не в egui.
- **Экран Chats (реализован в `app-rust/src/ui.rs`):** отдельный поток-воркер
  (`chat_worker`: connect → NEW → SUB → цикл poll/ACK), UI общается с ним через
  `mpsc`-каналы (`WorkerCmd::Send/Quit` → воркер, `ChatEvent::Status/Ready/Incoming/SentOk/Err` → UI);
  перерисовка по `ctx.request_repaint_after(400ms)` пока чат online. Ключи сессии — из keytree
  через зашифрованное хранилище очередей (H5, см. ниже). Host-проверка того же потока —
  бинарь `rustcore/src/bin/chat_flow.rs` (`CHAT UI FLOW OK` против публичного релея:
  NEW→SUB→SEND→recv с дешифровкой→ACK→DEL).
- **Конфиг релеев — `app-rust/src/servers.rs` (M6):** список релеев (name/host/port/ca_pem/key_hash)
  живёт там, UI выбирает релей из ComboBox, CA подставляется ТОЛЬКО из конфига — неизвестный
  host:port отклоняется, чужой CA не подставляется. Хардкод CA в UI-коде запрещён.
- **Reconnect/backoff в чат-воркере (M3):** воркер обёрнут в цикл `'reconnect` — connect/NEW/
  queue-store/recv ошибки не завершают поток, а уходят в экспоненциальный backoff 1s→30s
  (удвоение, cap 30s, сброс в 1s при успехе); `Quit` во время backoff завершает сразу.
  Один сетевой сбой не должен убивать чат навсегда.
- **FLAG_SECURE (M4):** в `android_main` (app-rust/src/lib.rs) сразу после старта:
  `android_app.set_window_flags(android_activity::WindowManagerFlags::SECURE, WindowManagerFlags::empty())`
  (android-activity 0.6, `SECURE = 0x2000`; winit `AndroidApp` deref'ится в `android_activity::AndroidApp`).
  Запрет скриншотов/записи экрана — на экране бывает seed.
- **JNI-сессии SMP — паттерн `jni_smp.rs`**: состояние живёт в `static Mutex<HashMap<i64, Session>>`,
  наружу — только JSON-строки через `env.new_string` (`{"ok":…}`), ошибки — `{"ok":false,"error":…}`;
  Kotlin-сторона объявляет `@JvmStatic external fun …: String` с теми же именами
  (`Java_com_nexx_rustcore_RustCore_smp*`). Проверка без эмулятора: `nm -D libnexxapp.so | grep <имя>`
  + `unzip -l APK | grep .so` — рантайм-прогон на устройстве отдельно.
- **Правило JNI-сессий (обнаружено аудитом):** в JNI/FFI entry points НЕ должно быть
  захардкоженных ключей — `smpConnect`/`smpNewQueue` принимают ключи параметрами
  (`auth_sk_hex`, `dh_sk_hex`; hex из keytree: seed → `derive_path_ed25519`). Захардкоженный ключ
  в ndk-библиотеке — дефект релизного уровня: все сессии создавались бы на одном общем ключе.
  Открытый шаг: Kotlin-сторона пока передаёт дефолтные значения — надо протащить реальные ключи
  из keytree до вызовов `smp*`; до этого боевые очереди через JNI не поднимать.
- **JNI-poll не должен блокировать UI-поток:** у trait `TlsIo` есть `set_read_timeout` —
  `smpPoll` обязан ставить короткий таймаут (300–400 мс); дефолтные 60 с вешают воркер и грозят
  ANR. Порядок poll-цикла: `take_pending()` → команды → чтение; WouldBlock/EAGAIN/таймаут =
  «нет данных», не EOF.
- **Секреты** (ключи, токены, пароли, api_id/api_hash) — только в `~/.hermes/secrets/*` (600,
  вне git). В коде, отчёте и логах — `[REDACTED]`; утечку в чат/лог считать инцидентом.
- **Совместимость доказывается живым прогоном** против эталонного `smp-server` (см.
  `simplex-smp-wire-protocol` § Interop procedure): self-тесты «клиент+сервер, написанные мной»
  не доказывают wire-совместимость. Против эталона `smp-ref` (v7.0.1.0) пр`r`огоняется полный цикл:
  PING → NEW/IDS → SEND/OK → MSG (E2E payload дешифрован и совпал) → ACK/OK → DEL/OK (`INTEROP OK`).
  Против **публичных релеев v7.1+** все три уровня закрыты живым прогоном (см. «Live-прогоны» ниже):
  SMP transport, XFTP v4 и agent-level (все 8 AMsgType с дешифрованным E2E-телом) — все `INTEROP OK`.
  Незакрытый блокер пишется честно, без «должно работать». Не считаются доказательством.

## Приёмка аудита (обязательные доказательства, не декларации)

Каждое закрытие находки = код + воспроизводимый тест + приёмочная команда. Проверенный набор:
```bash
cd ~/Projects/NeXX/rustcore
cargo test --release --lib                      # 105/105 (вкл. tor_transport onion-detect)
cargo test --release --test audit_c1_pinning    # 7 негативных C1
bash scripts/interop-all.sh smp6.simplex.im:5223   # 13 PASS: 8 SMP vs smp6 (chat_flow, agent_smoke, agent_rotate, smp_cmds, invite_flow, contact_link_smoke, agent_rotate_lib_smoke, group_smoke) + 4 XFTP vs xftp1 (xftp_smoke, xftp_chunk, xftp_file_smoke, xftp_big_smoke 8MB) + unit (CA из rustcore/assets/, НЕ из scratch)
strings "$CARGO_TARGET_DIR/release/libnexxrust.so" | grep -cE "secret=|sessId=|WORKS="   # 0
strings "$CARGO_TARGET_DIR/release/libnexxrust.so" | grep -c "/home/thomas"             # 0
```
- **Путь release-артефактов — НЕ `target/release/`, а `$CARGO_TARGET_DIR/release/`.** Для `rustcore`
  `CARGO_TARGET_DIR=/home/thomas/build/cache/cargo-target` (общий кэш), поэтому
  `strings target/release/libnexxrust.so` падает «No such file» — всегда подставлять
  `"$CARGO_TARGET_DIR/release/libnexxrust.so"` (или `find $CARGO_TARGET_DIR -name libnexxrust.so`).
  `app-rust` переопределяет target на свой `app-rust/target/`.
- **CA-цепочка релея живёт в репо** (`rustcore/assets/smp6-5223-chain.pem`), а НЕ в `~/.hermes/cache/scratch` — scratch чистится через 24 ч, и `interop-all.sh` с CA из scratch молча даёт ложные FAIL (прогон падает на TLS-верификации, хотя код исправен). Если `assets/` файла нет — переснять: `openssl s_client -connect smp6.simplex.im:5223 -showcerts </dev/null 2>/dev/null | awk '/BEGIN CERT/,/END CERT/' > rustcore/assets/smp6-5223-chain.pem`.
Правила, выросшие из провалов аудита:
- **Секреты не в строках**: диагностика (`secret=`, `sessId=`, `sk=`, `nonce=`) в `Err(String)` и в `Debug` запрещена — только статический текст. Приёмка через `strings` по релизному `.so`, а не «я удалил print».
- **`.so` без путей сборки**: `--remap-path-prefix` НЕ убирает строки из vendored OpenSSL (ENGINESDIR и т.п.) — нужен ещё пост-процесс в `app-rust/build-android.sh`. **КРИТИЧНО: замена в бинарнике обязана быть СТРОГО РАВНОЙ ДЛИНЫ** (assert на `len(new) == len(old)` и на сохранение размера файла). Замена 12 байт на 8 сдвигает ELF на 4 Б на вхождение → `nm: file too short`, 0 JNI-экспортов, библиотека не грузится на устройстве — при этом `strings`-приёмка (0 путей) проходит ЗЕЛЁНОЙ и дефект невидим. Обязательная приёмка после пост-обработки: `nm -D "$out" | grep -c 'Java_'` > 0 (иначе `exit 1`), плюс `readelf --dyn-syms` по всем `.so` внутри собранного APK. Ловушка шелла: `nm -D ... | grep -q 'Java_'` при `pipefail` даёт ложный FAIL — `grep -q` закрывает пайп раньше, `nm` ловит SIGPIPE; использовать `grep -c`.
- **Пиннинг сервера**: keyHash обязателен в API, проверка подписи leaf закреплённым CA, chain из SMP-hello обязан совпадать с TLS-цепочкой, session_id == **собственный** TLS Finished (`ssl.finished()`, не `peer_finished()`).
- **Негативные тесты обязательны**: «пиннинг работает» без reject-сценариев (self-signed с CN хоста, чужой leaf + настоящий CA, неверный keyHash, пустой pinning, несовпадение цепочек, несовпадение Finished) — заявление, а не факт.
- **Статусы в отчётах** — только `закрыто` / `частично` / `не начато`. Формулировки «100%», «broken: нет», «крипто/транспорт 100%» — ложь, которую аудитор находил сразу.
- **Документы проекта не evidence** — только код + тест + воспроизводимый прогон.

## Очереди (H5) — уникальные ключи и шифрованное хранилище

Ключ очереди = индекс `m/0'/0'/{i}'` (отправитель) и `m/0'/1'/{i}'` (получатель), где `{i}'` — **уникальный** счётчик, а не индекс сервера: иначе две очереди к одному контакту на разных серверах получают один ключ и E2E-дешифровка ломается. Реквизиты очереди (адреса, ключи, nonce) хранятся шифрованно (AES-256-GCM) в `protocols/queue_store.rs`; при закрытии чата на сервере выполняется `DEL`. Раньше ключ выводился из адреса сервера — это H5-класса баг, пойманный аудитом.

## Прокси-рантайм и kill-switch (Этап 4.3)

- **Локальный SOCKS5 — чистый std** в `rustcore/src/proxy_runtime.rs` (`ProxyRuntime`): thread-per-connection, no-auth handshake, только CONNECT, bidirectional pipe до цели. std-only — tokio на Android тянет лишнее, не добавлять. Kill-switch: `allow: Arc<AtomicBool>`; false → SOCKS5 reply `0x02` (connection not allowed), route_decision = block.
- Порт выделять через `control::port_alloc_acquire(lock_path, start, end)` (flock + lock-файл вида `nexx_ports.lock` в data_dir), при stop — `port_alloc_release`.
- **libv2ray vendored в репо:** `app/libs/libv2ray.aar` (из форка simplex), `build-android.sh`
  экстрактит из него `libgojni.so` под каждый ABI в `jniLibs/` и `geoip.dat`/`geosite.dat` в
  `assets/` (маркер в выводе: `OK: libv2ray vendored (libgojni.so x3 ABI + geoip/geosite в assets)`).
  Xray-мост собран — см. раздел «Xray/libv2ray мост» ниже. До вендоринга aar мост был
  невозможен (модуль `app/` без Kotlin-источников, приложение чисто Rust).
- UI: `Tab::Proxy` в `app-rust/src/ui.rs`; kill-switch по умолчанию ВКЛ; `proxy_up = proxy_active || runtime.port().is_some()`; кнопка «Подключиться» в чат сначала проверяет `route_allowed()` и при block отказывается — прямого трафика нет.

## Встроенный Tor (arti, in-process) и свои onion-ноды

Цель владельца: собственное «облако нод» в Tor (hidden services с SMP+XFTP поверх родного simplex в докере, см. `~/Projects/ParanoidX-Node/docker/`), клиент NeXX коннектится к ним напрямую без Orbot — Tor встроен в процесс через arti.

- **Модуль `rustcore/src/tor_transport.rs`:** `ensure_tor(state_dir)` поднимает `TorClient::create_bootstrapped` + локальный SOCKS5 (no-auth) на `127.0.0.1:<random>` внутри процесса; `dial(host, port, state_dir)` (sync) и `dial_async(...)` (tokio) — если `host.ends_with(".onion")` → через arti `TorClient::connect`, иначе прямой TCP с таймаутом 15 с. `default_state_dir()` = `$NEXX_ARTI_DIR` или `<temp>/nexx-arti` (state/cache arti — кэш консенсуса ускоряет повторный старт).
- **Точки подключения транспорта:** оба dial-пути `smp_client.rs` (`connect_with_ca`, `connect_openssl_with_ca`) и tokio-dial в `xftp_file.rs` ходят через `tor_transport::dial`/`dial_async` — .onion релей SMP/XFTP работает без внешнего демона.
- **Питфолы arti-client 0.48 (заплачено компиляцией):** `TorClient` — generic `TorClient<R: Runtime>`, конкретный тип `TorClient<tor_rtcompat::PreferredRuntime>` (НЕ `TokioRuntime`, НЕ `TorClientKind`); dep: `arti-client = { version = "0.48", default-features = false, features = ["tokio", "rustls"] }` + `tor-rtcompat = { version = "0.48", features = ["tokio"] }`. `TorClientConfigBuilder::from_directories(state, cache).build()` возвращает `Result` (map_err!). `create_bootstrapped` УЖЕ возвращает `Arc<TorClient>` — не оборачивать второй раз в `Arc::new`. `Box<dyn AsyncRead + AsyncWrite>` — запрещено (E0225, только auto-traits в trait object) — для mixed upstream (arti DataStream vs TcpStream) делать enum с ручными impl AsyncRead/AsyncWrite через match. `connect((host, port))` → `DataStream`.
- **arti под Android-NDK — ОБЯЗАТЕЛЕН feature `static-sqlite`:** arti тянет tor-dirmgr → rusqlite, и без bundled линкер ищет системный `-lsqlite3`, которого в NDK нет (`ld.lld: unable to find library -lsqlite3`). Правильные зависимости: `arti-client = { version = "0.48", default-features = false, features = ["tokio", "rustls", "static-sqlite"] }` — sqlite тогда собирается из исходников (cc) и линкуется статически.
- **arti/tor-rtcompat — ТОЛЬКО в общем `[dependencies]` rustcore.** Разнесение в `[target.'cfg(not(target_os = "android"))'.dependencies]` ломает Android-сборку: крейт не резолвится на таргете (`unresolved import arti_client`), при этом хост-сборка зелёная — ошибка видна только в `build-android.sh`.
- **После замены dial на tor_transport резолвы в smp_client стали мёртвыми:** `to_socket_addrs` остался как unused `addr`/`raddr` — удалять в том же коммите, иначе clippy > 0. Для `.onion` резолв не нужен вообще (arti ходит по имени; для IP/host резолв делает сам `tor_transport::dial`).
- **Свой релей в UI — ЗАКРЫТО (D5):** в ComboBox выбора релея добавлен пункт «Свой релей (.onion / IP)…»: поля `custom_host`/`custom_port` + multiline `custom_ca_pem` в AppState. keyHash пинится АВТОМАТИЧЕСКИ из последнего сертификата введённого CA PEM (см. `connect_openssl_with_ca`), отдельное поле keyHash не нужно. `chat_worker` принимает `relays: Vec<(String, u16, String)>` (ca_pem — String, не `&'static str`) — публичный релей отдаёт `servers.rs`, свой — строка из UI. Для `.onion` dial идёт через `tor_transport` автоматически.
- **Питфол рефакторинга chat_worker на Vec релеев:** внутренний цикл переписан целиком — старые одиночные `client.take_pending()`/`recv_transmissions()`/`ack()` заменены на циклы по `&mut clients`; дедуп входящих по `seen_msg: HashSet<Vec<u8>>` (msg_id); у `SmpClient` НЕТ метода `is_closed()` — не ссылаться на него в условиях reconnect.
- **Multi-path «туман» — РЕАЛИЗОВАНО:** (a) Tor multi-circuit: `tor_transport` поднимает 3 `isolated_client()` от одного bootstrapped клиента, локальный SOCKS5 раздаёт соединения round-robin (`AtomicUsize`) по пулу — каждое новое соединение своим circuit'ом. Пул клиентов держится в `TorState._clients` (drop = закрытие Tor). Питфол: `clients` move'ается в `tokio::spawn` — клонировать (`clients2 = clients.clone()`) и вернуть оригинал в TorState, иначе E0382. (b) SMP fan-out: `chat_worker` принимает `relays: Vec<(host, port, ca_pem)>` — одна очередь с ОДНИМИ ключами создаётся на КАЖДОМ релее (NEW на всех, первый успешный ids — канон), SUB/SEND/DEL на всех, poll всех релеев, входящие дедупятся по `msg_id` через `HashSet` (fan-out дубли ACK'аются на всех). UI: основной релей из ComboBox + `custom_host/custom_port/custom_ca_pem` добавляется вторым релеем если заполнен и отличается.
- **Benchmark маршрутов (план, D4):** per-outbound latency (TCP+TLS handshake) + throughput (FGET маленького chunk'а), рейтинг, route_decision выбирает лучший с fallback. До реализации route_decision = только allow/block.

## Аудит: правила закрытия находок (применено 2026-11, все закрыты)

- **S3:** сид в UI/воркерах — только `zeroize::Zeroizing<Vec<u8>>`, hex-строка лишь для отображения; клоны в воркеры — `seed.clone()` в Zeroizing, не `to_vec()` в открытом виде.
- **N1:** `seed_store_get` возвращает `Option<Zeroizing<Vec<u8>>>`; в тестах сравнивать через `.map(|z| z.to_vec())`, не `as_deref()` на Option<Zeroizing>.
- **N2:** idle-reaper сессий в `jni_smp.rs`: `last_used: AtomicU64` в Session, поток раз в 300 с удаляет сессии простаивающие > 1800 с; reaper стартует один раз (std::sync::Once) при первом smpConnect.
- **N3:** `v2ray_bridge::stop` НЕ делает `dlclose` — libgojni резидентна, повторный start без dlclose безопасен.
- **N6:** threat model kill-switch задокументирован в шапке `proxy_runtime.rs` (прокси поднят = allow, без него прямой трафик блокируется reply 0x02).
- **Внутренний аудит по запросу владельца:** файл `АУДИТ-ВНУТРЕННИЙ-<дата>.md`: таблица находок broken/dead/unbuilt + идеи с приоритетом. Известный открытый долг: `app/libs/libv2ray.aar` (60 МБ) всё ещё в git — pack 61.5 МБ, вычистить по правилу M5.
- Подписки: ввод без `://`/`[Interface]`/`{` — это base64-подписка: `base64url_decode` → `base64_decode` → построчно `parse_proxy_config`. **`crypto::base64_decode` возвращает `Result<Vec<u8>, String>`** — цепочка `.or_else(|_| …).map_err(|_| …)?`; `.ok_or` на `Result` не существует (E0599).
- JSON-ответы `parse_proxy_config`/`health_check_*` парсить через `serde_json` — в `app-rust/Cargo.toml` обязателен `serde_json = "1"` (иначе E0433 в ui.rs).
- `data_dir()` — приватная fn в `app-rust/src/ui.rs`; вызывать из ui.rs напрямую, не `crate::data_dir()`.
- **Долгая release-сборка rustcore** (`cargo test --release --lib` после правки lib) таймаутит foreground за 300–420 с — запускать `terminal(background=true, notify=true)` и читать результат когда придёт отдельным сообщением; не ретраить в foreground.
- Тесты `proxy_runtime`: echo-roundtrip через SOCKS5 при allow, kill-switch возвращает reply `0x02`, `route_allowed()` отражает флаг allow.
- **Питфол bidirectional pipe в SOCKS5/ретрансляторе:** две нити копирования обязаны идти в ПРОТИВОПОЛОЖНЫЕ стороны (нить: цель→клиент, основная: клиент→цель). Обе нити в одну сторону = ответ никогда не возвращается, клиентский read_exact висит без таймаута навсегда (поймано зависшим тестом). Регрессионный тест с echo-сервером обязателен.
- **clippy в тестовых echo-серверах:** `for s in l.incoming() { if let Ok(mut s) = s { … } }` → `for mut s in l.incoming().flatten() { … }` (иначе warning).

## Xray/libv2ray мост через dlopen (`app-rust/src/v2ray_bridge.rs`)

Приложение — чистый Rust (NativeActivity, `hasCode=false`), Java-слоя нет, поэтому мост к
gomobile-ядру идёт напрямую: `dlopen("libgojni.so")` + `dlsym` по именам
`Java_libv2ray_Libv2ray_initCoreEnv`, `Java_libv2ray_Libv2ray_newCoreController`,
`Java_libv2ray_CoreController_startLoop`, `Java_libv2ray_CoreController_stopLoop`.
Питфолы, за которые уже заплачено:
- **usize → fn pointer только через `std::mem::transmute`** — прямой `as`-каст `usize as fn(...)` = E0605.
- **JavaVM и AssetManager не Clone и не Send/Sync** — в статиках хранить raw-указатель (usize) в
  `SendSync`-обёртке (`unsafe impl Send/Sync`), конструировать на месте: `jni::JavaVM::from_raw(ptr)`,
  `ndk::asset::AssetManager::from_ptr(NonNull::new_unchecked(ptr))` (NonZero<*mut> для указателей
  не нужен — `ZeroablePrimitive` для raw pointer не реализован, E0277). Из `AndroidApp` брать
  `vm_as_ptr()` и `asset_manager().ptr().as_ptr()` — метода `vm()` в android-activity 0.6.1 нет.
- **JString → `as_raw() as *mut c_void`**, не `as_ptr()` (E0599). `AssetManager::open` принимает
  `&CStr` (`CString::new(name).as_c_str()`), ассет читается через `asset.buffer()`, а не
  `open_file().read_to_end()` (E0599). Тип — `android_activity::ndk_sys::AAssetManager`
  (`ndk::asset::ffi` не существует, E0433).
- **Сигнатуры gomobile-экспортов (с jclass вторым аргументом):** `initCoreEnv(env, cls, jstring assetPath, jstring deviceID)`,
  `newCoreController(env, cls, jobject handler) -> jobject`,
  `startLoop(env, cls, jobject ctrl, jstring configJson, jint fd)`, `stopLoop(env, cls, jobject ctrl)`.
  Неверное число параметров в типе fn = E0061.
- **app-rust host-тесты не гонять:** `cargo test` на хосте падает на `ndk-sys` (compile_error! вне
  Android) — верификация только `./build-android.sh` (все 3 ABI, маркеры `OK:` + число JNI-экспортов).
- **Merged-конфиг Xray:** inbound SOCKS5 `127.0.0.1:<port proxy_runtime>` + outbound из выбранного
  proxy-узла (`protocol` + `settings` из его `config_json`, `tag="proxy"`) — `v2ray_bridge::socks_config(port, user_cfg)`;
  ассеты `geoip.dat`/`geosite.dat`/`geoip-only-cn-private.dat` распаковываются `extract_assets()`
  в `<data_dir>/v2ray_assets` (Xray читает их с диска). Кнопка «▶ Xray-ядро» — в `Tab::Proxy` (`ui.rs`).
- **Этап 2.2 1-1 contact link (закрыто, CONTACT LINK SMOKE OK):** библиотека `rustcore/src/protocols/contact_link.rs` — `PeerLink` (NEW+SUB, `invite_uri`, `accept_invite`, `install_peer`, `send_chat`/`poll_chat`, `recv_raw`/`parse_incoming_raw` + `extract_snd_pub` из envelope по SPKI-префиксу X25519). Живой прогон — `NEXX_TLS=openssl cargo run --release --bin contact_link_smoke` (Alice↔Bob: инвайт → connReq-обмен → чат в обе стороны через smp6). UI: `link_worker` в `app-rust/src/ui.rs` + секция «🔗 1-1 линк» в Chats (свой инвайт, приём инвайта, handshake, чат с peer).
  - **Питфол install_peer:** он перезаписывает ОБА e2e-поля — `send_e2e = own_eph × peer_rcv_dh` и `recv_e2e = own_dh × peer_eph`. Передавать надо эфемерный pub СОБЕСЕДНИКА (из первого входящего сообщения, `extract_snd_pub`), а не свой — иначе recv_e2e = dh × свой же eph и входящие не дешифруются (поймано в contact_link_smoke: bob не получал сообщения alice).
  - **Паттерн «библиотека + smoke-бин»:** логику линка держать в `protocols/contact_link.rs`, а `src/bin/*_smoke.rs` только вызывает её API (`recv_raw`), не дублирует парсинг — дубль расходится и падает на первом прогоне.
  - `X25519Public::from` принимает `[u8; 32]` ПО ЗНАЧЕНИЮ, не `&[u8; 32]` (E0277) — `X25519Public::from(*arr)`.
  - clippy: кортеж `(Vec<u8>, [u8;32], Vec<u8>)` в сигнатуре — завести `pub type RawMsg = …` (warning very-complex-type).
- **Flaky-тест правило:** одиночный FAILED под параллельным `cargo test --release --lib` — сначала
  2–3 чистых перепрогона, потом дебаг (route_allowed_reflects_kill_switch: 1 red run → 3× green).
  Clippy-warnings из залипшего кэша исчезают после `touch src/lib.rs`.

## Группы (Этап 4.1)

- **Шифрованный стор групп** — `rustcore/src/protocols/group_store.rs`: тот же паттерн, что contact/message store (AES-256-GCM, ключ `derive_label(seed, "nexx/group-store/v1")`, атомарная запись tmp+rename, тесты roundtrip/шифрование-на-диске/чужой-сид). Запись `GroupRecord { id, name, creator_pub, members, created_at }`, member = `{ contact_id, host, port, snd_id(hex), dh_pub(hex x25519) }`; id = `hex(SHA-256(creator_pub||name||created_at)[:8])`.
- **Валидация группы:** пустой `members` ДОПУСТИМ (группа создаётся до QADD member'ов); непустые записи валидируются (hex, порт, дубли contact_id). Не запрещать пустой список — UI создаёт группу раньше, чем в неё добавлены контакты.
- **Фрейм группового сообщения** — `GroupMsg { v: "nexx/group/v1", group_id, from_contact, ts, body_b64 }` (JSON, body в base64url), `encode_group_msg`/`decode_group_msg` с валидацией тега версии. Per-member seal: `seal_for_member(member_dh_pub, plain)` / `open_for_member(member_dh_secret, eph_pub, sealed)` — crypto_box с эфемерным x25519.
- **Fan-out на wire = обычный SMP SEND в очередь member'а с per-member E2E.** Слои SEND: `send_message(snd_id, dh_secret, …)` — `dh_secret` это E2E-ключ (eph отправителя × dh_pub получателя очереди); **серверный слой добавляет сам сервер при доставке** — на приёме `decrypt_rcv_msg(rcv_dh × srv_dh_x509_очереди)` снимает его, затем `decrypt_client_msg(e2e)` снимает E2E. Не пытайся оборачивать оба слоя самому в send_message.
- **Питфол двойного шифрования:** если делаешь inner seal (seal_for_member) И SMP E2E в одном сообщении — эфемерный ключ обязан быть ОДИН (иначе получатель не знает, somehow связанный ключ, и open падает). Проще: один слой — group msg идёт телом SMP-конверта, seal_for_member — только для будущих onion-слоёв.
- **Live-прогон групп:** `NEXX_TLS=openssl cargo run --release --bin group_smoke` — два member'а (A создатель, B) на smp6: NEW×2, SUB у B, группа в store A, fan-out в очередь B, B принимает (оба слоя), decode group msg, ACK, DEL×2 → `GROUP INTEROP OK`. Пока запускается отдельно, не входит в `interop-all.sh`.
- UI: `Tab::Groups` в `app-rust/src/ui.rs` — список из group_store + создание группы (id от creator_pub).

## Ошибки, которые уже сделаны (не повторять)

- `hosts.remove(0)` в `connreq.rs` → паника на пустом списке; правильно `hosts.get(0).ok_or(...)`.
- Паники через FFI убивают процесс: каждый JNI-экспорт обёрнут в `catch_unwind` (макрос `ffi_guard!`), локи poison-безопасны.
- `Box<dyn TlsIo>` обязан форвардить новые default-методы трейта (иначе `set_read_timeout` молча проглатывается и poll виснет на 60 с вместо 300 мс).
- `Crypto_box` для сообщений: ключ = `HSalsa20(DH, 0^16)`, формат `tag(16)||ct`; для XFTP-пакетов — raw secretbox и `ct||tail-tag` при расшифровке.
- Приватный заголовок клиентского сообщения добавляет **вызывающий** (`'_'` или `'K' + short key`), сама функция шифрования его не добавляет.
- **JNI не должен принимать ключи строкой из UI: ключи приходят из keytree, хардкод ed25519/x25519 в `smpConnect` — критичный регресс.
- **JNI-хардленинг (закрыто, не откатывать):** параметры крипто-функций (iterations/dkLen для PBKDF2, число байт для randomHex, размер данных для AES-GCM) НЕ принимаются из Kotlin — только фиксированные константы в ядре с clamp (M8: MAX_INPUT_CHARS 4M, randomHex ≤ 4096 байт, AES-GCM hex-вход ≤ 32M); сид не ходит строкой через JNI на каждый вызов — `seedImport(seedHex)→handle`, работа по handle (`keyDeriveLabelByHandle`/`keyWalletByHandle`/`keyFleetPlanByHandle`), `seedRelease(handle)` затирает (Zeroizing), старые seedHex-функции из публичного JNI удалены (H7); `get_str` возвращает `Result` — ошибка JNI уходит JSON-ошибкой, не silent empty (M11); один `hex_decode` (`crypto::hex_decode`), дубли удалены.
- **KDF-хеш сид-фразы — только с персональной солью (M7):** `bip39::hash_seed_phrase(words, salt)` = PBKDF2-HMAC-SHA256(600 000 итераций, `nexx:seed-hash:v1:` + salt). Голый SHA-256 по фразе — rainbow-table уязвимость; соль генерируется на устройство и хранится рядом с хешем. Без вызовов старую сигнатуру (без соли) не оставлять.
- **Domain separation производных ключей (M9):** `keytree::subseed(seed, domain)` = HMAC-SHA256(seed, `nexx-subseed-v1:{domain}`); `plan_fleet` целиком живёт в домене `"fleet"`, для fleet/proxy — `derive_label_domain(seed, domain, label)`. Wallet/fleet/proxy от одного мастер-сида обязаны давать независимые ключи (тест `m9_domain_subseeds_are_independent`) — компрометация одного домена не тянет остальные.
- **BIP-32 разбор пути — без переполнения u32 (M10):** в `parse_path` hardened-индекс только через `n.checked_add(0x8000_0000)?` — прямое `n + 0x8000_0000` при n ≥ 2^31 в release молча оборачивается и даёт чужой индекс. Сегменты — только ASCII-цифры: `u32::parse` принимает `"+5"`, поэтому валидировать `num.bytes().all(|b| b.is_ascii_digit())` до парсинга.
- **Бинарники в истории git вычищать (M5):** `git filter-repo` на non-fresh clone падает на sanity-промпте (EOFError) — вместо него: сначала `git stash -u` (filter-branch отказывается при uncommitted changes), затем `git filter-branch --force --index-filter 'git rm -r --cached --ignore-unmatch app/src/main/jniLibs "*.so" "*.aar"' --prune-empty --tag-name-filter cat -- --all`, удалить backup-рефы (`git for-each-ref --format='%(refname)' refs/original` → `git update-ref -d`), `git reflog expire --expire=now --all && git gc --prune=now --aggressive`, затем force-push. Приёмка: `git log --all --oneline -- '*.so' '*.aar' | wc -l` == 0 и pack реально уменьшился (`git count-objects -v`). В `.gitignore` — `*.so`, `*.aar`, `jniLibs/`, чтобы артефакты не вернулись; собирает их только `build-android.sh`.
- **Мелкие clippy-правила, чтобы не возвращались:** `hosts.first().cloned().ok_or(...)` вместо `hosts.get(0)`; `.map_err(rustls::Error::General)` вместо `.map_err(|e| rustls::Error::General(e))`.
- `cargo test` нельзя прогонять через фильтр `grep` и считать по выводу: сначала чистый прогон с exit_code, потом сводка. То же для `build-android.sh`: пайп через `grep` маскирует настоящий exit_code — смотри явные маркеры `OK:`/`FAIL` в выводе.
- **app-rust проверяется ТОЛЬКО через `./build-android.sh`** — голый `cargo check --target aarch64-linux-android` без NDK-окружения падает на build scripts `ring`/`openssl-sys`; env ставит сам скрипт.
- **Диск под cargo-кэшами переполняется (заплачено "No space left on device" при git commit):** общий `CARGO_TARGET_DIR=/home/thomas/build/cache/cargo-target` раздувается до десятков ГБ (arti добавил ~10 ГБ зависимостей), `app-rust/target` — ещё 5 ГБ. При нехватке места: `cargo clean` в app-rust, `rm -rf $CARGO_TARGET_DIR/debug`, `cargo clean -p <crate>` — и только потом коммит. Не игнорировать — git пишет loose objects на тот же диск.
- **cargo-процессы — строго последовательно.** Два параллельных cargo на одном `CARGO_TARGET_DIR` (у `rustcore` это общий `$HOME/build/cache/cargo-target`; `app-rust` переопределяет на свой `app-rust/target/`) ждут lock часами без единой строки вывода. Если фоновый `cargo test/build` висит >10 минут с пустым выводом — это lock-wait: убить и запустить последовательно. Не запускать сборку app-rust параллельно с тестами rustcore.
- **process_manage НЕ опрашивать в цикле:** у `terminal(background=true, notify=true)` результат приходит
  САМ отдельным сообщением при завершении (one-shot), а `wait/poll` с истёкшим окном возвращает
  «still running» и сжигает ход. Запустил фон — делаешь другую работу или заканчиваешь ход;
  результат придёт уведомлением. `poll` — только один раз для статуса, не для ожидания.
- **pkill по паттерну не должен совпадать с собственной командой шелла:** `pkill -f "cargo test"` убивает и текущий bash (в его строке команды тот же паттерн → SIGTERM себе). Паттерн со скобкой: `pkill -f "cargo [t]est"` — регэксп тогда не матчит сам себя.
- **key_hash/отпечаток для пиннинга ВЫЧИСЛЯЙ из файла цепочки, не из памяти или конспекта:**
  цепочку режь на сертификаты (`awk '/BEGIN CERT/{n++} {print > ("c"n".pem")}'`), затем для КОРНЕВОГО
  (последнего, `CN=SMP server CA`) — `openssl x509 -in cN.pem -outform DER | sha256sum`.
  Хеш «из головы» выглядит правдоподобно и тихо ломает пиннинг — сверь с `Fingerprint:` сервера.
- **Индексация статического slice структур — брать ссылку:** `let s = &SERVERS[i]`, не `let s = SERVERS[i]`
  (E0508: cannot move out of non-Copy slice).
- **arti/Tor: dial .onion только через `tor_transport`** — прямой `TcpStream::connect` на .onion никогда не сработает ( неразрешимое имя); хардкод state_dir в обход `default_state_dir()` ломает Android (temp-dir ок, app-data dir передавать параметром).
- **Move vs макросы (E0382):** `format!`/`println!` берут аргументы по ссылке, но если значение уже
  перемещено ранее (`link_peer = p` до `format!("…{p}")`) — «borrow of moved value». Порядок: сначала все
  использования в макросах, потом move/присваивание; либо клонируй, если нужны оба.

## Build & test (порядок)
```bash
export PATH="$HOME/build/bin:$PATH"
cd ~/Projects/NeXX/rustcore
cargo test --release --lib             # юнит-тесты: 105 passed (KAT crypto_box, M7/M9/M10, seed-handles, poll-timeout регрессия, contact/message/group stores, proxy_runtime SOCKS5+kill-switch+upstream-цепочка, contact_link + xftp_file + agent_cmds roundtrip; негативные C1 — tests/audit_c1_pinning.rs)
cargo clippy --release --all-targets   # 0 warnings (lib строгий; probe-бины допускают #![allow(dead_code)] в начале файла)
cargo build --release --bin smp_smoke    # transport: connect -> PING -> NEW -> SEND -> GET -> ACK
cargo build --release --bin xftp_smoke   # XFTP v4 64KB roundtrip против публичного релея
cargo build --release --bin xftp_chunk   # XFTP chunked >64KB: 256KB = 4 chunk'а, FNEW/FPUT/FGET per chunk, whole-file SHA-512
cargo build --release --bin agent_smoke  # agent-level: все 8 AMsgType поверх SMP, дешифровка, ACK, DEL
cd ~/Projects/NeXX && gradle :app:assembleDebug   # wrapper в корне отсутствует — системный gradle из ~/build/bin
```
- **CI для аудиторов:** `.github/workflows/ci.yml` — job `test` (build + `cargo test --release` + clippy) и job `interop` (`interop-all.sh` против живых релеев) на push/PR.
Живой эталон для хары — контейнер `smp-ref` (`smp-server` v7.0.1.0, TLS 8443→443, UDP 5223),
исходники эталона — `~/xftp-research/simplexmq` (checkout = tag `v7.0.1`); при расхождении
спеки и кода выигрывает реализация.

## Live-прогоны против публичной сети SimpleX (все INTEROP OK)

Запуск из `~/Projects/NeXX/rustcore` (бинарники в `$HOME/build/cache/cargo-target/release/`):
```bash
CA=$PWD/assets/smp6-5223-chain.pem   # цепочка CA В РЕПО (scratch чистится за 24ч — из него брать НЕЛЬЗЯ)
NEXX_TLS=openssl …/smp_smoke   smp6.simplex.im:5223 "msg" $CA   # SMP v20 transport: PING→NEW→SEND→MSG→ACK→DEL
NEXX_TLS=openssl …/xftp_smoke  xftp1.simplex.im:443             # XFTP v4: PING→FNEW→SIDS→FPUT→FGET→FDEL (64KB roundtrip)
NEXX_TLS=openssl …/agent_smoke smp6.simplex.im:5223 $CA         # agent-level: 8 типов AMsgType roundtrip, ACK, DEL
NEXX_TLS=openssl …/smp_cmds    smp6.simplex.im:5223 $CA         # команды очередей: NEW→SEND→GET→ACK→SKEY→SEND(signed)→GET→SUB(q2)→OFF→DEL (CMDS INTEROP OK)
NEXX_TLS=openssl …/agent_rotate smp6.simplex.im:5223 $CA        # ротация очередей: NEW q1+q2, QADD/QUSE, A_MSG на q2, ACK, DEL (ROTATE INTEROP OK)
NEXX_TLS=openssl …/chat_flow   smp6.simplex.im:5223            # поток UI-чата: ключи из keytree, NEW→SUB→SEND→recv(дешифрован)→ACK→DEL (CHAT UI FLOW OK)
NEXX_TLS=openssl …/invite_flow  smp6.simplex.im:5223            # инвайт-флоу: URI → connReq → accept → чат в обе стороны (INVITE FLOW OK)
NEXX_TLS=openssl …/contact_link_smoke smp6.simplex.im:5223      # PeerLink API: инвайт → handshake → 1-1 чат в обе стороны (CONTACT LINK SMOKE OK)
NEXX_TLS=openssl …/xftp_chunk  xftp1.simplex.im:443             # XFTP chunked >64KB: 256KB = 4×64KB chunk'а, per-chunk FNEW/FPUT/FGET, whole-file SHA-512 (XFTP CHUNKED INTEROP OK)
NEXX_TLS=openssl …/xftp_file_smoke xftp1.simplex.im:443         # XFTP file API (библиотека xftp_file.rs): upload 262KB → 4 chunk → link nexx://file#/… → download → SHA-512 match → FDEL (XFTP FILE SMOKE OK)
NEXX_TLS=openssl …/xftp_big_smoke  xftp1.simplex.im:443         # XFTP файл 8MB: 129 chunk'ей по 64KB, upload→link roundtrip→download (SHA-256 match)→FDEL — лимита 4MB у публичного релея НЕТ (XFTP BIG 8MB SMOKE OK)
NEXX_TLS=openssl …/group_smoke smp6.simplex.im:5223            # группы: 2 member'а, fan-out per-member E2E в очередь B, приём/дешифровка/ACK/DEL (GROUP INTEROP OK) — отдельно от interop-all.sh
```
- **Один скрипт для всех живых прогонов:** `bash rustcore/scripts/interop-all.sh smp6.simplex.im:5223` —
  одной командой прогоняет все interop-бинарники и печатает PASS/FAIL по каждому — **13 прогонов**
  (SMP vs smp6: chat_flow, agent_smoke, agent_rotate, smp_cmds, invite_flow, contact_link_smoke,
  agent_rotate_lib_smoke, group_smoke; XFTP vs xftp1: xftp_smoke, xftp_chunk, xftp_file_smoke,
  xftp_big_smoke; + unit). Запускать после любого изменения протокольного слоя перед коммитом.
  - **При добавлении нового smoke-бина в скрипт — добавлять в ОБА места:** строку
    `cargo build --release --bin <имя> …` и строку `run`/запуск с `grep -q "<маркер OK>"`;
    маркер брать из финальной строки вывода бина (`=== X … SMOKE OK ===`).
  - **Таймауты прогонов:** обёртка `run()` даёт 180 с — для тяжёлых (xftp_big_smoke: 8MB = 129 chunk'ей
    × upload+download+FDEL уходит за 180 с в общем прогоне, хотя отдельно проходит) — свой
    `timeout 420 "$BIN/<имя>" … | tee` + `grep -q` по сохранённому выводу, НЕ дублировать прогон дважды.
- **Регрессионный тест неблокирующего poll** живёт юнит-тестом `poll_timeout_returns_fast_not_60s` в
  `rustcore/src/protocols/smp_client.rs` (мок `TlsIo` возвращает WouldBlock; assert что poll вернул Err
  с таймаутом И что elapsed < 2 с — замер времени обязателен, «просто вернулось» эту регрессию не ловит).
  Плюс host-прогон в `rustcore/src/bin/chat_flow.rs` (poll с read-timeout 200 мс возвращается ~за 200 мс).
- **Этап 2 — инвайт-ссылки и 1-1 контакт (реализовано, INVITE FLOW OK против публичного релея):**
  модуль `rustcore/src/protocols/connreq.rs` — `connReqData` по полям spec (agentVersionRange, smpQueueUris
  = host/port/keyHash/senderId/dh-x509/queueMode, clientData), URI `nexx://link#/<base64url(connReqData)>`;
  поток — `rustcore/src/bin/invite_flow.rs`: инвайтер NEW+SUB и раздаёт URI, принявший парсит URI, делает
  свой NEW+SUB и шлёт свой connReq в очередь инвайтера (agent-тело `'C' + connReqData`), инвайтер отвечает
  accept в очередь принявшего — чат в обе стороны. Полная подписанная ссылка (Ed25519 fixedData + X448/sntrup761
  ratchet) — следующий этап, пока transport NeXX-to-NeXX.
- **XFTP chunk-стратегия >64KB (протокол, не eigenen код):** по спеке simplexmq один data packet — фиксированного размера (64KB/256KB/1MB/4MB, padded). Большой файл режется на chunk'и фиксированного размера, **каждый chunk — отдельный FNEW/FPUT со своими snd/rcv ключами** (не один FNEW на файл), скачивание — FGET на каждый chunk, сборка по file description (per-chunk digest + SHA-512 всего файла). Padding последнего chunk — до полного размера пакета нулями. Per-chunk nonce = fileNonce с последними 8 байтами = big-endian индекс chunk'а (детерминированно, не хранить в дескрипторе). Реализация+live-прогон: `rustcore/src/bin/xftp_chunk.rs` (256KB = 4×64KB, `XFTP CHUNKED INTEROP OK` vs xftp1.simplex.im:443).
- **Шифрованные локальные сторы (queue/contact/message):** единый паттерн — AES-256-GCM файл, ключ = `derive_label(seed, "nexx/<store>-store/v1")` (M9 domain separation), запись **атомарно**: сначала во временный файл (`path.with_extension("tmp")`), потом `rename` — падение посередине не убивает хранилище. Обязательные тесты: roundtrip+персистентность после переоткрытия, на диске нет открытого текста (`String::from_utf8_lossy` не содержит имён/хостов), чужой сид падает на расшифровке. В записях — только публичные id/метаданные, никаких приватных ключей. См. `protocols/queue_store.rs`, `contact_store.rs`, `message_store.rs` (message_store ещё режет историю до MAX_MESSAGES, храня хвост).
- **Питфол юнит-тестов:** `String::from_utf8_lossy(&std::fs::read(&p).unwrap())` — E0716 (temporary dropped); сначала `let bytes = std::fs::read(&p).unwrap();`, потом lossy от ссылки.
- **clippy-чистка bins:** механические варнинги в probe-бинарниках сначала `cargo clippy --fix --allow-dirty --release --all-targets`, остатки dead_code в smoke-бинах — `#![allow(dead_code)]` первой строкой файла (работает и поверх `//!` док-комментариев); lib держать строго 0 warnings.
- **Этап 2.3 персистентность (закрыто на уровне ядра):** `contact_store.rs` (контакты) + `message_store.rs` (история чатов) + `queue_store.rs` (очереди) — все шифрованные AES-256-GCM файлы по паттерну выше. **Этап 2.2 (UI контактов) закрыт:** `Tab::Contacts` в `app-rust/src/ui.rs` — список из contact_store, добавление по `nexx://link#/` URI через `connreq::decode_invite_uri`, id = hex(SHA-256(peer_pub)[:8]).
- **Этап 1 закалка (закрыто):** CI `.github/workflows/ci.yml` (test: build+test+clippy; interop: живые релеи), регрессия poll `poll_timeout_returns_fast_not_60s`, `interop-all.sh` 8/8 PASS одной командой.
- **Этап 3.1 XFTP chunked (закрыто):** см. правило про chunk-стратегию выше и `xftp_chunk.rs`.
- **Этап 3.2 XFTP file API + UI «📎 Файлы» (закрыто):** см. выше. Дополнения UI: **превью картинок** — после `FileEvent::Saved` для png/jpg/jpeg/webp/gif/bmp читать файл и `ui.ctx().load_texture(name, ColorImage::from_rgba_unmultiplied(..), TextureOptions::LINEAR)` (зависимость `image = { version = "0.25", default-features = false, features = ["png","jpeg","webp","gif","bmp"] }` в app-rust); **drag&drop** — `ui.input(|i| i.raw.dropped_files.clone())`, при наличии `path` — автозаполнить `file_path` и сразу `FileCmd::Upload`. **История 1-1 линка:** входящие/исходящие сообщения peer пишутся в `MessageStore` методом `push(ChatMessage { contact_id: link_peer, outgoing, body, ts })` (метода `append` нет — E0425), contact_id = link_peer.
- **Зависимости, нужные и хост-ядру и Android (tokio/h2/http/bytes для XFTP-клиента), — только в общем `[dependencies]` Cargo.toml.** Разнесение по `cfg(target_os)` (типа `cfg(not(target_os = "android"))`) ломает Android-сборку: крейт не находится на таргете, ошибка проявляется только в `build-android.sh`, хост-сборка при этом зелёная.
- **Этап 4.1 группы (ядро + UI, закрыто):** см. раздел «Группы (Этап 4.1)» выше — group_store + group_msg + fan-out, GROUP INTEROP OK vs smp6. **UI группового чата (Этап 4.2, закрыто):** `groups_ui` в `app-rust/src/ui.rs` — двухпанельный вид: слева список групп + создание (`GroupStore::open` → `upsert(GroupRecord)`), справа чат выбранной группы (история-пузыри из `MessageStore::history(&group_id)`, ввод снизу → fan-out `send_group_msg` на всех member'ов, участники + добавление из контактов через ComboBox).
- **Borrow из временного в замыкании (E0515):** `MessageStore::open(..).map(|st| st.history(&gid))` возвращает заём из `st` — E0515. Лечить внутри замыкания: `.map(|st| st.history(&gid).into_iter().cloned().collect())` с явным типом `Vec<ChatMessage>`; то же для `GroupStore::groups()` → `.to_vec()` до drop, иначе «cannot return value referencing function parameter». При upsert в стор перед чтением списка — сначала `let n = st.groups().len(); drop(st);` и пер Rijk список отдельным `open` с диска.
- **Замыкания в drain-циклах каналов (egui-воркеры) не захватывают `&mut self`:**
  `while let Ok(e) = rx.try_recv() { let mut h = |…| { self.field … } }` — двойной mut borrow / E0499,
  компилятор ругается на «cannot borrow as mutable more than once». Лечить: вынести обработку в
  **свободную fn с явными параметрами** (`fn handle(ev, &mut client, srv2, …) -> Option<…>`) и
  вызывать её из цикла, а не городить замыкание над несколькими &mut полями.
- **Этап 4.1 (часть 2) — ротация очередей в библиотеке (закрыто, ROTATE LIB SMOKE OK):** `rustcore/src/protocols/agent_cmds.rs` — `build_qadd`/`build_quse`, hash-chain envelope для agent-сообщений, `send_agent_msg`/`ack_msg`, `rotate_queue` (структура `OldQueue`: NEW новой q2 + HELLO→QADD→QUSE на старую snd-очередь). Живой прогон — `NEXX_TLS=openssl cargo run --release --bin agent_rotate_lib_smoke` против smp6: сообщение после ротации принято на новой очереди. Паттерн тот же, что у contact_link/xftp_file: логика в `protocols/*.rs`, smoke-бин только дёргает API. Не дублировать envelope-парсинг в bin'ах.
- **Этап 4.3 прокси-рантайм (закрыто):** SOCKS5-рантайм + kill-switch + Xray/libv2ray мост через
  dlopen (вендоренный `app/libs/libv2ray.aar`, см. раздел «Xray/libv2ray мост») — SOCKS5-in →
  outbound из Proxy-таба, geoip/geosite ассеты. **Upstream-цепочка (закрыто):** `ProxyRuntime.upstream: Arc<Mutex<Option<(String,u16)>>>` + `set_upstream()` + `socks5_connect_upstream()` — когда Xray-ядро запущено, локальный SOCKS5 (порт 21000+) проксирует CONNECT через `127.0.0.1:<xray port>` вместо прямого соединения; UI сам связывает: старт Xray → `runtime.set_upstream(Some(("127.0.0.1", port)))`, стоп Xray → `set_upstream(None)`, старт SOCKS5 при активном Xray — сразу upstream. Регрессионный тест `upstream_chain_echo_roundtrip` (клиент→SOCKS→upstream-SOCKS→echo). Открыто: живой прогон Xray-ядра на устройстве.
- **Пиринговый e2e-секрет: send и recv — РАЗНЫЕ DH-комбинации, хранить отдельно.** Отправка: `eph_secret × peer_rcv_dh_pub`; приём: `own_rcv_dh_secret × peer_eph_pub`. Перезапись одного поля другим ломает дешифровку входящих (поймано в invite_flow: ответ не дешифровался). В структуре пира — отдельные поля send/recv.
- **CA-цепочку публичного релея держать в `rustcore/assets/` и переснимать туда при пропаже:**
  `openssl s_client -connect smp6.simplex.im:5223 -showcerts </dev/null 2>/dev/null | awk '/BEGIN CERT/,/END CERT/' > assets/smp6-5223-chain.pem`.
  Причина: `~/.hermes/cache/scratch` живёт 24 ч — после чистки любой скрипт/бинарь с CA оттуда падает с ложным FAIL.
- Тесты: `cargo test --release` — 105 lib (вкл. `tor_transport::tests::onion_detect`, `upstream_chain_echo_roundtrip`) + 7 негативных тестов пиннинга (`tests/audit_c1_pinning.rs`); `cargo clippy --release --all-targets` — 0 warnings; `scripts/interop-all.sh` — 13 PASS одной командой (8 SMP + 4 XFTP + unit), вкл. `group_smoke`, `contact_link_smoke`, `agent_rotate_lib_smoke`, `xftp_big_smoke` (XFTP BIG 8MB SMOKE OK).
- **Таймаут big-файла в interop-all.sh:** `xftp_big_smoke` (8MB = 129 chunk'ей, upload+download+FDEL) в общем прогоне не укладывается в дефолтные 180s — в скрипте для него отдельный `timeout 420` с выводом через `tee` в файл, PASS/FAIL решается по файлу. FAIL в общем прогоне + зелёный standalone (~4 мин) = таймаут, не регрессия.
- **Release-сборка Android (Этап 5, частично):** в `app/build.gradle.kts` release-блок — `isMinifyEnabled = true`, `isShrinkResources = true`, `proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")`; `app/proguard-rules.pro` держит `-keepclasseswithmembernames class * { native <methods>; }` + `libv2ray.**` + `NativeActivity`. Сборка: `gradle :app:assembleRelease` → `app/build/outputs/apk/release/app-release-unsigned.apk` (debug 157 514 992 Б → release ~156 МБ). **Приёмка после proguard обязательна:** распаковать APK и `nm -D --defined-only lib/<abi>/libnexxapp.so | grep -c ' Java_'` — JNI-экспорты обязаны выжить (проверено: 31 в libnexxapp.so, 28 в libgojni.so); proguard, порезавший native-методы, ломает приложение молча. До подписи release-ключом релиз не готов.
- **Smoke-бин с «чужими» сообщениями в pending:** при ожидании сообщения на одной очереди другие MSG из `take_pending()`/batch дешифруются другим ключом и падают — не `expect`, а `if let Ok(..)`-цепочка с пропуском (см. `agent_rotate_lib_smoke::try_handle`); иначе паника на первом чужом сообщении.
- **div_ceil на целочисленном литерале (E0689):** `let size = 8*1024*1024; size.div_ceil(CHUNK_PLAIN)` — ambiguous numeric type; типизируй `let size: usize = …`.
- **Аудит готовности:** по запросу «аудит/готовность/на сколько %» — файл `~/Projects/NeXX/АУДИТ-ГОТОВНОСТИ.md`: таблица слоёв с % и доказательствами (только реальный вывод команд), затем классификация **broken (регрессия) / dead (написано, не подключено) / unbuilt (задумано, не сделано)** — unbuilt не выдавать за дефект.
- **Подготовка к внешнему аудиту (правило владельца):** кроме процентов готовности — глубокий
  аудит кода (`АУДИТ-КОДА-<дата>.md`: что доказано живым прогоном, что исправлено, чек-лист с
  воспроизводимыми командами) и план эволюции (`ПЛАН-ЭВОЛЮЦИИ.md`, этапы с приоритетами). И
  главное — **комментарий в коде на каждом неочевидном протокольном решении с «почему»**, чтобы
  внешний аудитор понял однозначно и без вариантов: Ed448 SPKI-префикс 58 байт (не 66), SKEY
  требует `queueReqData="1M0"` + подпись новым ключом отправителя, SUB и GET несовместимы в одном
  соединении, MSG может прийти в том же batch что и ACK (тот же corrId) → pending, PrivHeader
  `'_'` добавляет вызывающий до шифрования, короткий read-timeout в JNI-poll против ANR.
- **Нюанс agent_smoke:** сервер доставляет следующий `MSG` в том же batch, что и ответ на ACK (corrId = corrId команды) — принимаем такой `MSG` как доставку + успех ACK, складываем в pending; иначе ложный `FAIL ACK`.
- **Нюансы smp_cmds / agent_rotate (против публичного релея):** SUB и GET нельзя совмещать в одном соединении (`CMD PROHIBITED`) — SUB goes на вторую очередь; SKEY требует `queueReqData="1M0"` в NEW и подписи новым ключом отправителя с совпадающим corrId; GET на пустой очереди — это `OK`; EAGAIN на неблокирующем TLS-сокете ретраить, а не считать концом потока. Детали — в скилле `simplex-smp-wire-protocol`, раздел Pitfalls.
- `NEXX_TLS=openssl` обязателен для публичных релеев (им нужен ed448 в sigalgs + TLS Finished как sessionId — rustls этого не даёт); для локальных smp-ref — без переменной (rustls).

## Диагностика совместимости
- Симптом «handshake ок, потом не расшифровывается» — сначала сверяй каждый крипто-слой с
  независимой реализацией (openssl `pkeyutl`, Python HKDF/NaCl), а не перебирай варианты
  по одному: слой, совпавший побитово с независимым расчётом, не является багом.
- Подпись сессионного ключа сервера: `scripts/smp_signed_key_probe.py` скилла
  `simplex-smp-wire-protocol` печатает цепочку сертификатов, отпечаток для пининга и подсказывает,
  какая из форм подписанных байтов подтверждается.
- keyHash для адреса/пининга — SHA-256 от DER **identity (CA)-сертификата** (последнего в цепочке);
  сверяй с `Fingerprint:`, который сервер печатает при старте.

## Поддерживаемые файлы
- `references/nexx-build-and-delivery.md` — сборка `.so` под 3 ABI, gradle-сборка APK, проверка
  содержимого APK и доставка в Telegram (имена файлов и каналы — по правилу владельца).
