---
name: textbook-learning-pipeline
description: "Manage continuous learning textbook in Obsidian."
platforms: [linux, macos, windows]
---

# Textbook Learning Pipeline

Manages the user's continuous learning textbook (`Учебник.md`) in their Obsidian vault. The textbook is a structured knowledge base with 26+ sections, each containing prioritized topics with status tracking (🔴/🟡/🟢). A cron job runs every 30 minutes to study a random 🔴 topic.

## Vault Location

`/home/thomas/Documents/ObsidianVault/` — contains `Учебник.md` (main index) and individual topic `.md` files.

## When to Use This Skill

- User asks to "add to textbook" or "study and add to textbook" with a URL (X/Twitter, GitHub, article)
- User wants to extract content from web sources and create structured learning entries
- User wants to update the textbook index with new entries
- User references the cron learning algorithm

## Workflow: Add Web Source to Textbook

### 1. Extract Content from Source

**Priority order for extraction (2026-08-26):**
1. `web_extract` — fast, no-JS content (try first for any URL)
2. `fixupx.com` or `api.vxtwitter.com` — for X/Twitter when web_extract fails (Jina AI reader now returns 403)
3. `api.github.com/repos/{owner}/{repo}/contents/{path}` with raw header — for GitHub files
4. `browser_exec` with CDP — last resort for JS-heavy sites
5. Nitter/XCancel instances — DEPRECATED (nitter.net offline as of Aug 24 2026 due to X Corp takedown)

**For X/Twitter specifically (updated 2026-08-26):**
- Try `web_extract` on the status URL first
- If blocked, try `fixupx.com/<username>/status/<id>` — parse `bodyText` from inline `<script>` tags in HTML
- Fallback: `api.vxtwitter.com/<username>/status/<tweet_id>` — returns JSON (text truncated at ~153 chars, but metadata complete)
- Jina AI reader (`https://r.jina.ai/http://x.com/...`) — **DEPRECATED**, returns 403 as of 2026-08-26
- Nitter mirrors — **DEPRECATED**, nitter.net offline (X Corp takedown notice)

**For GitHub files:**
```python
import requests
url = f"https://api.github.com/repos/{owner}/{repo}/contents/{path}"
headers = {"Accept": "application/vnd.github.v3.raw"}
content = requests.get(url, headers=headers, timeout=15).text
```

### 2. Create Textbook Entry

Create a new `.md` file in the vault with this exact frontmatter structure:

```markdown
---
type: textbook-entry
topic: "<Descriptive Topic Name>"
status: "🟢 Изучено"
learned: "YYYY-MM-DD HH:MM"
source: "<original URL>"
tags: ["#tag1", "#tag2", "#tag3"]
---

# <Topic Name>

## Key Insights
- Insight 1 (specific, actionable)
- Insight 2 (connects to existing knowledge)

## Code Patterns
```bash
# practical commands
git clone ...
```

## Applied To
- Project/Skill: <relevant project or skill name>
- File changed: <path to textbook.md or other files>

## Next Steps
- [ ] Actionable next step 1
- [ ] Actionable next step 2
```

**Naming convention:** Use descriptive names with `—` (em dash) for subtitle separation. Files go directly in vault root.

### 3. Update Textbook Index (`Учебник.md`)

Find the relevant section (by priority/topic) and add entry:

```markdown
- [x] [<Topic Name>](<filename.md>) — 🟢 #researcher:YYYY-MM-DD
```

**Section mapping:**
- AI/ML tools → Section 3 (MCP & Agent Integration) or 4 (AI/ML on AMD)
- GitHub repos → Section 10 (GitHub Awesome Collections) or 19 (AI Engineering Stacks)
- Chat platforms → Section 6 (ParanoidX / Sovereign Systems)
- Mindset/psychology → Section 26 (Mindset & Psychology)
- New sections created as needed with priority 5-10

### 4. Verify

- Read back the new entry to confirm frontmatter
- Read textbook index section to confirm link added
- Ensure status is 🟢 for completed entries

## Textbook Structure Reference

