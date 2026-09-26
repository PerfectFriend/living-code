# PX-конвейер: живые пополнения из сессии 2026-08-26

Дополнение к pxstore-exchange-protocol-v11.md. Эти находки — из реальной
обкатки PoC-гостя (guest-test + store-app) на реальном SDK.

## Вёрстка контракта — три реальные ошибки, которые ты НЕ найдёшь глазами

1. **dexdump — единственный источник истины о FQN класса.**
   Файл гостя `com/px/guest/GuestEntrypoint.kt` БЕЗ строки `package com.px.guest`
   dex-ится как `LGuestEntrypoint;` (default package!). Сам `loadClass
   ("com.px.guest.GuestEntrypoint")` в хосте падает ClassNotFoundException.
   Правило приёмщика: проверять dex, не путь:
   `dexdump -d guest.apk | grep "Class descriptor.*GuestEntrypoint"` — должен
   найти класс С ПАКЕТОМ.

2. **Signature drift гостя:** Host ждёт `(Context)View`, кузня иногда пишет
   `(): Int`. Оба допустимы в PoC, но хост ДОЛЖЕН принимать обе ветки:
   `method.invoke(null, activity)` → `when (result) { is View -> mount;
   is Int -> log status; else -> reject }`.
   В проде V1 контракт фиксируется на View.

3. **Manifest гостя остаётся пустым.** Права нельзя брать, activity нельзя
   регистрировать. Легальный AndroidManifest гостя:
   ```xml
   <application android:label="PX Guest" android:allowBackup="false"/>
   ```
   Любой extra-permission у сдачи = автоматический REWORK через accept.sh.

## Замечания приёмщика за 25-26.08

- Приёмщик обязан сам загонять guest-APK в `apkanalyzer manifest permissions`
  и считать uses-permission. На слово кузнице не верить даже когда она «моя».
- Тестовый прогон контейнера на телефоне пророка ДОЛЖЕН быть по готовому
  пошаговому рецепту: где взять магазин-APK, куда положить гость-APK
  (Downloads/guest-test.apk), какая кнопка его импортирует.
  Это НЕ «очевидно» — рецепт входит в TASK.md, иначе тетировка тормозит
  днями.

## E2 дополнение (26.08): зашифрованный контейнер поверх PoC

- **Гость теперь живёт как `.enc`** (`base.apk.enc` через EncryptedFile
  AES256-GCM). Запуск: `decryptToTemp()` → plaintext в `ctx.cacheDir` с
  `deleteOnExit()` → PathClassLoader по temp-пути. Plaintext живёт секунды,
  никогда в container dir.
- **Fallback обязателен:** хост должен уметь и `.enc`, и legacy plain
  `base.apk` — старые PoC-гости не перешифровываются автоматически.
- **ContainerManager vs CryptoContainer:** не дублируй guestDir —
  CryptoContainer.guestDir делегирует ContainerManager.guestDir, иначе
  два разных дерева каталогов.
- **Gradle deps:** security-crypto 1.1.0-alpha06 добавлять В ЕДИНСТВЕННЫЙ
  существующий `dependencies {}` блок; второй блок в KTS молча перебивает
  первый при парсинге части конфигураций.

## Дедлок-урок из PXNode (тот же класс багов)

Go-мьютекс НЕ реентерабельный: `Restart() { mu.Lock(); Stop(); Start(); }`
дедлочится навсегда, если Stop/Start берут тот же mu. Паттерн:
`mu.Unlock(); defer mu.Lock()` ПЕРЕД делегированием во внутренние методы,
или вообще без мьютекса на уровне обёртки (делегируй атомарно).
Коммит a1c3d1d (PXNode tor.go) — живой пример.
