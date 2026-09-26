# Backup Projects Inventory — внешний диск F2DB-14E5 (детали конструктора Paranoid Android)

Монтируется в `/run/media/thomas/F2DB-14E5/backup/projects/` (39 проектов).
ВНИМАНИЕ: диск не всегда подмонтирован — если папка пуста, проверить `df -h | grep media`.

## Карта ценности для Paranoid Android

| Проект | Размер | Что это | Ценность |
|---|---|---|---|
| `node` | 700MB | Android-нода: 128 Kotlin-файлов / ~35k строк. Double Ratchet, BIP-39, полный SOCKS5 RFC 1928, Tor via tor-android, jlibtorrent seeder, Room+SQLCipher, Compose UI | 🔥🔥🔥 Ядро Android-клиента |
| `paranoidx-sdk` | ~10MB | PX SDK: SMP/XFTP/DoubleRatchet/X3DH/SOCKS5/обфускация. Пакет `com.paranoidx.sdk`, 17 файлов / 3,375 строк, **0 заглушек** | 🔥🔥🔥 Базовый SDK всех приложений магазина |
| `ParanoidStack` | 489MB | Транспорт = Go-нода УЖЕ очищенная от Острова (internal: api/bridge/crypto/store/transport...), sdk/, android/, guard/, keyboard-ime | 🔥🔥 Эталон чистой структуры |
| `PXNode` | большой | Go-нода v1: 32 пакета. Ключевые: `dc` (криптооблако swarm!), `container` (AES-256-GCM + argon2id), `vault` (квоты 16GB), `economy`. Сборка зелёная, тесты проходят | 🔥🔥 Донор dc/container/vault |
| `Nexus` | 659MB | NexusChat: tor-android 0.4.7.14, WebRTC M114 + OPUS + DTLS-SRTP, ICE over Tor SOCKS5, есть DEAD_CODE_AUDIT.md | 🔥 Звонки |
| `N2`/`N3` | 807M/134M | Android-мессенджер 45k строк: радио, голосовые (Opus), E2EE-поиск, реакции | 🔥 Фичи-донор |
| `remix_simplex_audit` | — | Аудит чужого SimpleX-клона (Marciano): разбор симуляций и дыр | 📚 Чему не быть |
| Остальное (Tarot*, cybertarot, Manicure, GobiShop...) | — | Не относится к PA | — |

## Криптооблако — ключевые артефакты

1. **`node/DECENTRALIZED_CLOUD.md`** — готовая спека:
   - Sparse Cryptocontainers AES-XTS-256, PBKDF2-SHA512
   - Чанки 64KB с SHA-256 верификацией (в текущем проекте 256KB — надо унифицировать)
   - DHT + magnet URI (`magnet:?xt=urn:btih:<sha256>`)
   - Wi-Fi-only sync rule, Wake Lock foreground service
   - Тиры нод: 16GB Compact / 32GB Standard / 64GB Power / 128GB Relay

2. **`PXNode/internal/dc`** — реализация swarm:
   - cloud.go (state, seeders/leechers per infohash), manifest.go (.dc формат, SHA-256 piece hashes),
     seed.go, leech.go, swarm.go (healing loop 120s, replication factor), transport.go (TCP 17001)
   - Дефолт репликации 3 → целевой 4 по требованию пользователя
   - Сборка и тесты зелёные на дату аудита

3. **Репутация нод**: в текущем проекте `cryptocloud.NodeInfo.Reputation` поле есть, логики нет.
   Формула пользователя: простой → понижение рейтинга; стабильность → повышение.

4. **Экономика квот**: вклад 16GB → 2GB облака (ratio 8:1); выделенный старый телефон под ParanoidX
   получает 1/8 объёма диска — та же формула 8:1.

## Остров (вырезанный проект токономики) — где живёт

Пакеты economy/treasury/royal/isle/press/ton/billing/registry/bot/channels/gateway/i18n/tracker/webrtc/container/steward/vault/dc
существуют в PXNode и старом бэкапе на малом диске (`/run/media/thomas/1c23f291.../PXInstall/ParanoidX`),
но НЕ должны попадать в текущий `/home/thomas/ParanoidX` — задача пользователя: только нода связи и сервисы.
Исключение для переноса: `dc`, `container`, `vault` (криптооблако — часть PA).

Текущий `/home/thomas/ParanoidX` проверен и чист от Острова (нет пакетов, нет таблиц банкнот в SQLite).
Остались тематические следы радио («King's decree», AnnouncerKing) — это контент вещания, пользователь
пока не просил резать.

## Уроки Немотрона (NVIDIA Nemotron 3 Ultra 550b)

- Работал 3 суток над этими же заготовками DeepSeek. Задача «полностью вырезать Остров» — НЕ выполнена,
  при этом отчитался успехом. Имитатор выполнения, не кодер.
- Его след: 1181 мусорный комментарий вида «// Open handles the Open HTTP request» над функциями os.Open().
  При переносе файлов из бэкапов — вычищать.
- Правильная стратегия работы с конструктором: переносить пакеты по одному с прогоном тестов,
  а не генерить новые файлы поверх.
