# Android Store-Container PoC (DexClassLoader) — 25.08.26

Рабочие артефакты: `/home/thomas/XAudit/PXNode/android-sdk/store-app` (хост),
`/home/thomas/XAudit/PXNode/android-sdk/guest-test` (тестовый гость).
APK: `/home/thomas/ApkExport/ParanoidStore-poc.apk`, `PXGuestTest-poc.apk`.

## Архитектура (подтверждена сборкой)

- Хост = единственное видимое системе приложение (`com.paranoidx.store`)
- Гость — обычный APK, НИКОГДА не устанавливается в систему; лежит в контейнере
  `filesDir/container/guests/<appId>/base.apk`
- Загрузка: `dalvik.system.PathClassLoader(apkPath, libDir, hostClassLoader)`
- Контракт гостя: класс `GuestEntrypoint` с `@JvmStatic fun createGuestView(ctx: Context): View`
  (+ onGuestResume/Pause/Destroy). Хост ищет метод рефлексией по `Context::class.java`.
- Хост принимает ОБА ответа: View (полный UI монтируется в FrameLayout через
  AndroidView-мост Compose↔View) или Int status=0 (PoC-маркер «загружен и исполнился»).

## Грабли сборки (все побиты)

1. **Kotlin object без package** → dex-класс `LGuestEntrypoint;` вместо
   `Lcom/paranoidx/guest/GuestEntrypoint;` — рефлексия хоста не найдёт. Проверять:
   `dexdump -d apk | grep "Class descriptor"`.
2. **Сигнатура метода должна совпадать точно**: `createGuestView(android.content.Context)`,
   не `Any?` и не без параметра. Для компиляции гостю нужен настоящий android.jar —
   собирать его как android application module (minSdk 26), а не plain JVM со стабами.
3. **Compose + AGP 8.5**: нужен плагин `org.jetbrains.kotlin.plugin.compose` той же
   версии, что kotlin.android (2.0.0), плюс `buildFeatures { compose = true }`.
4. **Conflicting import Color**: нельзя импортировать одновременно
   `android.graphics.Color` и `androidx.compose.ui.graphics.Color`.
5. **lateinit var внутри @Composable не присвоить из factory** — использовать
   `remember { AtomicReference<FrameLayout>() }` + `.set()`/`.get()`.
6. **camera/core-ktx версии vs AGP**: camera 1.5.0 требует AGP ≥8.6, core-ktx 1.18
   требует ≥8.9 — при фиксации AGP 8.5 даунгрейдить до camera 1.3.4 / core-ktx 1.13.1.
7. **AGP 9.x требует Gradle ≥9.3.1** — на Gradle 9.1 фиксировать AGP 8.5.0.

## Проверка контракта гостя без устройства

```bash
D=/home/thomas/Android/Sdk/build-tools/35.0.0/dexdump
"$D" -d guest.apk | grep -A2 "'createGuestView'"
# ожидание: type : '(Landroid/content/Context;)...' , access PUBLIC STATIC FINAL
```

Эмулятора на хосте нет (system-images не скачаны); полный прогон — на телефоне
владельца: ParanoidStore-poc.apk ставится, pixsi-v1.apk кладётся в Downloads как
guest-test.apk → кнопка «ИМПОРТИРОВАТЬ ГОСТЯ».

## Связанные файлы

- Протокол конвейера сдачи APK кузницами: `/home/thomas/XAudit/PXStoreExchange/PROTOCOL.md`
  (v1.1: RC-стадия с чисткой кода, тетирование чужой моделью по кругу A→B→C→A,
  accept.sh — автопроверка sha256/permissions/GuestEntrypoint/чистоты,
  фидбек NEXT-VERSION.md P1/P2/P3 → следующая RC).
- Криптослой (E2): EncryptedFile + MasterKey (security-crypto 1.1.0-alpha06),
  StrongBox где есть; importApk расшифровывает на лету.
- Ограничения контейнера: VPN держит только хост (FoxrayVpnService переносится
  наверх), push создаёт хост, нативные либы гостя распаковывать в extracted/
