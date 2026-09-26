---
name: llama-cpp-dashboard-management
description: "Llama.cpp model dashboard with autostart and switching"
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux]
tags: [llama, dashboard, model-management, autostart, flask, systemd]
metadata:
  hermes:
    tags: [llama, dashboard, model-management, autostart, flask, systemd]
    related_skills: [ollama-amd-gpu-deployment, hermes-agent]
---

## When to use
Use when you need to manage Llama.cpp models via a web interface, start/stop models, switch between them, and have the dashboard start automatically on login.

## Steps
1. Locate the models directory (e.g., `/home/thomas/models/ollama_models/`).
2. Ensure you have a model manager script (like `manage_models.py`) that can start the llama.cpp server with a given model.
3. Create a Flask dashboard (`dashboard.py`) that provides:
   - Status endpoint showing if server is running and current model.
   - Endpoints to load, unload, switch models.
   - A simple HTML interface with model selection, generation form.
4. Set up a systemd user service to run the dashboard on startup:
   ```
   [Unit]
   Description=Llama.cpp Model Dashboard
   After=network.target

   [Service]
   Type=simple
   WorkingDirectory=/path/to/models
   ExecStart=/usr/bin/python3 /path/to/models/dashboard.py
   Restart=on-failure
   RestartSec=5

   [Install]
   WantedBy=default.target
   ```
5. Enable and start the service: `systemctl --user daemon-reload && systemctl --user enable llama-dashboard.service && systemctl --user start llama-dashboard.service`.
6. Test the dashboard by accessing `http://127.0.0.1:5000` in a browser, switching models, and generating text.
7. Verify that the underlying llama.cpp server is reachable on its port (default 8080) and responds to `/health` and `/completion`.

## Pitfalls
- Ensure the llama.cpp server binary (`llama-server`) is built and in your PATH or specify full path.
- The dashboard and the llama.cpp server use different ports (dashboard on 5000, llama server on 8080 by default). Do not confuse them.
- If changing the llama server port, update the `SERVER_URL` in the dashboard script.
- The dashboard uses Flask's development server; for production consider using a proper WSGI server, but for personal use it's fine.
- When switching models, the dashboard stops the current server and starts a new one; there may be a brief delay.
- Ensure the systemd service runs under the user that has access to the models directory and can bind to the ports.
- If port 5000 is already in use, either stop the existing process or change the dashboard port.

## References
- See `references/llama-dashboard-session.md` for a transcript of the session where this skill was applied.