# NeXX — сборка native-библиотек, APK и доставка

Порядок шагов (каждый проверяется реальным выводом, не предположением).

## 1. Native-ядро под 3 ABI
Rust-ядро лежит в `rustcore/`; скрипт кросс-сборки — `app-rust/build-android.sh` (выставляет
`CC_*/AR_*/CFLAGS_*` на NDK clang сам — без них cc-rs берёт хостовый cc и падает на
`bits/libc-header-start.h`):
```bash
export PATH="$HOME/build/bin:$PATH"
cd ~/Projects/NeXX/app-rust
./build-android.sh                                   # все три ABI
./build-android.sh aarch64-linux-android             # один target
# результат: target/<triple>/release/libnexxapp.so → для gradle-сборки копировать в app/src/main/jniLibs/<abi>/
# ВАЖНО: jniLibs/ и *.so/*.aar — в .gitignore, бинарники НЕ коммитить (история уже вычищена, M5).
# репозиторий хранит только исходники; .so собирает build-android.sh на chaque машине.
# libv2ray: aar вендорен в app/libs/libv2ray.aar — build-android.sh сам экстрактит libgojni.so
# под каждый ABI в jniLibs/ и geoip/geosite в app/src/main/assets (маркер `OK: libv2ray vendored`).
```
ABI → каталог jniLibs: `aarch64-linux-android`→`arm64-v8a`, `armv7-linux-androideabi`→`armeabi-v7a`,
`x86_64-linux-android`→`x86_64`.
- **openssl под Android — только vendored**: в NDK нет готовой libssl, поэтому в
  `rustcore/Cargo.toml` зависимость разнесена по таргетам:
  `[target.'cfg(target_os = "android")'.dependencies] openssl = { version = "0.10", features = ["vendored"] }`
  (собирает openssl-src через host perl/make + NDK clang; +~15 МБ к каждому .so, APK вырос
  с ~24 до ~42 МБ). Для не-Android таргетов — обычный системный `openssl = "0.10"`.
  Vendored-сборка медленная (минуты на ABI) — закладывать в таймауты.
- При отсутствии `libnexxapp.so` на устройстве приложение падает в Kotlin-fallback
  (ожидаемый режим, не дефект сборки).

## 2. Gradle
```bash
cd ~/Projects/NeXX && gradle :app:assembleDebug     # wrapper в корне отсутствует — системный gradle из ~/build/bin
```
`applicationId = chat.nexx.app` — иначе конфликт установки с SimpleX. Имя приложения `NeXX`
должно быть во всех locale-ресурсах `MR/`.

### Полный one-shot цикл «правка → APK» (все шаги подряд, каждый со своей проверкой)
```bash
cd ~/Projects/NeXX/app-rust && ./build-android.sh            # 3 ABI, маркеры OK: … JNI-экспортов: N
cd ~/Projects/NeXX
for abi in arm64-v8a armeabi-v7a x86_64; do
  case $abi in arm64-v8a) t=aarch64-linux-android;; armeabi-v7a) t=armv7-linux-androideabi;; x86_64) t=x86_64-linux-android;; esac
  mkdir -p app/src/main/jniLibs/$abi
  cp app-rust/target/$t/release/libnexxapp.so app/src/main/jniLibs/$abi/libnexxapp.so
done
export ANDROID_HOME=$HOME/build/android-sdk PATH="$HOME/build/bin:$PATH"
gradle :app:assembleDebug                                     # BUILD SUCCESSFUL; APK: app/build/outputs/apk/debug/app-debug.apk
cp app/build/outputs/apk/debug/app-debug.apk ~/apkexport/NeXX-allabi-debug.apk
```
- `build-android.sh` собирает ТОЛЬКО `.so` (+ вендорит aar) — без копирования в `jniLibs/` gradle упакует СТАРЫЕ
  библиотеки и размер/дата APK не изменятся (проверяй `ls -la` APK после сборки: дата и размер
  обязаны поменяться, иначе .so не дошли). **Рабочий one-shot цикл «правка → свежий APK» (проверено многократно):**
  ```bash
  cd ~/Projects/NeXX/app-rust && timeout 1700 ./build-android.sh 2>&1 | grep -E "OK:|FAIL|^error" | head -6
  cd ~/Projects/NeXX/app && export ANDROID_HOME=/home/thomas/build/android-sdk PATH=/home/thomas/build/bin:$PATH
  rm -rf build/outputs build/intermediates/incremental 2>/dev/null   # форс gradle, см. ниже
  timeout 900 gradle assembleDebug > /tmp/gradleN.log 2>&1; echo "GRADLE_EXIT=$?"
  cp build/outputs/apk/debug/app-debug.apk ~/apkexport/NeXX-allabi-debug.apk
  ls -la ~/apkexport/NeXX-allabi-debug.apk
  ```
  Прогон запускать `terminal(background=true, notify=true, timeout=1700..1800)` — полный цикл (3 ABI + gradle) ~2.5–4 мин, выпадает из foreground-таймаута.
