# SuperGuard Login: маппинг полей поверх object-fit: cover (V47–V52, 2026-08-24)

Рабочая сессия: невидимые поля ввода должны были сесть точно на рамки, нарисованные на фоновом JPG, при любом размере окна. Итог подтверждён пользователем на V49/V50.

## Эталонные данные

- Фон: `onboarding-bg.jpg`, **1152×768** (проверено `file` и PIL; EXIF orientation = None).
- Координаты из макета GIMP (в разрешении источника):
  - Username: x=525, y=415, w=200, h=30
  - Password: x=560, y=470, w=120, h=30
- Стиль полей: полностью прозрачные контейнеры (`background: transparent`, без рамок), текст Courier New, `#00ff41` со свечением `text-shadow: 0 0 8px/16px`.

## Рабочая формула (V49+)

```js
const naturalAspect = SRC_W / SRC_H;              // 1.5
const containerAspect = innerWidth / innerHeight;
let contentX = 0, contentY = 0;
if (containerAspect > naturalAspect) {
  // окно ШИРЕ картинки → cover тянет по ШИРИНЕ, режет верх/низ
  contentW = innerWidth;
  contentH = contentW / naturalAspect;
  contentY = (innerHeight - contentH) / 2;        // ОТРИЦАТЕЛЬНЫЙ
} else {
  // окно УЖЕ → тянет по ВЫСОТЕ, режет бока
  contentH = innerHeight;
  contentW = contentH * naturalAspect;
  contentX = (innerWidth - contentW) / 2;         // отрицательный
}
// перевод исходных координат в экранные:
left   = contentX + contentW * (srcX / SRC_W);
top    = contentY + contentH * (srcY / SRC_H);
width  = contentW * (srcW / SRC_W);
height = contentH * (srcH / SRC_H);
```

Пересчёт на mount + `resize`. Контейнеры — absolute div'ы, инпуты внутри 100%×100%.

Проверка корректности: сверить с уже работающей страницей того же макета (Onboarding, формула через DESIGN_WIDTH/Y_OFFSET) — обе формулы обязаны давать идентичные пиксели (для 1920×1080: username 875,592; password 933,683).

## История багов V47→V52 (каждый пункт — реальный час отладки)

| Версия | Симптом | Причина | Фикс |
|--------|---------|---------|------|
| V47/V48 | Поля стабильно смещены | Перепутанные ветки cover: при широком окне тянули по высоте вместо ширины | Правильные ветки + отрицательный contentY/contentX |
| V48→V49 не виделся | Пользователь видит старую версию | Дубли `npx serve` на :3000 → новые уходят на случайные порты; SW-кэш | `lsof -i:3000`, убить дубликаты, разрегистрировать service worker |
| V49 OK | — | Пользователь подтвердил позиции | — |
| V50 | Красный debug-фон мешал | Отладочная подложка `rgba(255,0,0,.5)` на контейнерах | `background: transparent` перед продом |
| V51 «шрифт не изменился» | Инлайн 16.8px не применился к паролю | CSS-блок содержал `font-size: 24px !important` для обоих полей — !important перебивает инлайн | Удалить font-size из общего CSS, размер задавать инлайново per-field |

## Отключение autofill (Chrome игнорирует одиночный autocomplete="off")

Три слоя:
1. Нейтральные имена полей, не распознаваемые как креды: `name="sg-user"`, `name="sg-pass"` (не username/password/email).
2. `autoComplete="off"` на username, `autoComplete="new-password"` на password.
3. Honeypot: два невидимых поля за экраном (email + password) — браузер autofill'ит их вместо реальных.

Нюанс сообщён пользователю: с выключенным autofill браузер не предлагает сохранение пароля.

## Верификация деплоя

- Красный бейдж `V{n}` фиксированно в углу, `n++` каждый билд — пользователь должен ВИДЕТЬ смену цифры.
- Цепочка проверки: `ls -t dist/assets/Login-*.js` → grep `a={n}` на диске → тот же grep через `curl localhost:3000/assets/<bundle>` → index.html ссылается именно на этот bundle (`grep -o 'index-[^"]*\.js'` затем `Login-[A-Za-z0-9_-]*\.js` внутри него).
