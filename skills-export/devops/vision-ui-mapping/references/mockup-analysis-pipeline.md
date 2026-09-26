# Пайплайн анализа макета: пиксельная структура + vision-LLM

Проверенный конвейер (SuperGuard login/register/dashboard, V47–V64). Vision-модель плохо выдаёт точные координаты — координаты считаем numpy-структурой, vision используем ТОЛЬКО для чтения текста/иконок.

## Шаг 1. Размер и цветовая гамма (PIL)

```python
from PIL import Image
import numpy as np
img = Image.open(path).convert('RGB')
a = np.array(img).astype(int)
h, w, _ = a.shape          # SRC_W x SRC_H для маппинга
r, g, b = a[:,:,0], a[:,:,1], a[:,:,2]
# матрично-зелёный текст:
greenish = (g > 70) & (g > r*1.3) & (g > b*1.2)
gray = a.mean(axis=2)
```

## Шаг 2. Группировка полос

```python
def group(vals, gap=8):
    if not vals: return []
    out = [[vals[0]]]
    for v in vals[1:]:
        if v - out[-1][-1] <= gap: out[-1].append(v)
        else: out.append([v])
    return [(x[0], x[-1]) for x in out]
```

## Шаг 3. Текстовые строки = y-диапазоны зелёного

```python
rows = [y for y in range(h) if greenish[y].sum() > 15]
for (y0, y1) in group(rows, gap=6):
    cols = np.where(greenish[y0:y1+1].any(axis=0))[0]
    # каждый band = строка текста/пункт меню; x-размах даёт ширину надписи
```

Это дало все 10 пунктов сайдбара и поля регистрации с точностью ±3px.

## Шаг 4. Отдельные элементы в блоке (шапка)

Разрывы по колонкам внутри блока (gap=25) отделяют иконку от подписи:

```python
band = greenish[y0:y1+1, 1200:]
cols = np.where(band.any(axis=0))[0] + 1200
elems = group(sorted(set(cols.tolist())), gap=25)
# результат: [(1289,1314)=глобус, (1355,1378)=RU, ...]
```

## Шаг 5. Чтение текста/иконок через NVIDIA vision

Ключ НЕ в `~/.hermes/.env` как пишет старый скилл nvidia-vision-model — рабочая схема:

```python
api_key = [l.split('=',1)[1].strip() for l in open(os.path.expanduser('~/.hermes/.env'))
           if l.startswith('NVIDIA_API_KEY=')][0]
url = 'https://integrate.api.nvidia.com/v1/chat/completions'
payload = {"model": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",   # префикс nvidia/ обязателен!
           "messages": [{"role":"user","content":[
               {"type":"text","text":"Read the exact text..."},
               {"type":"image_url","image_url":{"url":f"data:image/png;base64,{b64}"}}]}],
           "max_tokens": 2000, "temperature": 0.1}
```

Грабли:
- Без префикса `nvidia/` → 404. `nemotron-3-ultra-550b-a55b` из конфига hermes → 404. Работает только `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning`.
- Rate limit 16 запросов → 503 ResourceExhausted; sleep 60–90s между пачками.
- Кропы мелких элементов увеличивать x3 перед отправкой (`crop.resize(...)`).
- Модель отвечает пустотой на «перечисли всё» по большому изображению — читать ПО ОДНОМУ кропу.
- vision_analyze tool может падать 401 AuthError — этот прямой API путь работает.

## Шаг 6. Верификация маппинга

Сверить формулы двух независимых страниц одного макета (Login vs Onboarding): должны давать идентичные пиксели на тестовом разрешении (1920×1080). Расхождение = баг веток cover.
