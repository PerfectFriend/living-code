# Быстрый парсинг списка твитов (TOP N агентов и т.п.)

Когда твит содержит пронумерованный список (например, "TOP 10 AI agents"), 
а fixupx.com отдаёт full text в `bodyText`, но в одну строку с `\n` — 
используйте этот рецепт для извлечения пунктов по порядку.

## Пример: TOP 10 Open-Source AI Coding Agents

```python
import requests, re
from html import unescape

tweet_url = "https://fixupx.com/DivyanshT91162/status/2092165902708220178"
resp = requests.get(tweet_url, headers={"User-Agent": "Mozilla/5.0"})
html = resp.text

# 1. Извлекаем полный bodyText из JS-скриптов
match = re.search(r'bodyText["\s]*:["\s]*"([^"]+)"', html)
if not match:
    # fallback: meta description (обрезается ~150 симв)
    meta = re.search(r'<meta name="description" content="([^"]+)"', html)
    if meta:
        text = unescape(meta.group(1))
    else:
        text = ""
else:
    text = match.group(1).replace('\\n', '\n').replace('\\"', '"')

# 2. Для списка — парсим пункты по номеру
lines = text.split('\n')
agents = []
for line in lines:
    m = re.match(r'(\d+)\.\s+(.+)', line)
    if m:
        num = int(m.group(1))
        name = re.split(r'\s{2,}| — |:', m.group(2))[0].strip()
        desc = line[len(m.group(0)):].strip() if m else ""
        agents.append({"num": num, "name": name, "desc": desc})

# 3. Или ищем имена по шаблону и извлекаем окружение
known_agents = ["OpenHands", "Cline", "Goose", "Aider", "Continue", 
                "SWE-agent", "OpenCode", "Qwen Code", "Crush", "GPT Engineer"]
for agent in known_agents:
    idx = html.find(agent)
    if idx > 0:
        # Берём кусок HTML вокруг вхождения
        start = max(0, idx - 20)
        end = min(len(html), idx + 400)
        snippet = html[start:end]
        # Очищаем HTML
        clean = re.sub(r'<[^>]+>', ' ', snippet)
        clean = unescape(clean)
        clean = re.sub(r'\s+', ' ', clean).strip()
        print(f"{agent}: {clean}")
```

## Когда fixupx недоступен

Альтернативные прокси (в порядке предпочтения):
1. `https://fxtwitter.com/<username>/status/<id>`
2. `https://api.vxtwitter.com/<username>/status/<id>` (JSON, **text обрезается ~150 симв** — использовать только для метаданных: likes, retweets, date, media URLs)
3. `https://twittreader.com/<username>/<tweet_id>` (RSS/Bot)

⚠️ **Nitter официально офлайн с 24 августа 2026** — X Corp отправил takedown. nitter.net и все инстансы нерабочие.

Если ничего не работает — CDP-браузер через `social-web-research` секцию 2.8.

**Важный питфолл:** `api.vxtwitter.com` поле `text` в JSON — это НЕ полный текст твита, а обрезанная до ~150 символов версия (лимит Twitter API v1.1 для неавторизованного доступа). Для полного текста используйте `fixupx.com` (HTML + JS bodyText) или CDP-браузер.

## Примечание

Метод проверен 26.08.2026 на твите:
`https://x.com/DivyanshT91162/status/2092165902708220178` (TOP 10 AI Coding Agents)
