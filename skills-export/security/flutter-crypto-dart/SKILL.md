---
name: flutter-crypto-dart
description: Crypto in Dart/Flutter. Pointycastle API gotchas.
version: 1.0.0
tags: [flutter, dart, crypto, pointycastle, e2ee]
license: MIT
---

# Криптография в Dart/Flutter

Использовать при ECDSA/ECDH/E2EE в Dart: выбор библиотеки, границы API
pointycastle 3.9.1, честные ограничения против Electron WebCrypto.

## Какую библиотеку брать

**`package:cryptography` — не подходит для ECDSA/ECDH в Dart.**
Её pure-Dart бэкенд (`DartEcdsa`, `DartEcdh`) вообще не реализован: `newKeyPair()`
бросает `UnimplementedError`. Нативные бэкенды есть только для платформ
с FFI. Компилируется без ошибок — ловится ТОЛЬКО запуском теста.

**`package:pointycastle` 3.9.1 — рабочий выбор для чистого Dart.**
Полный порт Bouncy Castle, весь криптокод выполняется в процессе приложения.

## Границы API pointycastle 3.9.1 (проверено пробами)

| Что | Как на самом деле |
|---|---|
| Импорты | `pointycastle.dart` регистрирует ВСЕ фабрики — без него `SecureRandom` не резолвится |
| Пути | `block/aes.dart`, `block/modes/gcm.dart`, `asn1/primitives/*`, `key_derivators/hkdf.dart` — НЕ `symmetric/*` |
| `ASN1Sequence` | конструктор **именованный** — `ASN1Sequence(elements: [...])` |
| ASN.1 вывод | `encodedBytes` заполняется только после `encode()`, иначе null |
| `ASN1BitString` | конструктор именованный — `ASN1BitString(stringValues: ...)` |
| `ASN1OctetString` | поле называется `octets`, не `stringValues` |
| Парсер | `ASN1Sequence.fromBytes()`, НЕ `fromAsn1Bytes()` |
| `ECDSASigner` | конструктор `([Digest, Mac?])` — второй аргумент включает **RFC 6979** |
| `ECKeyGenerator` | без `ParametersWithRandom` падает: внутри вызывает `SecureRandom()` без имени |
| `FortunaRandom.seed` | seed ровно **32 байта** («can only be used with 256 bits keys») |
| `HKDFKeyDerivator` | `HkdfParameters(ikm, desiredKeyLength, salt, info)` — 4 позиционных |
| PBKDF2 | отдельный `PBKDF2KeyDerivator(mac)`, `Pbkdf2Parameters(salt, iterations, keyLen)` |
| `BigInt.toUnsigned(n)` | возвращает **BigInt**, а не байты — сериализовать самому |
| `ECDSASigner.generateSignature` | возвращает `Signature`; кастовать к `ECSignature(r, s)` |

## GCM: process() уже возвращает тег

`process()` возвращает шифротекст **вместе с 16-байтным тегом** и при
расшифровке САМ проверяет его. Вызов `doFinal()` после `process()` проверяет
тег ВТОРОЙ раз по тем же байтам и всегда бросает исключение на корректном
сообщении. Отдельный MAC не нужен.

## ASN.1 OID: сверять по сырым байтам

`ASN1ObjectIdentifier.fromBytes` в 3.9.1 неверно разбирает многобайтовые
узлы: `0x86 0x48` (это 840) превращает в 72. При этом КОДИРОВАНИЕ правильное
и совпадает с WebCrypto. Поэтому:
- при кодировании — `ASN1ObjectIdentifier([1, 2, 840, 10045, 2, 1])` (узлы)
- при проверке — сравнивать `oid.valueBytes` с байтами `[0x2A, 0x86, ...]`

Не «чинить» свой корректный вывод под баг чужого парсера: чужие ноды должны
читаться у нас.

## SPKI для EC собирать вручную

pointycastle не сериализует EC-ключи в SPKI/PKCS#8. Структура P-256:
```
SEQUENCE { SEQUENCE { OID id-ecPublicKey, OID prime256v1 },
           BIT STRING { 0x00, 0x04, X[32], Y[32] } }
```
Ожидаемая длина SPKI — **91 байт**. ECDSA-подпись в DER — `SEQUENCE{INTEGER r, INTEGER s}`.

## newKeyPairFromSeed ≠ приватный ключ

