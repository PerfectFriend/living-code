# Using Telegram API directly for dedicated bots

Sometimes you want a dedicated Telegram bot (e.g., for report delivery) that is completely isolated from the Hermes gateway. Instead of configuring the Hermes gateway, you can send messages/files directly via the Telegram Bot API using `curl` or any HTTP client.

## Example: Sending a document

```bash
BOT_TOKEN="123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11"
CHAT_ID="143293811"   # or "-1001234567890:42" for a supergroup topic
FILE_PATH="/path/to/report.md"

curl -s -X POST "https://api.telegram.org/bot${BOT_TOKEN}/sendDocument" \
    -F chat_id="${CHAT_ID}" \
    -F document="@${FILE_PATH}"
```

The response includes `ok: true` and a `result` object with `message_id` and `document.file_id`.

## Helper script

See the `GobiShopBotReport` script (located in `/home/thomas/Documents/ObsidianVault/GobiShop/GobiShopBotReport`) which encapsulates this logic and can be called as:

```bash
/home/thomas/Documents/ObsidianVault/GobiShop/GobiShopBotReport /path/to/report.md
```

## Advantages

- No need to touch Hermes gateway configuration or `.env`.
- No risk of interfering with other bots or the main Hermes agent.
- Works even if the Hermes gateway is not running.
- Simple to embed in cron jobs or external scripts.

## Limitations

- Does not benefit from Hermes features like automatic profile switching, delivery confirmations via Hermes logging, or integration with Hermes `send` command.
- You must manage the bot token and chat ID securely (e.g., in a `.env` file restricted to your user).

## When to use

- Dedicated report bots.
- Simple one-way notifications where you don't need to receive commands.
- When you want to keep the bot completely outside the Hermes ecosystem.

## See also

- `references/telegram.md` for configuring a bot via Hermes gateway.
- `references/telegram-moderation.md` for Bot API moderation considerations.