# Замок PIN, гейт и сброс: карта кода и ловушки

## Где что лежит
| Файл | Роль |
|---|---|
| `lib/crypto/pin.dart` | `PinService` (setPin/verify/waitLeft/changePin/clear), `PinPolicy`, `PinAttempt`, `PinOutcome`, `PinVault` + `SecurePinVault`/`InMemoryPinVault` |
| `lib/app/account_gate.dart` | `decideGate(GateInput)`, `AccountGate.load()`, `GateState`, `AccountPrefs`/`SystemAccountPrefs`, `RelockPolicy` |
| `lib/platform/factory_reset.dart` | `ResetScope`, `ResetReport`, `FactoryReset.run()` |
| `lib/crypto/identity.dart` | `IdentityStore.load/save`, `WipeableIdentityStore.wipe`, `InMemoryIdentityStore`, `getOrCreateIdentity(store)` |
| `lib/ui/pin_pad.dart` | `PinPad`, `PinDots` — одна клавиатура на два экрана |
| `lib/ui/lock_screen.dart`, `pin_setup_screen.dart`, `reset_screen.dart` | экраны; все принимают зависимости (сервис, колбэки), плагинов не трогают |
| `lib/main.dart` | `Bootstrap` → `AccountGate.load()` → `switch (_screen)`; `WidgetsBindingObserver` для повторной блокировки |

Тесты: `test/pin_test.dart` (крипто, 27), `account_gate_test.dart` (11), `factory_reset_test.dart` (5), `lock_screen_test.dart` (6), `pin_setup_screen_test.dart` (6).

## Публичный API, который важно не перепутать
- `PinService(vault, {iterations, now})`; `record()` бросает `FormatException` на битой записи (молча вернуть `null` = пустить без PIN-а).
- `verify()` при отсутствии PIN-а бросает `StateError` — это не «верный PIN».
- `setPin(pin, {wipeAfter})`: `wipeAfter != 0 && wipeAfter <= PinPolicy.freeAttempts` → `ArgumentError` (стирание раньше бесплатных попыток убивало бы аккаунт на опечатке).
- `delayAfter(failures)` считает паузу ПОСЛЕ инкремента: 3 → `Duration.zero`, 4 → 5с.
- Экраны получают `onDone`/`onUnlocked`/`onForgotten` и НИЧЕГО не пишут на диск сами.