`newKeyPairFromSeed(d)` прогоняет d через хеш → получится ДРУГОЙ ключ,
подпись не пройдёт проверку. Восстанавливать пару из сохранённых координат.

## Честные ограничения vs Electron

| | Electron | Flutter/Dart |
|---|---|---|
| Приватный ключ в памяти | не извлекаем (WebCrypto extractable:false) | обычные байты, доступны коду процесса |
| На диске | localStorage / keytar | DPAPI / Secret Service / Keychain |

Это ограничение платформы, а не алгоритма. Говорить пользователю прямо;
обещать «полностью безопасно» — врать. SPKI и DER-подписи при этом
совпадают побайтово с WebCrypto, так что перенос между версиями возможен.

## Порядок работы

1. Написать крипто-код
2. `flutter analyze` — ловит несовпадения API
3. `flutter test --reporter expanded` — читать ТЕКСТ исключения
4. Изолированный probe-тест на подозриваемом примитиве (дешевле, чем гадать)

Пустой `Error:` от анализатора не значит «работает». Ловить надо runtime.

## Проверка GUI на этом хосте

Скриншоты НЕ РАБОТАЮТ: сессия Wayland (XDG_SESSION_TYPE=wayland),
`wmctrl` показывает 0 окон, `spectacle -b -n` даёт 8 КБ белого PNG 1920x1080
даже для пустого рабочего стола. Проверять интерфейс скриншотом нельзя —
это не поломка приложения, а поломка захвата в сессии.

Рабочие способы:
• `flutter test` с `testWidgets` — проверяет дерево виджетов, этого достаточно
• запуск бинаря с таймаутом: код 124 означает «работает, не завершился»,
  ненулевой другой код означает падение; лог ловить в файл, а не в stdout
  (pkill в той же команде убивает и собственную оболочку)

## Сеть: три ловушки, найденные при первом прогоне

Все три дают «работает у меня, молчит на других» — и ни одна не видна без
настоящих сокетов.

1. **Рукопожатие уходит в пустоту.** Порядок «отправить, потом выставить
   ready» приводит к тому, что проверка готовности отбрасывает собственное
   сообщение. Состояние выставляется **до** отправки. Симптом: связь есть,
   собеседник не знает, кто мы.
2. **Broadcast-стрим отбрасывает ранние события.** Всё, что пришло до
   подписки, потеряно навсегда. В P2P рукопожатие уходит сразу при attach(),
   а вызывающий подписывается после — рукопожатие пропадало бы без
   возможности повтора. Нужна очередь, а не событие.
3. **Неудачный коннект оставляет недооткрытый сокет.** `close()` на нём
   виснет намертво (тест упирается в таймаут 30 с). Сбрасывать ссылку при
   ошибке подключения и ограничивать `close()` таймаутом.

Плюс правило: `close()`/dispose с таймаутом всегда, иначе неотвечающий сокет
держит приложение на экране выхода.

## Семантика подтверждения в P2P

`delivered` ≠ «ушло в сокет». Подтверждает тот, кто РАЗОБРАЛ конверт и положил
его в переписку. Поэтому в тестах отправка и приём идут **параллельно**:

```
final sending = alice.send(bob, 'текст');
final receiving = bob.receive(link);
await sending;
```

Иначе отправитель ждёт таймаут, а тест падает с внятным, но ложным
«подтверждение не пришло». Это не баг протокола, а несогласованность
теста с моделью доставки.

## Сборка

`flutter build windows` работает ТОЛЬКО на Windows-хосте, `flutter build macos` —
только на macOS. Кросс-сборки нет. На Linux собирать `flutter build linux`.

### Linux: libsecret обязателен для ключей

`flutter_secure_storage` на Linux — это `libsecret` (Secret Service, хранилище
KDE/GNOME Keyring). Без него `flutter build linux` падает на этапе CMake с
`pkg_check_modules ... libsecret-1>=0.18.4` и «Unable to generate build files» —
то есть ДО компиляции Dart, ошибка выглядит не связанной с криптографией.

```bash
sudo apt-get install -y libsecret-1-dev libsecret-tools
```

Проверить наличие: `dpkg -l | grep libsecret`.

Рантайм-требования: запускать нужно в сессии с Secret Service (обычный
графический вход). В голом SSH без шины D-Bus хранилище не откроется — тогда
приложение упадёт на чтении ключей, и это НЕ баг сборки.
