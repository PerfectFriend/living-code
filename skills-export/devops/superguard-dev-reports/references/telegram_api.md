# Telegram Bot API Reference for SuperGuard

## Core Methods for Alerts

### sendMessage
Send text messages with optional formatting.
```
POST https://api.telegram.org/bot<token>/sendMessage
Parameters:
- chat_id (Integer or String): Unique identifier for target chat
- text (String): Message text (0-4096 characters)
- parse_mode (String): Formatting mode ('MarkdownV2', 'HTML', or leave empty)
- disable_web_page_preview (Boolean): Disable link previews
- disable_notification (Boolean): Send silently
- reply_to_message_id (Integer): Reply to specific message
- reply_markup (InlineKeyboardMarkup): Custom keyboard
```

### sendPhoto
Send photos with optional caption.
```
POST https://api.telegram.org/bot<token>/sendPhoto
Parameters:
- chat_id (Integer or String): Target chat
- photo (InputFile or String): Photo to send (file_id, URL, or upload)
- caption (String): Photo caption (0-1024 characters)
- parse_mode (String): Formatting for caption
- reply_to_message_id (Integer): Reply to specific message
```

### editMessageMedia
Update existing media message (used for live frame updates).
```
POST https://api.telegram.org/bot<token>/editMessageMedia
Parameters:
- chat_id (Integer or String): Target chat
- message_id (Integer): Message to edit
- media (InputMedia): New media content
- reply_markup (InlineKeyboardMarkup): New keyboard
```

## Formatting Rules

### MarkdownV2
Escape these characters: `_ * [ ] ( ) ~ ` > # + - = | { } . !`
Use `_text_` for italic, `*text*` for bold, `__text__` for underline, `~text~` for strikethrough, `||text||` for spoiler.

### HTML
Allowed tags: `<b>`, `<strong>`, `<i>`, `<em>`, `<u>`, `<ins>`, `<s>`, `<strike>`, `<del>`, `<span>`, `<tg-spoiler>`, `<a>`, `<code>`, `<pre>`

## Rate Limits
- 30 messages per second per bot
- Broadcast limits: 20 messages per minute to same group
- Exceeding limits returns 429 error with retry_after header

## Error Handling
Common error codes:
- 401: Unauthorized (invalid token)
- 403: Forbidden (bot not in group or insufficient rights)
- 400: Bad Request (invalid parameters)
- 429: Too Many Requests (includes retry_after)
- 502: Bad Gateway (temporary)

## SuperGuard Specific Usage
In detection_engine.py:
- Use sendMessage for text alerts with buttons
- Use sendPhoto for initial alarm frame with caption
- Use editMessageMedia to update live frame every SG_UPDATE_EVERY seconds
- Use deleteMessage to remove old messages when resolving alarm

See Bot API docs: https://core.telegram.org/bots/api