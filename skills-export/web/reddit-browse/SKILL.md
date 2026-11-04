---
name: reddit-browse
description: >
  Reddit browse without login via web_search + web_extract.
version: "1.0"
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags:
      - reddit
      - browse
      - no-login
    related_skills:
      - web_search
      - web_extract
      - x-browse
---

## When to Use

Нужен доступ к Reddit без логина и без кук. Работает для поиска постов и чтения публичного контента.

# Reddit Browser — без логина, без кук

Два рабочих метода, проверенных на практике:

1. **Поиск постов**: `web_search query="site:reddit.com <запрос>"` — находит посты
   с заголовками, описаниями, ссылками и даже фрагментами комментариев.
2. **Чтение полного текста**: `web_extract "<URL>"` — возвращает markdown-версию
   страницы без необходимости входа.

## Рабочий процесс

```bash
# Шаг 1: найти посты
web_search query="site:reddit.com <тема>"

# Шаг 2: прочитать конкретный пост (заменить <URL> на ссылку из шага 1)
web_extract "<URL>"
```

## Ограничения

- Не работает: логин-зависимый контент (закрытые сабреддиты, личные сообщения).
- Некоторые посты могут требовать JS-рендеринга.
- `web_extract` имеет лимит ~15000 символов на страницу.

## Pitfalls

- **Не качайте reddit.com напрямую.** curl/wget на reddit.com возвращает 403 —
  Reddit блокирует небраузерные User-Agent и не залогиненные запросы. Обход
  через web_search (поиск) + web_extract (чтение) — прямой fetch не работает.
- **Jina Reader для Reddit заблокирован.** r.jina.ai для reddit.com возвращает
  403 — не используйте его как обходной путь для этого сайта. web_extract —
  единственный надёжный способ прочитать полный текст поста.
- **web_extract обрезает страницу.** Лимит ~15000 символов на страницу —
  длинные посты с множеством комментариев могут быть неполными. Если нужны
  комментарии, ищите отдельные комментарийные ссылки через web_search
  site:reddit.com.
- **Не ищите куки для Reddit.** Логин-зависимый контент (закрытые сабреддиты,
  личные сообщения) недоступен без учётной записи. Навык работает только с
  публичным контентом.

## Пример

```bash
web_search query="site:reddit.com autonomous AI agent 2026"
# Найти ссылку, например: https://www.reddit.com/r/DeepSeek/comments/1xkg08h/
web_extract "https://www.reddit.com/r/DeepSeek/comments/1xkg08h/deepseek_has_opensourced_again_unveils_super/"
```

## Смежные навыки

- `web_search` — поиск в вебе (встроен в Hermes)
- `web_extract` — чтение веб-страниц (встроен в Hermes)
- `x-browse` — такой же метод для X.com
- `agent-reach` — альтернативный поиск по соцсетям (требует логин для X)
