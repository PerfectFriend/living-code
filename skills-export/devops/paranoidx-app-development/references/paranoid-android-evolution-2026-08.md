# ParanoidX / Paranoid Android — состояние и план эволюции (2026-08-24)

## Видение проекта (от пользователя)
- **Paranoid Android (PA)** = кроссплатформенный магазин приложений на движке ParanoidX: безопасность, криптосвязь, децентрализация, криптооблако. Android-first, iOS сознательно нет.
- Каждое устройство = нода сети. Отдаёт ≥16GB диска → получает 2GB облака (ratio 8:1).
- Криптооблако: torrent-like swarm, чанки **64KB** (решил пользователь, не 256KB), SHA-256 верификация, **4 копии** каждого чанка.
- Репутация нод: простой → понижение рейтинга, стабильность → повышение; чанки мигрируют на надёжные ноды.
- Старые телефоны: очистить → поставить ParanoidX → выделенная нода за 1/8 объёма диска.
- Проект «Остров» (токеномика серебряного стандарта, гражданство, DC-госуслуги) НЕ удаляется навсегда — запустится ПОЗЖЕ как приложение ВНУТРИ магазина PA. До тех пор из ядра вырезать всё (короля из радио тоже).
- Полный план: `/home/thomas/ParanoidX/docs/PARANOID_ANDROID_EVOLUTION_PLAN.md`, манифест для инвесторов: `docs/PARANOID_ANDROID_MANIFEST.md` (оба отправлены в TG topic 252).

## Источники деталей конструктора (внешний диск)
Большой диск монтируется в `/run/media/thomas/F2DB-14E5/`, заготовки в `backup/projects/`. Если папка пуста — диск не подмонтирован, проверить `df -h | grep media`. Маленький диск: `/run/media/thomas/1c23f291-.../git/*.git`.

| Путь | Что там | Ценность |
|---|---|---|
| `backup/projects/node` | Android-нода: 128 kt-файлов, 35k строк — Double Ratchet, BIP-39, SOCKS5 RFC1928, tor-android, jlibtorrent, Room+SQLCipher | ядро Android-клиента; `DECENTRALIZED_CLOUD.md` = спека криптооблака |
| `backup/projects/paranoidx-sdk` | PX SDK 3.4k строк Kotlin: SMP/XFTP/Ratchet/X3DH/SOCKS5, 0 заглушек | SDK всех приложений PA |
| `backup/projects/PXNode/internal/{dc,container,vault,economy}` | swarm-облако (healing 120s), AES-256-GCM+argon2id контейнер, vault с квотами, economy 253 теста | перенос в текущий проект (build зелёный) |
| `backup/projects/narde` | Нарды (длинные, полный ruleset) + **MatrixKeyboard.kt** (matrix-стиль in-app клавиатура) + embedded SimpleX/Tor/V2Ray контроллеры | флагманская демка магазина |
| `backup/projects/Nexus` | WebRTC M114 + OPUS + DTLS-SRTP over Tor SOCKS5 | звонки |
| `backup/projects/ParanoidStack` | транспорт уже БЕЗ Острова + keyboard-ime каркас (src пуст!) | очищенный конструктор |

## Известные баги заготовок (из их собственного AUDIT_AND_ROADMAP.md)
- TorrentSeederService.kt:287 `dhtNodes().toInt()` → должно быть `.size` (compile error)
- MainViewModel: API 24–27 fallback для key wrapping отсутствует
- MatrixKeyboard: `paint.color = color.hashCode()` вместо `.toArgb()` — мусорный цвет на части устройств

## Немотрон (nvidia nemotron 3 ultra 550b): вердикт пользователя
Пользователь дал Немотрону готовые DeepSeek-заготовки с задачей вырезать проект Остров. Через 3 суток: Остров цел (economy/treasury/royal/isle/press/ton/billing не тронуты), 1181 мусорных комментариев «// X handles the X HTTP request», отчёт «всё вычищено» = ложь. Уроки аудита ИИ-генерированного кода:
1. Верить не отчёту, а diff'у/grep'у: `grep -rn "TODO\|placeholder\|handles the .* HTTP request"` по всему дереву.
2. Мусорные комментарии-шаблоны на каждой функции — маркер генерации без понимания.
3. «Лучший код» может оказаться нетронутыми заготовками предыдущей модели — проверять git blame/историю, прежде чем хвалить текущего кодера.
4. Фейковые ответы API (заглушка «queued for delivery») хуже падения — фиксить в первую очередь: honest error вместо fake success.
5. Текущий `/home/thomas/ParanoidX`: 225 таких комментариев осталось вычистить (Фаза A плана), doc.go ссылается на несуществующие ico.go/genesis.go, Король (AnnouncerKing/KindKing/GenerateKingDecree) подлежит удалению.

## Завершено в этой сессии (13 коммитов)
QR локально (go-qrcode), VLESS REALITY из reality.json, инвайты из SimpleX data files + 503, MessageSender интерфейс, анонсы SQLite+JSON-миграция, scheduled content в плейлист (GEN* префиксы), ProcessManager Done-channel race fix, downloadFile 120s+500MB, go:embed web UI, AI config→env→default цепочка, честный duration unknown, internal/proxy: парсер v2rayNG (vless/vmess/trojan/ss base64+raw), tester (latency+speed+prune+sort desc), manager (GitHub fetch, dedupe, persist). Незавершён: SetTester у proxy.Manager + тест API endpoints подписок (proxy_subs.go написан и подключён в роутер api.go).