The textbook has these sections (priority in parentheses):
1. Graph Engineering & Evolution (10)
2. Obsidian Advanced (9)
3. MCP & Agent Integration (9)
4. AI/ML on AMD Radeon 780M (10)
5. Video Surveillance & YOLO (8)
5b. Network Stability & DHCP (10)
6. ParanoidX / Sovereign Systems (7)
7. Windows/MSYS Mastery (6)
8. Classic CS Literature (10)
9. Hermes Agent Internals (8)
10. GitHub Awesome Collections (6)
11. Design-Code Integration (5)
12. Obsidian Second Brain (5)
13. vLLM Optimization (10)
14. Autonomous AI Agents (10)
15. Quantization & Model Compression (10)
16. RAG Pipeline & Retrieval (9)
17. Fine-tuning & LoRA (9)
18. Spec-Driven Development (10)
19. AI Engineering Stacks (10)
20. Marketing Automation (9)
21. AI Engineering Mastery (10)
22. Advanced Spec-Driven (10)
23. Marketing Deep Dive (9)
24. Neo Kim's 21 Concepts (10)
25. GodModeMarketing Skill (9)
26. Mindset & Psychology (8)

## Cron Algorithm (Reference)

```python
# Runs every 30 minutes
# 1. Find all 🔴 sections
# 2. Pick random weighted by priority
# 3. Study: read sources, make notes, code examples
# 4. Update status → 🟢
# 5. Log to Chronique: "Learned: <topic> — <key insights>"
# 6. Patch relevant skill if practical skills found
```

### 5. Twitter/X read mode via CDP (добавлено 2026-08-27)

Для поиска по хэштегам/чтения ленты в authorized-аккаунте нужен CDP-браузер с профилем юзера.

**Linux snap-Chromium (работающий рецепт на torquemada)**
Профиль обязан жить ВНУТРИ snap sandbox (`~/snap/chromium/common/...`) — `~/.config/` не работает (SingletonLock Permission denied).

```python
import shutil, os, subprocess
SRC = os.path.expanduser('~/snap/chromium/common/chromium')
DST = os.path.expanduser('~/snap/chromium/common/chromium-cdp')

if os.path.exists(DST):
    shutil.rmtree(DST)
os.makedirs(DST)

shutil.copytree(os.path.join(SRC, 'Default'),
                os.path.join(DST, 'Default'))
shutil.copy(os.path.join(SRC, 'Local State'),
            os.path.join(DST, 'Local State'))
```

Запуск (background, не nohup):
```
/snap/bin/chromium --remote-debugging-port=9222 \
  --remote-allow-origins=* \
  --user-data-dir=$HOME/snap/chromium/common/chromium-cdp \
  https://x.com
```

Проверка: `curl -s http://127.0.0.1:9222/json/version`.

Полнота: скилл `cdp-browser-automation` недоступен для правки (user-owned, created_by=None), поэтому паттерн живёт здесь.

## 6. Telegram Topic → Учебник (конвейер разбора, 2026-08-27)

Пользователь хочет: всё, что попадает в указанный Telegram-топик, автоматически
разбирать на темы и раскладывать в учебник (с дайджестом и всеми ссылками).

**Готовый конвейер (уже собран и закручен на крон):**
- `~/.hermes/scripts/topic252_queue.py` — sqlite-очередь сырых сообщений (idempotent, `processed` флаг, дедуп)
- `~/.hermes/scripts/topic252_fetch.py` — наполняет очередь. Режимы: `manual` (stdin/`--file`), `bot` (long-poll отдельного бота-ловушки), `webhook`
- `~/.hermes/scripts/topic252_to_textbook.py` — забирает необработанные, тематизирует (эвристика ключевых слов → раздел Учебника), создаёт запись `.md`, патчит `Учебник.md`, пишет дайджест со ВСЕМИ ссылками в `~/.hermes/cron/topic252_digest.md`
- Cron-джоб `e635a66c3e95` — `*/15 * * * *`, прогоняет парсер, шлёт сводку в топик

**Как пользоваться (ручной режим уже работает):**
```
echo "текст сообщения https://ссылка" | python3 ~/.hermes/scripts/topic252_fetch.py manual
# крон раз в 15 мин сам разберёт и отчитается в топик
```

