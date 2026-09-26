# Скан бэкапов 2026-08-25 — шортлист «5 проектов на доделку»

Владелец попросил выбрать из /run/media/thomas/F2DB-14E5/backup/projects проекты
для возобновления работы. Полный ls: 33 папки (GodModeCoder, Isle, Mana,
ManaForge, Manicure, MatrixX, N2, N3, Nexus, PXNode, ParanoidStack,
RadioArmageddonFM, RemixTarot1/2, Tarot×5, cybertarot, elemental-life×4,
emulator-launcher-gui, life_elements_game, matrixx_work, narde, node,
paranoidx-sdk, remix_simplex_audit, victoria-audit).

## Мой топ-5 (представлен владельцу, выбор за ним)

| # | Проект | Суть | Почему |
|---|--------|------|--------|
| 1 | **paranoidx-sdk** | PX SDK v1: SMP/XFTP/Double Ratchet/X3DH/SOCKS5, ~3350 LOC, 96 тестов зелёных; EVOLUTION/GAP_ANALYSIS.md с конкретными дырками G1–G3 (android.util imports ломают JVM-тесты), M1–M6 (нет TCP/SOCKS5 socket transport — frames only) | Фундамент фазы A плана V3; разблокирует нарды-P2P и мессенджер |
| 2 | **narde** | Новые нарды из Google AI Studio (README = AI Studio boilerplate с GEMINI_API_KEY) + EVOLUTION_PLAN.md — 6-этапный roadmap мессенджера на SimpleX-протоколе (SQLCipher, Duress PIN, Double Ratchet via libsodium, исчезающие сообщения, WebRTC звонки). MatrixStyleKeyboard уже 100% | Флагман каталога магазина; владелец сам делал новую логику |
| 3 | **remix_simplex_audit** | ~15k строк мессенджер + CustomKeyboard + готовый marciano-release.apk; полный аудит MARCIANO_FULL_AUDIT_REPORT.md + классификация транспорта в EVOLUTION/ | Ядро для Nexus (фаза C плана V3), самый большой кусок готового кода |
| 4 | **matrixx_work** | CRAZYGAMMON/Zariki. Phase 0 security hardening ЗАВЕРШЁН 12/12 (AES-GCM контейнер, SecurePrefs, E2EE handshake fix, rate-limit TG); EVOLUTION_PLAN_V2.md; 67 циклов, evidence/-папка с аудитами | Вычищенный от security theater крипто-донор |
| 5 | **RadioArmageddonFM** | Локальная AI-радиостанция: ACE-Step 1.5 (музыка, GPU tier2) + Voicebox TTS (Kokoro/LuxTTS/Qwen3-TTS) + ffmpeg ducking. README/INTEGRATION/HOWTOUSE полные | Единственный не-Android проект, чистый Python/GPU пайплайн |

## Наблюдения по остальным

- **cybertarot**: Vite+React+TS, 78 карт, 10 локалей, ManaWell — готов web-MVP;
  нет тестов/backend/TON/AI (mock). План эволюции до RC написан.
- **Manicure / RemixTarot1 / victoria-audit**: AI Studio boilerplate README +
  EVOLUTION/{CYCLE_LOG,FROZEN_REGISTRY,PROJECT_PLAN,RESEARCH_LOG} — шаблон
  GodModeCoder-циклов.
- **emulator-launcher-gui**: Tauri+Rust лаунчер AVD/APK-тестов, рабочий README.
- **life_elements_game / elemental-life***: Flutter-игра, несколько дублей папок
  (elemental-life, -game-by-toto, -github, -new) — при выборе уточнять какой канон.
- **Isle / MatrixX(корень)**: пустые папки; реальный MatrixX = matrixx_work.