## Ловушки Dart
- **`is` не сужает тип до несвязанного интерфейса.** `IdentityStore` и `WipeableIdentityStore` — разные интерфейсы, поэтому `if (store is WipeableIdentityStore) return store.wipe();` не компилируется («The method 'wipe' isn't defined for the type 'IdentityStore'»). Нужно явное приведение: `return (store as WipeableIdentityStore).wipe();`.
- `wipe()` в `SecureIdentityStore` переопределяет интерфейсный метод — без `@override` анализатор даёт `annotate_overrides`.
- `///` внутри тела метода — это doc-комментарий не на месте; в коде `//`.

## Ловушки тестов (каждая стоила прогона)
- **`PinPolicy.minAcceptedIterations = 1000` в `setUp`.** Иначе 200 000 итераций PBKDF2 на чистом Dart превращают прогон в минуты ожидания. В приложении оба числа равны.
- **Двое часов в виджет-тесте замка.** `PinService` принимает `now`, а пауза на экране отсчитывается своим `Timer`. Подкручивать надо оба: `now = now.add(const Duration(days: 1))` И `await tester.pump(const Duration(minutes: 2))`. Если подкрутить только первые — клавиатура останется погасшей, тапы не наберут цифру, и тест покажет «экран не позвал вызывающего».
- **«Нажатие не сработало» проверять по свойствам виджета, а не по тексту.** Во время паузы подсказка заменяется на «Подождите…», поэтому `find.textContaining('Набрано 0 из')` не найдётся вовсе. Верно: `tester.widget<PinDots>(find.byType(PinDots)).filled == 0` и `tester.widget<PinPad>(find.byType(PinPad)).enabled == false`.
- **Кнопки ниже клавиатуры вне экрана** (SingleChildScrollView): `tester.tap` по ним молча ничего не делает → сначала `await tester.ensureVisible(...)`, затем `pump`, затем `tap`.
- Виджет замка может оставить живой `Timer` к концу теста — закрывать каскад `await tester.pumpWidget(const SizedBox())` перед проверками после него.
- Личность в тестах создаётся настоящая: `await getOrCreateIdentity(InMemoryIdentityStore())` — крипто-путь тот же, что в приложении, плагины не нужны.
- Анализатор ругается `unused_element_parameter` на именованные параметры тестовых фейков, если ни один тест их не передаёт: параметр фейка — повод написать тест, а не удалить параметр.

## Что подтверждено зелёным (22.10.2026, 230 тестов)
- Пустое устройство → онбординг; аккаунт без PIN-а → установка PIN-а; отказ от PIN-а → мастерская и больше не пристаём; PIN заведён → замок при каждом запуске (пока не введён в этом запуске).
- Повреждённая запись PIN-а → исключение, а не тихий вход.
- PIN не лежит в хранилище открытым текстом (проверяется дампом `vault.snapshot`).
- Пауза переживает перезапуск приложения и глушит ввод; после истечения — верный PIN снова открывает.
- Исчерпанные попытки при `wipeAfter` → позвали вызывающего, а аккаунт НЕ стёрт.
- Сброс по областям: стирается ровно выбранное; ключи в отчёте раньше настроек; пустой выбор — «нечего чистить», а не «готово».

## Набор восстановления (23.10.2026)
Раскладка зашифрованного набора (все длины фиксированы — разделителей в формате нет):

    0        1   версия схемы (1)
    1…32    32   приватный скаляр подписи
    33…64   32   приватный скаляр ECDH
    65…129  65   точка подписи (0x04 || X || Y)
    130…194 65   точка ECDH
    195…202  8   время создания, unix-мс, big-endian

`cvgkit1:` + base64( соль 12 ‖ nonce 12 ‖ шифротекст 203+16 ) = 243 байта = 332 символа = QR версии 13 уровня Q.

API: `buildRecoveryKit({secrets, passphrase})`, `readRecoveryKit(text, {passphrase})`, `looksLikeRecoveryKit(text)`, `kitPrefix`, `kitByteLength()`, `rawPointFromSpki`/`spkiFromRawPoint`/`rawScalarFromB64` в `identity.dart`.

### Ловушки, которые стоили прогонов
- **Переменную нельзя читать в её собственном инициализаторе:** `final packed = Uint8List(a + b + c)..setRange(…, packed.length, …)` не компилируется («referenced_before_declaration»). Длину считать отдельной переменной.
- **`compute` требует передаваемого аргумента:** собирать `Map<String, dynamic>` из полей секретов и восстанавливать внутри изолята через `identityFromMap`.
- **`ListView` не создаёт невидимые детям виджеты** — нижние кнопки формы (например «я сохранил») физически отсутствуют в дереве, и `ensureVisible` падает с `Bad state: No element`. Короткие формы собирать `SingleChildScrollView` + `Column(crossAxisAlignment: stretch)`.
- **`find.textContaining` чувствителен к регистру** («В копии ключи…» ≠ «в копии ключи…»).
- **На экране восстановления два `TextField`** — обращаться `.first` (набор) и `.at(1)` (пароль).
- Тесты экранов подставляют `builder:`/`reader:` напрямую: под фейковым временем flutter_test `compute` вешает прогон.
- После `dart format` на одном файле проверить `flutter analyze` — переформатирование может съехать по скобкам, если строку-закрытие правили вручную.

## Остаточное, о чём говорить честно
- Перевод системных часов назад сокращает паузу: пауза хранится абсолютным временем, устойчивого monotonic-хранилища в Flutter нет.
- PIN без Keystore-привязанного ключа — событийная проверка (класс MASWE-0020): это замок экрана, а не криптографическая граница. Так и написано в интерфейсе.