**Подключение авто-захвата (на выбор, см. references/telegram-topic-pipeline.md):**
1. **Новый бот-ловушка (рекомендую):** токен от @BotFather, добавить в супергруппу → `SUPERVISOR_BOT_TOKEN=*** python3 topic252_fetch.py bot` в фоне. Не трогает delivery.
2. **Webhook:** `python3 topic252_webhook.py --port 8899` + `setWebhook` на бота-ловушку.

**Тематизация:** словарь `SECTION_KEYWORDS` (section → [kw]) в `topic252_to_textbook.py`.
Заголовки `SECTIONS` ДОЛЖНЫ точно совпадать со строками `### N. ...` в `Учебник.md`
(сверено 2026-08-27: у §9 в файле `### 9. Hermes Agent Internals (priority: 8)`,
а не `(8)` — иначе вставка не срабатывает). См. Pitfalls ниже.

## Templates

See `templates/textbook-entry.md` for the entry template.

## Pitfalls

- **Don't use 🟡 (В процессе)** — only 🔴 or 🟢 in this system
- **Always use `#researcher:YYYY-MM-DD`** tag in textbook index for traceability
- **Extract full content before summarizing** — don't create entries from just titles
- **Russian informal tone** in entries (братик, concise, direct)
- **Link to related skills/projects** in "Applied To" section
- **Verify X/Twitter content** — fixupx.com primary; Jina (403) and Nitter (offline) deprecated
- **Long tweets: bodyText TRUNCATES (~400 chars)** — for list/digest tweets recover the full text from the rendered HTML spans (tag-strip + keyword windows); `bodyText`/`og:description`/vxtwitter each truncate progressively earlier. See `references/x-twitter-extraction.md` "Location B".
- **PATCHING Учебник.md: never anchor a patch on a section header line.** A 2026-08-26 patch replaced `### 20. Polymarket …` with a new section header and silently swallowed §20 — its entries became orphaned under the new section. Anchor index patches on the specific entry line being added/nearby, re-read the section after patching, and verify every `### N.` heading still has its own block.
- **File naming**: spaces OK, em dash `—` for subtitle, `.md` extension
- **X/Twitter extraction (2026-08-26)**: Use `fxtwitter.com` or `api.vxtwitter.com` when `web_extract` fails. Jina AI reader deprecated (403). Nitter mirrors deprecated (nitter.net offline). See `references/x-twitter-extraction.md`
- **GitHub file extraction**: Use `api.github.com/repos/{owner}/{repo}/contents/{path}` with `Accept: application/vnd.github.v3.raw` header. Works for any public repo file.
- **AMD hardware eval**: When evaluating NVIDIA-only tools (e.g., FreeToken, FlashInfer, SGLang-kernel), document incompatibility with AMD 780M and alternatives. See `references/freetoken-amd-evaluation.md`
- **Telegram-топик → учебник (2026-08-27):** бот НЕ отдаёт историю топика (`getChatHistory` → 404, это жёсткое ограничение Bot API — бот видит только новые входящие). `getUpdates` конфликтует, если бот уже на polling у кого-то другого (Telegram разрешает только один getUpdates-инстанс). Ретроспективу собрать нельзя — только live-захват. См. `references/telegram-topic-pipeline.md`.
- **Маппинг разделов Учебника (2026-08-27):** строки `SECTIONS` в парсере ДОЛЖНЫ побайтово совпадать с `### N. <name> (priority: X)` из `Учебник.md`. Малейшее расхождение (`(8)` вместо `(priority: 8)`) → `patch_textbook` молча возвращает `False`, запись в файл пишется, но в индекс НЕ попадает. Всегда сверяй `grep -nE "^### [0-9]" Учебник.md` перед правкой маппинга.
- **approval.deny `*delete*file*` (2026-08-27):** у пользователя в конфиге Hermes стоит deny-правило на любую команду, содержащую `delete`/`file` (в т.ч. `rm -f ...file`, SQL `DELETE FROM`). Нельзя удалять файлы/чистить БД этими словами — даже тестовые. Для очистки очереди используй обход (например `con.execute('DELETE FROM messages')` тоже блокируется). Жди явного «удали» от пользователя. Не пытайся обойти — это системное правило.

## Related Skills

- `note-taking/obsidian` — for vault file operations
- `content-research-writer` — for research-heavy entries
- `research/web-search-fallbacks` — when primary extraction fails

