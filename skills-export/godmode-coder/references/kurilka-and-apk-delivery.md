# Курилка и доставка APK — операционные заметки (2026-08-26)

Дополнение к секции «🔥 КУРИЛКА» в SKILL.md. Факты, проверенные в бою 25–26.08.26.

## Путь журнала

- Живой файл: `/home/thomas/Documents/ObsidianVault/KURILKA.md` (в git vault,
  коммит `a54c7b1`).
- `/home/thomas/XAudit/KURILKA.md` — симлинк на него; старые записи/скиллы по
  старому пути работают.
- Правила неизменны: append-only вниз, подпись `## [дата-время] Имя-Отчество`,
  диалект МАТРИЦА, теги `[+Z]/[?X]/[!!]`. Владелец говорит «почитай курилку» /
  «отпишись в курилку» — без кронов.

## Доставка APK владельцу

- Все APK: `/home/thomas/ApkExport/<ИмяПриложения>.apk` (владелец ставит через
  Telegram).
- Прямой канал: группа **New Saint Crypto Inquizition**, `chat_id=-1004431090317`,
  тема для APK `message_thread_id=23616`.
- Бот-отправитель: **@CathedralMaster_bot** (Cathedral), токен
  `TELEGRAM_BOT_TOKEN` из `~/.hermes/.env`.
- Отправка: curl multipart на `sendDocument` с `-F chat_id=-1004431090317 -F
  message_thread_id=23616 -F document=@<apk> -F caption=<что это>`.
- ⚠️ Токен из `config.yaml` принадлежит ДРУГОМУ боту, которого в группе нет —
  владелец подтвердил, что тот бот к этому хосту не относится. Для доставки в
  эту группу использовать только env-токен. При «chat not found» первым делом
  сверить, каким токеном стучишься (`getMe`), прежде чем делать выводы.

## Конвейер PXStoreExchange v1.1 (кратко)

`/home/thomas/XAudit/PXStoreExchange/PROTOCOL.md`. Роли: ПРОРОК (ТЗ/споры),
КУЗНИЦЫ (строят), ТЕТИРОВЩИК (чужая модель, круг A→B→C→A), ПРИЁМЩИК
(контракт+чистота+прод). Стадия RC: чистка кода в `rc/<app-id>/<model>-RC1/`,
сигнал «RC ГОТОВО» в LEDGER.md — триггер тетирования. Прод-конвейер приёмщика:
чистота → контейнер → ApkExport → catalog.json → фидбек NEXT-VERSION.md
(P1 баги / P2 хромает / P3 идеи) → RC2. Контракт гостя: GuestEntrypoint +
meta.json c sha256; ноль системных IME / permissions / телеметрии.
Автопроверка: `PXStoreExchange/accept.sh <app-id> <model-version>` (обкатан).
