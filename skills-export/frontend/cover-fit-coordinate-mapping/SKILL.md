---
name: cover-fit-coordinate-mapping
description: Use when inputs must sit exactly on a drawn bg image.
---

# Маппинг координат поверх фона с object-fit: cover

Use when: input fields / labels must sit exactly on elements drawn in a background image, at ANY viewport size.

## Рабочий рецепт (SuperGuard Login V49/V50, подтверждено пользователем)

1. Узнать исходное разрешение картинки (`file x.jpg` / PIL). Все координаты берутся из макета в ЭТОМ разрешении.
2. Считать видимый прямоугольник картинки (content rect) самим, по тем же правилам, что cover у браузера:

```js
const naturalAspect = SRC_W / SRC_H;
const containerAspect = window.innerWidth / window.innerHeight;
let contentX = 0, contentY = 0, contentW, contentH;
if (containerAspect > naturalAspect) {
  // окно ШИРЕ картинки → cover тянет по ШИРИНЕ, режет верх/низ
  contentW = window.innerWidth;
  contentH = contentW / naturalAspect;
  contentY = (window.innerHeight - contentH) / 2; // ОТРИЦАТЕЛЬНЫЙ
} else {
  // окно УЖЕ → тянет по ВЫСОТЕ, режет бока
  contentH = window.innerHeight;
  contentW = contentH * naturalAspect;
  contentX = (window.innerWidth - contentW) / 2;  // отрицательный
}
```

3. Перевод исходных координат в пиксели:

```js
left   = contentX + contentW * (srcX / SRC_W);
top    = contentY + contentH * (srcY / SRC_H);
width  = contentW * (srcW / SRC_W);
height = contentH * (srcH / SRC_H);
```

4. Пересчитывать на mount + `resize`. Контейнеры полей — absolute div'ы с этими left/top/w/h, инпуты внутри на 100%. Фон контейнеров — `transparent` (отладочные красные подложки убирать перед продом).

## PITFALLS (каждый стоил часа отладки)

- **Перепутанные ветки cover** — главная ошибка (V47/V48). При широком окне картинка тянется по ширине, НЕ по высоте. Симптом: поля стабильно смещены вверх/вниз.
- `getBoundingClientRect()` у `<img>` даёт рамку элемента, а не видимую область изображения — для content rect не годится.
- **Верификация деплоя**: красный бейдж `V{n}` в углу, n++ каждый билд. Пользователь должен видеть смену цифры.
- Service worker кэширует старый бандл — разрегистрировать (`getRegistrations().then(r => r.forEach(x => x.unregister()))`) + жёсткое обновление.
- Несколько `npx serve` на :3000 → новые запуски молча уходят на случайные порты, пользователь смотрит старый сервер. Проверять `lsof -i:3000` перед стартом, убивать дубликаты.
- Сверяться с уже работающей страницей того же макета (Onboarding): формулы должны давать идентичные пиксели — это быстрый тест корректности.

## Координаты SuperGuard Login (эталон)

Source 1152×768: Username 525,415 w200 h30; Password 560,470 w120 h30.
Стиль: прозрачный инпут без рамок/фона, Courier New 24px #00ff41, анти-автозаливка `-webkit-box-shadow: 0 0 0 1000px transparent` + `-webkit-text-fill-color`.
