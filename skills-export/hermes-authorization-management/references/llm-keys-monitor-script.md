# LLM Keys Monitor Script

This script monitors `/home/thomas/Documents/ObsidianVault/LLM-API-KEYS.md` for changes.
When the file changes (based on SHA256 hash), it extracts new API keys and adds them to Hermes authorization.
It sends notifications via Hermes to Telegram about added keys and any errors.

## Script Location
`/home/thomas/.hermes/scripts/monitor_llm_keys.sh`

## Key Features
- Hash-based change detection (SHA256)
- Extracts keys with patterns: `nvapi-`, `sk-`, `gsk_`, `AQ.`
- Filters out redacted/invalid keys (containing quotes, spaces, parentheses, or the word "redacted")
- Determines provider by key prefix:
  - `nvapi-*` → nvidia
  - `sk-*` → opencode-zen
  - `gsk_*` → groq-api (handled as openai-api)
  - `AQ.*` → google-ai-studio (handled as openai-api)
- Adds keys with timestamp-based labels
- Sends Telegram notifications for each added key and a summary
- Maintains state of already-added keys to prevent duplicates
- Runs via cron every 6 hours (0 3,9,15,21 * * *)

## Script Content
```bash
#!/bin/bash
# Монитор файла LLM-API-KEYS.md
# Если файл обновился, добавляет новые ключи в авторизацию Hermes и отправляет отчёты через hermes send

KEYS_FILE="/home/thomas/Documents/ObsidianVault/LLM-API-KEYS.md"
HASH_FILE="/home/thomas/.hermes/keys/llm_keys_hash.txt"
STATE_FILE="/home/thomas/.hermes/keys/llm_keys_added.txt"

mkdir -p /home/thomas/.hermes/keys/

# 1. Проверяем существование файла с ключами
if [ ! -f "$KEYS_FILE" ]; then
    echo "Ошибка: файл $KEYS_FILE не найден" >&2
    exit 1
fi

# 2. Вычисляем хеш файла
current_hash=$(sha256sum "$KEYS_FILE" | cut -d' ' -f1)

# 3. Читаем предыдущий хеш
prev_hash=""
if [ -f "$HASH_FILE" ]; then
    prev_hash=$(cat "$HASH_FILE")
fi

# 4. Сравниваем хеши
if [ "$current_hash" == "$prev_hash" ]; then
    #echo "Файл не изменился. Новых ключей нет."
    exit 0
fi

echo "Файл изменился. Обрабатываем новые ключи..."

# 5. Читаем уже добавленные ключи
declare -A added_keys
if [ -f "$STATE_FILE" ]; then
    while IFS= read -r key; do
        added_keys["$key"]=1
    done < "$STATE_FILE"
fi

# 6. Парсим файл и определяем текущего провайдера
current_provider=""
new_keys=()
redacted_count=0
while IFS= read -r line; do
    # Пропускаем пустые строки и комментарии
    [ -z "$line" ] && continue
    [[ "$line" =~ ^# ]] && continue

    # Определяем провайдера по заголовку секции
    if [[ "$line" =~ [Nn]vidia ]] && [[ "$line" =~ api ]] && [[ "$line" =~ key ]]; then
        current_provider="nvidia"
        continue
    fi
    if [[ "$line" =~ [Oo]pencode ]] && [[ "$line" =~ api ]] && [[ "$line" =~ key ]]; then
        current_provider="opencode-zen"
        continue
    fi
    if [[ "$line" =~ [Gg]roq ]]; then
        current_provider="groq-api"
        continue
    fi
    if [[ "$line" =~ [Gg]oogle ]] && [[ "$line" =~ ai ]] && [[ "$line" =~ studio ]]; then
        current_provider="google-ai-studio"
        continue
    fi

    # Извлекаем потенциальный ключ (первое слово)
    potential_key=$(echo "$line" | awk '{print $1}')
    # Если строка не выглядит как ключ, пропускаем
    case "$potential_key" in
        nvapi-*|sk-*|gsk_*|AQ.*)
            key="$potential_key"
            # Отсеиваем ключи, содержащие недопустимые символы (например, кавычки, скобки, пробелы, слово redacted)
            if [[ "$key" =~ [^a-zA-Z0-9._-] ]] || [[ "$key" =~ [Rr][Ee][Dd][Aa][Cc][Tt][Ee][Dd] ]]; then
                ((redacted_count++))
                continue
            fi
            # Определяем провайдера по формату ключа
            case "$key" in
                nvapi-*)
                    key_provider="nvidia"
                    ;;
                sk-*)
                    key_provider="opencode-zen"
                    ;;
                gsk_*)
                    key_provider="groq-api"
                    ;;
                AQ.*)
                    key_provider="google-ai-studio"
                    ;;
            esac
            ;;
        *)
            # Не ключ, пропускаем
            continue
            ;;
    esac

    # Проверяем, был ли ключ уже добавлен
    if [ -z "${added_keys[$key]}" ]; then
        new_keys+=("$key_provider:$key")
        added_keys["$key"]=1
    fi
done < "$KEYS_FILE"

if [ $redacted_count -gt 0 ]; then
    echo "Обнаружено $redacted_count redacted/невалидных ключей, они будут пропущены."
fi

# 7. Добавляем новые ключи в Hermes
added_count=0
failed_count=0
for entry in "${new_keys[@]}"; do
    provider="${entry%%:*}"
    key="${entry#*:}"

    if hermes auth add "$provider" --api-key "$key" --label "llm-key-$(date +%s)" 2>/dev/null; then
        #echo "Добавлен ключ для $provider"
        added_count=$((added_count + 1))
        echo "$key" >> "$STATE_FILE"
        # Отправляем уведомление в Telegram о добавленном ключе через hermes send
        msg="🔑 Новый ключ добавлен в Hermes
Провайдер: $provider
Ключ (префикс): ${key:0:12}...
Время: $(date '+%Y-%m-%d %H:%M:%S')"
        hermes send --to telegram "$msg" >/dev/null 2>&1
    else
        #echo "Не удалось добавить ключ для $provider"
        failed_count=$((failed_count + 1))
    fi
done

# 8. Сохраняем новый хеш
echo "$current_hash" > "$HASH_FILE"

# Отправляем итоговый отчёт через hermes send
if [ $added_count -gt 0 ] || [ $failed_count -gt 0 ] || [ $redacted_count -gt 0 ]; then
    summary="🔑 LLM Keys Monitor

Статус: файл изменён
Новых ключей добавлено: $added_count
Ошибок: $failed_count
Пропущено redacted: $redacted_count
Время: $(date '+%Y-%m-%d %H:%M:%S')"
    hermes send --to telegram "$summary" >/dev/null 2>&1
fi

echo "Обработка завершена. Добавлено: $added_count, ошибок: $failed_count"
exit 0
```

## Usage
1. Ensure the script is executable: `chmod +x /home/thomas/.hermes/scripts/monitor_llm_keys.sh`
2. Test manually: `/home/thomas/.hermes/scripts/monitor_llm_keys.sh`
3. The cron job "LLM Keys Monitor (every 6h)" runs this automatically.

## Notes
- The script maintains two state files:
  - `llm_keys_hash.txt`: stores the last known SHA256 of the key file
  - `llm_keys_added.txt`: stores a list of keys already added to prevent duplicates
- Telegram notifications are sent to the configured Hermes Telegram bot.
- Redacted keys (those containing «redacted:» or the word "redacted") are counted and skipped.