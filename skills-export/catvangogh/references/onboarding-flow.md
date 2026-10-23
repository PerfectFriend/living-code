# Onboarding приложения (CatVanGoghFlutter) — как сделано (22.10.2026, rc.6)

Владелец сформулировал требование прямо: «нет онбординга с созданием аккаунта
для кота. это самое главное». Прежний рецепт («онбординг — это тур + имя,
потому что личность и так создаётся в Bootstrap») оказался неверен: код
создания аккаунта был, но события не было, и со стороны это выглядело как
отсутствие онбординга вообще. **Ключи создаёт первый запуск.**

## Раскладка
- `lib/ui/onboarding_screen.dart` — 5 страниц на `AnimatedSwitcher` (не
  `PageController`) поверх живого неба Ван Гога (`CustomPaint`, бесконечная
  анимация). Страницы: знакомство → имя + значок (с предпросмотром карточки) →
  «Создаём аккаунт кота» (4 видимых шага, настоящий адрес, «Скопировать») →
  «Где лягут картины» (реальный путь + два неудобных факта) → «Позови друга».
- `lib/platform/prefs.dart` — `onboarding_done_v1`, `artist_name_v1`,
  `artist_avatar_v1`; `normalizeName` / `normalizeAvatar` с запасными
  значениями; персистенцию защищать на call sites, не внутри методов.
- `lib/main.dart` — `_BootstrapState._load()`: сначала `_store.load()` (НЕ
  `getOrCreateIdentity`), затем префы; `build()`: `!_loaded` → заставка,
  `_secrets == null || !_onboarded` → `OnboardingScreen`, иначе `_Home(name:,
  avatar:)`. `onDone` отдаёт готовую `IdentitySecrets` наверх — Bootstrap её
  не создаёт заново, иначе адрес переезжает и друзья остаются со старой
  карточкой. `Bootstrap.identityStore` — необязательная инъекция для проверки
  запуска без платформенного канала (в приложении не передаётся).
- Имя и значок доходят до: `PeerSession(myName:)`, `MyCardQrScreen(name:)`,
  `ChatScreen(myAvatar:)` (значок кота в шапке списка диалогов → «Личность»).

## Ловушки (каждая стоила прогона)
1. **«Тур + имя» без видимого создания аккаунта не принимается.** Молчаливая
   генерация выглядит как её отсутствие — показывать шаги и адрес обязательно.
2. **`pumpAndSettle` в тестах онбординга невозможен:** небо анимировано
   бесконечно, «всё успокоилось» не наступит. Держать хелпер
   `_run(tester, {frames})` = цикл `pump(Duration(milliseconds: 60))`.
3. **`find.text(имя)` на странице имени даёт два совпадения** (поле ввода — это
   `EditableText`, плюс заголовок предпросмотра). Проверять предпросмотр через
   `find.widgetWithText(VgTitle, 'Имя')`.
4. **`CircularProgressIndicator` без `value` в статике невидим** — дуга
   нулевой длины, на снимке пункт выглядит пустым. Указывать `value` и
   `backgroundColor`, если индикатор должен читаться и вне анимации.
5. **Звёзды неба просвечивают между буквами** и читаются как мусор под
   абзацем: держать alpha ≤ ~0.3 и десятки точек, а не сотни.
6. **Решение «онбординг или дом» тестировать отдельно** (`test/bootstrap_gate_test.dart`),
   иначе новая ветка остаётся непокрытой; хранилище подставлять конструктором.
7. **Экран «дом» в тестах запуска поднимать нельзя:** `_Home` строит `CatNode`,
   который открывает сокет и пишет рабочие каталоги.
8. **Каждая выдача APK — новый `+N` в версии** (`1.0.0-rc.N+N`): `versionCode`
   обязан расти, иначе установка поверх старой молча не обновит приложение.
9. **Одна сборка APK за раз.** Старая сборка дописывает свой `cp -f` в
   `/home/thomas/apkexport/catvangogh-release.apk` и после того, как её сменила
   новая, а уведомление о ней приходит позже остальных — в apkexport может
   осесть предыдущая версия. После каждой выдачи сверять `md5sum` и
   `aapt2 dump badging` (versionCode) **обоих** файлов — в `apkexport/` и в
   `build/app/outputs/flutter-apk/`. Параллельные `flutter build apk` не пускать.
10. **`git config user.*` в этом репо после переустановки системы пуст** —
   коммит падает с «Author identity unknown». Ставить локально как в истории:
   `DarkPushkin <dark@pushkin.local>`.

## Снимки экранов — `tool/shots/onboarding_shots_test.dart`
Полноценные скриншоты из настоящего рендера Flutter (9 файлов в
`~/.hermes/cache/scratch/cvg_shots/`), запуск вручную:
`flutter test tool/shots/onboarding_shots_test.dart`.
- Файл лежит **вне `test/`**: обычный прогон и CI не должны зависеть от
  системных шрифтов машины. Побочный эффект — анализатор не считает файл
  тестовым и ругается на `setMockInitialValues`
  (`invalid_use_of_visible_for_testing_member`) → `// ignore_for_file:` в шапке,
  иначе `flutter analyze` перестаёт быть чистым.
- **Без подгрузки шрифтов снимок бессмыслен:** в тестовом окружении текст и
  иконки рисуются квадратами. `FontLoader` (из `package:flutter/services.dart`):
  DejaVuSans под именами `Syne` и `Plus Jakarta Sans`,
  DejaVuSansMono под `monospace`, NotoColorEmoji под `Noto Color Emoji`
  (+ `textTheme.apply(fontFamilyFallback: ['Noto Color Emoji'])`),
  MaterialIcons из
  `~/build/flutter/bin/cache/artifacts/material_fonts/MaterialIcons-Regular.otf`.
- Размер экрана телефона: `tester.view.physicalSize = Size(1080, 2340)`,
  `devicePixelRatio = 3`, `addTearDown(tester.view.reset)`.
- Захват: `RepaintBoundary(key:)` вокруг `MaterialApp` → в `tester.runAsync`
  `boundary.toImage(pixelRatio: 2)` → `toByteData(png)` → `writeAsBytesSync`.
- **Ограничение честности снимка:** `AppPaths` в тестах берёт десктопную ветку
  (`/home/thomas/.catvangogh`), поэтому на странице «Где лягут картины» показан
  не телефонный путь. В отчёте это указывать, а не выдавать за экран телефона.
