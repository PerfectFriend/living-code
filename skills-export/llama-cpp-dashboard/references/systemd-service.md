# Systemd Service File for Llama.cpp Dashboard

To run the dashboard automatically on login, install it as a systemd user service.

## Service File Contents

Create `~/.config/systemd/user/llama-dashboard.service` with the following content:

```
[Unit]
Description=Llama.cpp Model Dashboard
After=network.target

[Service]
Type=simple
WorkingDirectory=/home/thomas/models
ExecStart=/usr/bin/python3 /home/thomas/models/dashboard.py
Restart=on-failure
RestartSec=5

[Install]
WantedBy=default.target
```

### Explanation
- `WorkingDirectory`: where the dashboard script lives and where it will look for models.
- `ExecStart`: the command to run the dashboard.
- `Restart=on-failure`: automatically restart if the script crashes.
- `RestartSec=5`: wait 5 seconds before restarting.

## Installation Steps

1. **Ensure the directory exists**:
   ```bash
   mkdir -p ~/.config/systemd/user
   ```

2. **Copy the service file** (you can create it with a text editor or use `cat`):
   ```bash
   cat > ~/.config/systemd/user/llama-dashboard.service << 'EOF'
   [Unit]
   Description=Llama.cpp Model Dashboard
   After=network.target

   [Service]
   Type=simple
   WorkingDirectory=/home/thomas/models
   ExecStart=/usr/bin/python3 /home/thomas/models/dashboard.py
   Restart=on-failure
   RestartSec=5

   [Install]
   WantedBy=default.target
   EOF
   ```

3. **Reload systemd manager configuration**:
   ```bash
   systemctl --user daemon-reload
   ```

4. **Enable the service to start on login**:
   ```bash
   systemctl --user enable llama-dashboard.service
   ```

5. **Start the service immediately**:
   ```bash
   systemctl --user start llama-dashboard.service
   ```

6. **Check status**:
   ```bash
   systemctl --user status llama-dashboard.service
   ```

7. **View logs** (to see startup messages and errors):
   ```bash
   journalctl --user -u llama-dashboard.service -f
   ```

## Management Commands
- Stop: `systemctl --user stop llama-dashboard.service`
- Disable: `systemctl --user disable llama-dashboard.service`
- Restart: `systemctl --user restart llama-dashboard.service`

## Notes
- The service runs under your user account, so it has access to your files and environment.
- If you change the dashboard script or model directory, you may need to restart the service.
- If the service fails to start, check the logs with `journalctl --user -u llama-dashboard.service -n 50`.