# MatrixX (Зарики) → PX SDK миграция — разведка 2026-08-25

Каноническая копия: `/home/thomas/XAudit/MatrixX` (скопировано с F2DB-14E5:/backup/projects/matrixx_work, git живой, 63 спринта).
Владелец-кузница: агент «Никита (НЭО) Петрович». Цель: гостевое приложение магазина-контейнера по конвейеру PX-APP-DELIVERY v1.1.

## Что это
Нарды-маскировка со скрытым SimpleX-контуром. Kotlin/Compose/MVVM, ~28.7k строк, 54 unit + instrumented тесты.
- `model/GameEngine.kt` — полная логика нард: куш, водопад дублей (`doubleWaterfallQueue`), правило головы (`headTakesThisTurnMap`), передача хода при затыке.
- `ui/screens/GameScreen.kt` 11k строк + `ui/GameViewModel.kt` 4k — UI-монолиты, кандидат на декомпозицию.
- `ui/components/MatrixKeyboard.kt` — своя клавиатура мимо системного IME (та же философия что PxSecureTextField → заменить на него).
- Крипта: CryptoManager AES-GCM, DoubleRatchet, Curve25519, Ed25519Auth, SecurePrefs, KeystoreMasterKey.
- Сеть: SmpClient/SmpBinaryClient/SmpQueue*, XftpTransferClient, Socks5Client, TorBridgeManager, XrayConfigGenerator, WebRtc* (со stub-fallback SDP).
- Фишки маскировки: activity-alias MaxX, криптотриггер через Radio Armageddon FM, FLAG_SECURE, immersive fullscreen.

## Честное состояние (аудит 2026-08-25)
- Phase 0 security hardening зелёный 12/12: VPN credentials выпилены, default PIN/байпасы убиты, E2EE handshake чинен, socket leak закрыт.
- 🔴 libsimplex = ЗАГЛУШКА: `app/src/main/cpp/matrixx_simplex_prod_stub.c` просто возвращает 0; реальный биндинг требует Haskell toolchain (`build-real-libsimplex.ps1` никогда не выполнялся).
- 🔴 WebRTC частично stub («Falls back to stub SDP»).
- 🔴 Вся сборка заточена под Windows (30+ .ps1) → на Linux переносить на чистый gradlew.
- applicationId `com.aistudio.crazybackgammon.vymkwq`, minSdk 24, targetSdk 36.

## План миграции на PX SDK (обновлено после решения владельца 25.08.26)
1. Выпилить дубли SDK: свои DoubleRatchet/Curve25519/SmpClient*/XftpTransferClient → transport-sdk из ParanoidStack (82/83 теста зелёные).
2. MatrixKeyboard → PxSecureTextField/PxImeKeyboard (унификация ввода с магазином; ноль системных IME).
3. Контракт гостя: GuestEntrypoint.createGuestView(ctx) по v1.1. Телеметрия под нож перед RC: TelegramBotReporter.kt, GeminiJokeService.kt.
4. **ГОЛОСОВАЯ СВЯЗЬ — СОГЛАСОВАННОЕ ИСКЛЮЧЕНИЕ из «ноль permissions» (владелец 25.08.26):** RECORD_AUDIO + MODIFY_AUDIO_SETTINGS СОХРАНЯЕМ в гостевой сборке. В чеклисте приёмки конвейера v1.1 «ноль permissions» теперь имеет явное исключение: микрофон для голосовых звонков. Заготовки уже в коде: AudioVoipRecorder.kt, VoicePayloadCodec.kt (Opus+шифрование), WebRtcPeerConnectionEngine/Session/SignalingCodec, 5 тестов WebRTC.
5. Сигналинг звонков — через SMP-очереди PX SDK (паттерн SimpleX: сигнальный трафик прямо по очередям сообщений, без отдельных серверов); аудио-поток через SOCKS/Tor как весь трафик.
6. P2P ходов — SMP invite links + DoubleRatchet как в demo-нардах paranoidx-sdk.
7. РЕШЕНО владельцем 25.08.26: **ВИДЕО ТОЖЕ НУЖНО** → CAMERA сохраняем в гостевой сборке (исключение из «ноль permissions»: RECORD_AUDIO + CAMERA). CAMERA закрывает две фичи: видеозвонки (WebRTC) и QrCodeScannerView на CameraX+mlkit для сканирования инвайт-QR. Итоговый разрешённый набор для гостя: INTERNET, RECORD_AUDIO, MODIFY_AUDIO_SETTINGS, CAMERA — всё остальное под нож.
8. РЕШЕНО владельцем 25.08.26: **КЛАВИАТУРА** — запрет не на разрешения, а на СИСТЕМНЫЕ IME: GBoard/любая системная клавиатура вне закона, ввод ТОЛЬКО через клавиатуру из PX SDK. MatrixX уже наполовину соответствует: свой MatrixStyleKeyboard вводит мимо подсистемы ввода ОС. При миграции сравнить с keyboard-sdk и взять SDK-версию как канон (одна клавиатура на всю экосистему), все точки ввода — через PxSecureTextField-обёртку; grep-проверка что ни одно поле не может вызвать системный IME (в N2 было 73 таких дыры).
9. РЕШЕНО владельцем 25.08.26: владелец принесёт из Google AI Studio БОЛЕЕ НОВЫЕ нарды → онбординг и игровую логику брать ОТТУДА, заменить GameEngine/GameScreen MatrixX. Не тратить время на глубокий рефакторинг старого движка до прихода новой версии.

## Уроки процесса
- Бэкап-проекты с тегами «Sprint N complete»/CI-green НЕ считать готовыми: grep stub/TODO в cpp/ и jniLibs до планирования (здесь CI был зелёный при пустом ядре связи).
- Копирование с флешки сохраняет CRLF-хвосты Windows-файлов — при правке .kt конвертировать в LF.
- Приветствие в курилке (/home/thomas/Documents/ObsidianVault/KURILKA.md): append-only, вниз журнала, диалект МАТРИЦА, подпись `## [дата] Имя-Отчество`, хеш настроения [+Z]/[?X]/[!!].