- **Gradle «up-to-date» после смены .so — ложная зелёность:** gradle может отчитаться
  `BUILD SUCCESSFUL … up-to-date` и НЕ перепаковать свежие `jniLibs/*.so`. Приёмка — дата/размер APK
  и `unzip -l` (размеры `.so` внутри); если не изменились — форсни:
  `rm -rf app/build/outputs app/build/intermediates/incremental` (модуль `app/`, т.е.
  `~/Projects/NeXX/app/build/…`, а не `~/Projects/NeXX/build/…`) и снова `gradle :app:assembleDebug`.
  APK: `app/build/outputs/apk/debug/app-debug.apk` → `cp` в `~/apkexport/NeXX-allabi-debug.apk`.
- `gradle` нужны `ANDROID_HOME` и `PATH` с `~/build/bin` — без них `timeout gradle …` падает с
  «failed to execute process». Wrapper'а `./gradlew` в корне репо нет — вызывать системный `gradle`.
- **cargo-процессы запускать строго последовательно** (см. SKILL.md): параллельные cargo на общем
  `CARGO_TARGET_DIR` ждут lock часами без вывода. Если фоновая сборка/тест висит с пустым выводом —
  kill и перезапуск по очереди.
- **pkill-паттерн со скобкой:** `pkill -f "cargo [t]est"`, иначе команда убьёт саму себя.

## 2a. Release-сборка (minify + shrink + proguard)
```bash
cd ~/Projects/NeXX/app && export ANDROID_HOME=$HOME/build/android-sdk PATH="$HOME/build/bin:$PATH"
gradle :app:assembleRelease   # → app/build/outputs/apk/release/app-release-unsigned.apk
```
- В `app/build.gradle.kts` release-блок: `isMinifyEnabled = true`, `isShrinkResources = true`,
  `proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")`.
- `app/proguard-rules.pro` ОБЯЗАН содержать `-keepclasseswithmembernames class * { native <methods>; }`,
  `-keep class libv2ray.** { *; }`, `-keep class android.app.NativeActivity { *; }` — без этого proguard
  вырезает JNI-экспорты и gomobile-классы.
- **Приёмка после proguard (обязательна, дефект иначе невидим):** распаковать APK и проверить символы:
  ```bash
  cd /tmp && rm -rf relchk && mkdir relchk && cd relchk
  unzip -o -q <apk> 'lib/arm64-v8a/*'
  nm -D --defined-only lib/arm64-v8a/libnexxapp.so | grep -c ' Java_'   # ожидается 31
  nm -D --defined-only lib/arm64-v8a/libgojni.so  | grep -c ' Java_'    # ожидается 28
  ```
  Proguard, порезавший native-методы, не падает на сборке — приложение просто не грузит .so.
- Release без подписи (`app-release-unsigned.apk`) — не релиз; подпись release-ключом — отдельный шаг.
- Release-ядро rustcore: `cargo build --release --lib` → `$CARGO_TARGET_DIR/release/libnexxrust.so`
  (~2.5 МБ, lto+strip), приёмка `strings … | grep -c "/home/thomas"` → 0 (remap-path-prefix в .cargo/config.toml).

## 3. Проверка APK и JNI-символов
```bash
unzip -l app/build/outputs/apk/debug/app-debug.apk | grep -E '\.so$'
for f in app/src/main/jniLibs/*/libnexxapp.so; do nm -D "$f" | grep -c Java_com_nexx; done
```
Ожидаются все три ABI в `lib/` и одинаковое число JNI-символов в каждом `.so`
(проверяй наличие новых функций по имени, напр. `nm -D … | grep smpConnect`) —
это единственная дешёвая проверка «JNI-функция попала в библиотеку» без эмулятора.
Рантайм-проверка на устройстве — отдельно (эмулятор `adb devices` может быть не подключён;
тогда честно писать «проверено только компиляцией и символами»).

## 3a. Пост-обработка .so: чистка путей сборки + обязательная проверка целостности ELF

`--remap-path-prefix` в `.cargo/config.toml` вычищает пути из Rust-кода, но НЕ из vendored
OpenSSL — его C-строки (ENGINESDIR/OPENSSLDIR) зашиты константами. Остаток убирается
пост-обработкой бинарника в конце `build-android.sh`:

- **Замена в бинарнике обязана быть строго равной длины.** Сдвиг байтов ломает ELF: секционные
  оффсеты разъезжаются, `nm` печатает `file too short`, JNI-экспортов становится 0 и
  библиотека не грузится на устройстве — при этом `strings`-проверка «0 путей» проходит
  ЗЕЛЁНОЙ, т.е. дефект невидим для неё. Поэтому в скрипте два assert: `len(new) == len(old)`
  и размер файла после замены равен размеру до неё.
