# Per-profile (multi-bot) gateway setup

Hermes runs one gateway instance per profile. Each profile is isolated under
`<hermes_home>/profiles/<name>/` with its own `.env`, `config.yaml`, `state.db`,
`gateway_state.json`, and `logs/`. `hermes gateway list` shows every profile and
its running state. The global `<hermes_home>/.env` only governs the `default`
profile's gateway — it does NOT affect other profiles.

## Verification recipe (real checks, no guessing)

1. **Token validity / bot identity**
   ```bash
   curl -s https://api.telegram.org/bot<TOKEN>/getMe
   # → {"ok":true,"result":{"id":...,"is_bot":true,"username":"<BOTNAME>_bot"}}
   ```
2. **Gateway running per profile**
   ```bash
   hermes gateway list
   # → ✓ godmodecoder  — PID ...
   ```
3. **Connection state** (read the profile's state file, not the global one):
   ```bash
   cat <hermes_home>/profiles/<name>/gateway_state.json
   # → "platforms":{"telegram":{"state":"connected","error_code":null,...}}
   ```
4. **Log signature**
   ```bash
   grep -E "telegram connected|set_my_commands OK" \
        <hermes_home>/profiles/<name>/logs/gateway.log
   # → ✓ telegram connected
   # → set_my_commands OK for scope BotCommandScopeDefault (60 cmds)
   ```

## Gotcha: global vs per-profile `.env`
With multiple profiles, the profile's gateway reads `<hermes_home>/profiles/<name>/.env`.
Editing the GLOBAL `<hermes_home>/.env` changes nothing for that profile's bot.
Always write `TELEGRAM_BOT_TOKEN` into the profile's own `.env`.

## Quick setup for a new profile + bot
```bash
hermes profile create <name> --clone default   # scaffold config/skills
# then edit <hermes_home>/profiles/<name>/.env:
#   TELEGRAM_BOT_TOKEN=<token>
#   TELEGRAM_ALLOWED_USERS=<numeric id>
#   TELEGRAM_HOME_CHANNEL=<numeric id>
#   TELEGRAM_HOME_CHANNEL_THREAD_ID=<optional topic id>
hermes gateway restart                         # restarts active profile's gateway
hermes gateway list                            # confirm ✓ <name>
```
