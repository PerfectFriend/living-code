# Telegram topic 252 delivery — slow mode and MTProto sender pitfalls

## Sender
```
~/.hermes/installs/tg-mtproto/venv/bin/python ~/Projects/TGSend/tg_send_file.py <file> "<caption>" -1004431090317 252
```
- Session + api creds: `~/.hermes/secrets/tg_mtproto.env`.
- Voice notes are the default (`TG_VOICE=1`); pass `0` as the flag to send a plain document instead.
- Bot API caps uploads at 50 MB — bigger files go through this MTProto sender.

## Pitfalls

- **Slow mode in topic 252 is ~15 min between messages** (observed 892 s). The sender waits and retries on `SLOW_MODE` — do not kill it, do not fire parallel senders; one message per process run, queue the rest sequentially.
- **Stale sender holds the telethon session sqlite lock** → every new run fails with `OperationalError: database is locked`. Rule: `pkill -f tg_send_file.py` before starting a new send batch.
- A long-running batch can hit `ConnectionError: Cannot send requests while disconnected` mid-loop — rerun the remaining files in a fresh process.
- Verify delivery by the `SENT id=...` line, not by exit code alone.