- **После пост-обработки обязательная приёмка:** `nm -D "$out" | grep -c 'Java_'` > 0, иначе
  `exit 1`. Затем по собранному APK: `readelf --dyn-syms` на каждый `lib/*/*.so` (одинаковое
  число JNI-экспортов во всех ABI) и `strings` → 0 и по `secret=|sessId=|WORKS=`, и по
  абсолютному пути домашней директории сборки.
- **Ловушка шелла:** `cmd | grep -q pat` при `set -o pipefail` даёт ложный FAIL — `grep -q`
  закрывает пайп раньше, `cmd` ловит SIGPIPE. Использовать `grep -c`.
- **Форс-пересборка, если менялся только пост-процесс:** cargo берёт .so из кэша и не
  перелинковывает — перед прогоном `rm -f target/*/release/libnexxapp.so && touch src/lib.rs`.
- **Прогон build-скрипта — без `| grep/tail`:** пайп маскирует exit_code (виден код последней
  команды). Сначала чистый прогон, потом сводка.

## 4. Доставка
Имя файла и канал доставки — по правилу владельца (в памяти: `<Проект>-<abi>-debug.apk`,
каталог `~/apkexport/`, Telegram-топик проекта). Ограничения канала:
- Bot API режет файл на 50 МБ → крупные APK (~59 МБ) отправляются MTProto-скриптом
  (`~/Projects/TGSend/tg_send_file.py`, интерпретатор **`~/.hermes/installs/tg-mtproto/venv/bin/python3`**
  — `venv/bin/python` не существует, ModuleNotFoundError: telethon;
  аргументы позиционно: файл, caption, chat_id, topic_id — напр. `… apk "caption" -1004431090317 23616`,
  НЕ `-1004431090317:23616` одной строкой — скрипт ругается `file not found`);
- при slow mode скрипт печатает `SLOW_MODE …s — ждём и повторяем` и ждёт сам — запускать его
  `terminal(background=true, notify=true)` с большим таймаутом (файл 154 МБ уходит минутами), а не ретраить в цикле;
- **`OperationalError: database is locked` — сессия занята другим ДОЛГОЖИВУЩИМ процессом** (напр. доставщик другого топика на той же session): ожидание не снимает lock. Рабочий рецепт (проверено): **клон session-файла рядом в secrets + копия скрипта с подменённым именем session**, запускать копию:
  ```bash
  cp ~/.hermes/secrets/nexx_mtproto.session ~/.hermes/secrets/nexx_mtproto_apk.session && chmod 600 ~/.hermes/secrets/nexx_mtproto_apk.session
  sed 's|nexx_mtproto\.session|nexx_mtproto_apk.session|' ~/Projects/TGSend/tg_send_file.py > /tmp/tg_send_apk.py
  ~/.hermes/installs/tg-mtproto/venv/bin/python3 /tmp/tg_send_apk.py <apk> "<caption>" -1004431090317 23616
  ```
  Одна session = один SQLite lock; клон даёт независимый lock и не трогает основной доставщик. Session-файл относится к секретам — класть клон рядом в `~/.hermes/secrets/` (600), не в /tmp.
- `api_id`/`api_hash`/номер телефона лежат только в `~/.hermes/secrets/tg_mtproto.env` (600, вне git);
- при медленном канале скрипт ждёт сам — не перезапускай его в цикле.
- **несколько доставок подряд в один топик:** отправляй строго последовательно — следующую запускай
  только после `SENT id=…` предыдущей (иначе обе ждут slow mode и растягиваются в разы); результат
  каждой — в уведомлении background-процесса (`terminal(background=true, notify=true)`), не опрашивать в цикле.
- отправку запускать `terminal(background=true, notify=true, timeout=1700)` — результат
  (`SENT id=…` / `FAILED: …`) придёт отдельным сообщением; НЕ опрашивать `process_manage poll/wait`
  в цикле — это не ускоряет доставку, только тратит ходы. Несколько доставок подряд в одном топике
  упираются в slow mode (скрипт ждёт и ретраит сам) — запускать строго одну за другой.

## 5. Отчёт
После доставки обновить `~/Projects/NeXX/ОТЧЁТ-NEMOTRON-HERMES.md`, разделы 8 (APK/доставка) и
9 (проверки): размер файла, состав APK, идентификатор доставленного сообщения — только то,
что реально вернули команды.

## 6. Коммит и пуш
Локальная ветка репо NeXX — `master`: `git add -A && git commit … && git push origin HEAD:master`.
`git push origin main` падает («src refspec main does not match any») — пушить через `HEAD:master`.
