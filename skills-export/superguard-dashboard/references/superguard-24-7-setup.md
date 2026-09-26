# SuperGuard 24/7 Always-On Operation

## Systemd Services

The SuperGuard system uses two systemd services for continuous operation:

### `superguard-api.service` (Port 8080)
- **Purpose**: FastAPI + uvicorn backend with Telegram bot integration
- **Auto-start**: `sudo systemctl enable superguard-api`
- **Restart policy**: `Restart=always` with `RestartSec=5`
- **Security**: Runs as `User=thomas`, `NoNewPrivileges=yes`, `ProtectSystem=strict`
- **Telegram bot**: Auto-started in FastAPI lifespan, initialized with token and chat_id

### `superguard-dashboard.service` (Port 3000)
- **Purpose**: Production React dashboard via `serve -s dist -l 3000`
- **Auto-start**: `sudo systemctl enable superguard-dashboard`
- **Restart policy**: `Restart=always` with `RestartSec=5`
- **Security**: Runs as `User=thomas`, same hardening as API

## 24/7 Guarantees

| Component | Continuous | Recovery |
|-----------|-----------|----------|
| Health monitor | ✅ Every 60 сек | Detects online/offline |
| Frontend repair | ✅ Every 2 мин | MAC → ARP → IP update → test |
| Telegram alerts | ✅ On 3 failed checks | 3-min offline alert |
| Auto-start | ✅ `systemctl enable` | Survives reboot |
| Admin-only control | ✅ `sudo systemctl restart` | Only admin can restart |

## Admin Commands (sudo only)

```bash
# Enable auto-start on boot
sudo systemctl enable superguard-api
sudo systemctl enable superguard-dashboard

# Start services
sudo systemctl start superguard-api
sudo systemctl start superguard-dashboard

# Check status
sudo systemctl status superguard-api
sudo systemctl status superguard-dashboard

# Restart only admin can do
sudo systemctl restart superguard-api superguard-dashboard

# View logs
sudo journalctl -u superguard-api -f
sudo journalctl -u superguard-dashboard -f
```

## Troubleshooting 24/7 Operation

- **Service won't start**: Check `sudo systemctl status superguard-api` for error details
- **API not responding on 8080**: `lsof -i:8080`, check `sudo journalctl -u superguard-api -n 20`
- **Dashboard not loading**: `sudo systemctl status superguard-dashboard`, `sudo journalctl -u superguard-dashboard -n 20`
- **Telegram bot silent**: `sudo journalctl -u superguard-api | grep -i telegram`
- **Auto-repair not triggering**: Verify health monitor polling (every 60 sec) and repair interval (every 2 min)
```