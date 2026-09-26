# Telegram Inline Keyboard Patterns for Alarm Notifications

## Alarm Notification with Inline Keyboard

The `_send_telegram_alarm` method in `DetectionEngine` sends alarm notifications with inline keyboards for immediate user action:

```python
async def _send_telegram_alarm(self, camera: Camera, frame: np.ndarray, alarm_id: str, match_details: list):
    """Send alarm notification to Telegram via bot with inline keyboard."""
    try:
        from app.services.telegram_bot import get_telegram_bot
        bot = await get_telegram_bot()
        if bot and bot.application:
            # Build caption with match details
            caption = f"🚨 <b>ALARM TRIGGERED</b>\n\n"
            caption += f"📷 <b>Camera:</b> {camera.name}\n"
            caption += f"🕐 <b>Time:</b> {datetime.utcnow().strftime('%H:%M:%S')}\n\n"
            
            if match_details:
                caption += f"<b>Detections:</b>\n"
                for i, m in enumerate(match_details[:3], 1):  # Top 3 matches
                    caption += f"  {i}. {m['class']} ({m['confidence']:.2f}) - color: {m['color_fraction']:.2f}\n"
            
            caption += f"\n🆔 <code>{alarm_id}</code>"
            
            # Send photo with inline keyboard
            import io
            ok, buf = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
            if ok:
                photo_bytes = io.BytesIO(buf.tobytes())
                photo_bytes.seek(0)
                
                keyboard = [
                    [InlineKeyboardButton("✅ Acknowledge", callback_data=f"alarm:ack:{alarm_id}")],
                    [InlineKeyboardButton("🔕 Silence", callback_data=f"alarm:silence:{alarm_id}")],
                    [InlineKeyboardButton("📷 Camera View", callback_data=f"camera:view:{camera.id}")]
                ]
                
                await bot.application.bot.send_photo(
                    chat_id=bot.chat_id,
                    photo=photo_bytes,
                    caption=caption,
                    parse_mode=ParseMode.HTML,
                    reply_markup=InlineKeyboardMarkup(keyboard)
                )
    except Exception as e:
        print(f"[DetectionEngine] Telegram alarm send error: {e}")
```

## Callback Data Patterns

| Button | Callback Data | Handler |
|--------|---------------|---------|
| ✅ Acknowledge | `alarm:ack:{alarm_id}` | `_handle_alarm_ack` |
| 🔕 Silence | `alarm:silence:{alarm_id}` | `_handle_alarm_silence` |
| 📷 Camera View | `camera:view:{camera_id}` | `_handle_camera_view` |

## Handler Routing

In `SuperGuardTelegramBot.handle_callback`:

```python
async def _route_inline_callback(self, query, data: str):
    """Route inline callbacks for alarms and cameras from notifications."""
    if data.startswith("alarm:ack:"):
        alarm_id = data.replace("alarm:ack:", "")
        await self._handle_alarm_ack(query, alarm_id)
    elif data.startswith("alarm:silence:"):
        alarm_id = data.replace("alarm:silence:", "")
        await self._handle_alarm_silence(query, alarm_id)
    elif data.startswith("camera:view:"):
        camera_id = data.replace("camera:view:", "")
        await self._handle_camera_view(query, camera_id)
    else:
        return False
    return True
```

## Handler Examples

```python
async def _handle_alarm_ack(self, query, alarm_id: str):
    """Handle alarm acknowledge callback."""
    try:
        import requests
        from app.core.config import settings
        
        auth_resp = requests.post(
            f"http://{settings.host}:{settings.port}/api/v1/auth/login",
            json={"username": "admin", "password": "BabaYaga#878"}
        )
        token = auth_resp.json()['access_token']
        headers = {'Authorization': f'Bearer {token}'}
        
        resp = requests.post(
            f"http://{settings.host}:{settings.port}/api/v1/sites/00bab373-4b0b-4a82-899b-316b493f0935/alarms/{alarm_id}/ack",
            headers=headers
        )
        
        if resp.status_code == 200:
            await query.edit_message_text(
                f"✅ <b>Alarm acknowledged</b>\n\nAlarm {alarm_id[:8]}... has been acknowledged.",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("🔙 Back to Alarms", callback_data="alarm:list")
                ]])
            )
        else:
            await query.edit_message_text(
                f"❌ Failed to acknowledge alarm: {resp.text}",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("🔙 Back", callback_data="alarm:list")
                ]])
            )
    except Exception as e:
        logger.error(f"Alarm ack error: {e}")
        await query.edit_message_text(
            f"❌ Error: {str(e)}",
            reply_markup=self.build_alarm_menu()
        )
```