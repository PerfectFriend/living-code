# Wayland Display Detection

## Problem
Most modern Linux desktop hosts (KDE Plasma, GNOME) run Wayland, not X11. `DISPLAY` environment variable is empty or unset. Tauri apps need `WAYLAND_DISPLAY` to create windows.

## Detection
```bash
# List Wayland sockets
ls /run/user/$(id -u)/wayland-*

# Typical output:
# /run/user/1000/wayland-0

# Set display
export WAYLAND_DISPLAY=wayland-0
```

## X11 Fallback
If X11 is available via Xwayland:
```bash
DISPLAY=:0
XAUTHORITY=/run/user/$(id -u)/xauth_*
```

## In .desktop files
```ini
Exec=sh -c 'export WAYLAND_DISPLAY=wayland-0; /path/to/app'
```

## In Launch Scripts
```bash
if [ -z "${WAYLAND_DISPLAY:-}" ]; then
    for wl in /run/user/$(id -u)/wayland-*; do
        if [ -S "$wl" ]; then
            export WAYLAND_DISPLAY=$(basename "$wl")
            break
        fi
    done
fi
```