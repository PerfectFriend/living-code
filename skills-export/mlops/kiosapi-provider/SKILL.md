---
name: kiosapi-provider
description: Use when wiring kiosapi.com into Hermes.
---

# KiosAPI как custom endpoint в Hermes

OpenAI-совместимый провайдер, 34 модели, base_url `https://kiosapi.com/v1`.
Подключён как `providers.kiosapi` (modern mapping form, не legacy
`custom_providers` list). Ключ в `.env` как `KIOSAPI_API_KEY`, в конфиге только
`key_env` — сам ключ в YAML не дублируется.

```yaml
providers:
  kiosapi:
    name: KiosAPI
    base_url: https://kiosapi.com/v1
    key_env: KIOSAPI_API_KEY
    api_mode: chat_completions
    model: qwen3.8-flash-free
    context_length: 65536
    reasoning_effort: medium
```

Проверка, что Hermes видит провайдера:
`get_compatible_custom_providers()` из `hermes_cli.config_providers`.

## Грабля: reasoning_effort

KiosAPI принимает **только** `xhigh` (дефолт), `medium`, `low`. Глобальный
`model.reasoning_effort: high` вызывает:

```
Unexpected reasoning effort high. Supported types are xhigh (default), medium, and low.
```

Два нерабочих пути, проверены:
- `providers.<name>.reasoning_effort` — не применяется, глобальное значение
  перекрывает профиль провайдера (у профиля `custom` дефолт `medium`, но он
  срабатывает только когда глобальное НЕ задано)
- `model.reasoning_overrides` — неверный путь

**Рабочий путь — `agent.reasoning_overrides`**, единственная секция, которую
читает `resolve_reasoning_config` в `hermes_constants.py`:

```bash
hermes config set agent.reasoning_overrides '{"qwen3.8-flash-free":"medium", ...}'
```

Ключ — **bare model name**, без префикса провайдера. Синтаксис толерантен к
dots/dashes. «First match wins»; при отсутствии глобального значения
используется профиль провайдера.

Разово для одного запуска: флаг `--reasoning medium`.

Проверено 2 октября 2026: с оверрайдами в `agent:` ответ 7 сек, без них
19 сек и отказ. Tool use — 22 сек, 4 вызова.

## Полный список моделей в меню (обязательно!)

Без ключа `models:` провайдер показывает в меню **одну** модель — ту, что в
`model:`. `discover_models` по умолчанию True, но живое обнаружение не
подхватывает каталог, поэтому список надо объявить явно:

```bash
curl -s https://kiosapi.com/v1/models -H "Authorization: Bearer $KIOSAPI_API_KEY" \
  | python3 -c "import json,sys; print(json.dumps([m['id'] for m in json.load(sys.stdin)['data']]))" > /tmp/m.json
hermes config set providers.kiosapi.models "$(cat /tmp/m.json)"
```

Формат принимается `["a","b"]` — это разбирает `_declared_model_ids`
(hermes_cli/model_switch.py). Проверка, что меню увидело список:
`_named_custom_provider_catalogs()` из `acp_adapter.model_catalog` —
возвращает кортежи `(slug, name, [(model_id, ""), ...])`.

**Список растёт между запросами:** 34 модели при первом обращении, 38 при
втором. KiosAPI пополняет каталог. Перед `config set` фетчить заново.

Заодно на каждую модель нужен оверрайд, иначе 400 от reasoning_effort:
`hermes config set agent.reasoning_overrides "$(python3 -c '...' из списка)"`.

## Модели (проверены 2-3 октября 2026)

38 в списке, включая: `grok-4.7-free` (✅ отвечает), `grok-4.5-free`,
`glm-5.3-free`, `gpt-5.6-luna-free`, `qwen3.8-27b-free`,
`deepseek-v4-flash-free`, `space-bunny-alpha`, `north-mini-code`.
Проверены в чате с `reasoning_effort: medium`: `qwen3.8-flash-free`,
`glm-5.3-flash-free`, `grok-4.7-free`, `step-3.7-flash`.
`kimi-k3-free` вернул не-JSON (проверять curl'ом перед использованием).
Пометка `-free` ≠ гарантия бесплатности — смотреть `usage` в ответе.

## Шум в выводе

`unknown config keys ignored: reasoning_effort` — безобидно: это поле не
читается для custom-провайдера, работает только `agent.reasoning_overrides`.
Ключ можно оставить пустым или убрать.

## Грабли в конфиг-инструментах Hermes

- `hermes config set a.b.c '{}'` пишет JSON как YAML-строку в некоторых
  секциях — проверять результат `grep`, а не доверять сообщению «✓ Set»
- ключи, которых нет в DEFAULT_CONFIG, не проходят валидацию — секцию
  (`agent:` vs `model:`) смотреть в коде, а не угадывать
- сообщение `unknown config keys ignored: type` в выводе — безобидный шум