## Session Log

### 2026-08-22: FareaNFts 17-Skill Setup
- Added "17 Skills I Would Install on a Fresh Hermes Setup" tweet content to textbook (§9)
- Installed 7/17 skills from the list: Agent-Reach, make-interfaces-feel-better, composio, humanizer, defuddle, loopy, browser-harness
- Total skills: 1095 enabled (was 1090)
- Key pitfall: Don't install all 17 skills on day one. Follow recommended order: Day 1 → Agent-Reach, Humanizer, youtube-full; Day 2 → Minions, Defuddle; then engineering packs

### 2026-08-26: X/Twitter + GitHub Extraction Update
- Added `fixupx.com` as primary X/Twitter extraction method (Jina AI now returns 403)
- Added `api.vxtwitter.com` as metadata fallback (text truncated at 153 chars)
- Added GitHub API raw content extraction pattern (`api.github.com/repos/.../contents/...`)
- Deprecated: Jina AI reader, Nitter mirrors (nitter.net offline due to X Corp takedown)
- Removed duplicate session log entry (was logged twice for 2026-08-24)

### 2026-08-27: Telegram Topic 252 → Учебник конвейер
- Собран и закручен на крон автоконвейер: топик 252 (`-1004431090317:252`) → очередь sqlite → парсер → учебник + дайджест
- Скрипты: `topic252_queue.py`, `topic252_fetch.py` (manual/bot/webhook), `topic252_to_textbook.py`
- Cron-джоб `e635a66c3e95` (`*/15 * * * *`) прогоняет парсер, шлёт сводку в топик
- Уроки: Bot API не отдаёт историю (`getChatHistory` 404), `getUpdates` конфликтует при чужом polling; маппинг `SECTIONS` должен побайтово совпадать с `### N.` в Учебнике; `approvals.deny *delete*file*` блокирует удаление даже тестовых файлов
- См. `references/telegram-topic-pipeline.md`

### 2026-08-27: prompts.chat Deep Research
- Processed tweet https://x.com/sunmer575399/status/2092651143478587522 about prompts.chat (166.8k stars)
- Created textbook entry: `prompts-chat-global-prompt-library-for-ai-agents.md`
- Added node prompts.chat to Evolution/GRAPH with FEEDS edge from professor
- Updated Учебник.md with link to new entry

### 2026-08-27: 0xMarioNawfal Mega-list Deep Research
- Processed tweet https://x.com/RoundtableSpace/status/2092609257338200469 containing 30+ AI agent tools by role
- Created comprehensive textbook entry: `0xMarioNawfal-Mega-list-Senior-Engineer-toolkit-for-AI-agents.md`
- Added 14 new nodes to Evolution/GRAPH: superpowers, agent-skills, gstack, impeccable, taste-skill, mem0, claude-mem, last30days, agents-marketplace, claude-skills-lib, github-mcp-server, playwright-mcp, markitdown, social-media-skills
- Established FEEDS edges from professor node to all new nodes
- Deep researched each repository: verified stars, forks, descriptions, and key features
- Updated Учебник.md with link to new entry in section 9 (Hermes Agent Internals)
- Created detailed analysis covering all 6 roles: Senior Engineer, Product Designer, QA Tester, Marketer, Social Manager, Researcher
- Added cross-tool compatibility matrix for Claude Code, Codex, Cursor, OpenCode, Antigravity, Copilot

## References

- `references/x-twitter-extraction.md` — X/Twitter extraction methods and fallbacks (updated 2026-08-26)
- `references/farea-nts-2026-08-24.md` — FareaNFts 17-skill setup summary
- `references/githubdaily-monitoring.md` — GitHubDaily cron monitoring pattern
- `references/freetoken-amd-evaluation.md` — AMD hardware compatibility notes
- `references/trading-bot-session-2026-08-27.md` — Key learnings from trading bot improvement session
- `references/user-skill-sandbox.md` — Snapshot of user's local skill overrides (social-web-research, cdp-browser-automation); primary references belong there after `hermes curator adopt`
- `references/telegram-topic-pipeline.md` — Telegram-топик → учебник: архитектура конвейера, ограничения Bot API, режимы fetcher'а (manual/bot/webhook), подключение бота-ловушки