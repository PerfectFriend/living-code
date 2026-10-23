#!/usr/bin/env bash
# Read-only first-pass probe for a broken Linux desktop session.
# Makes no changes; safe to run at any time. Diagnose from its output, then
# follow linux-desktop-session-repair/SKILL.md.
#
# Usage: bash desktop-triage.sh

echo "=== env / session ==="
date
loginctl list-sessions 2>/dev/null || true

# The agent shell is usually NOT the graphical session; point systemd at the
# right user manager or the unit queries below will be wrong.
export XDG_RUNTIME_DIR="/run/user/$(id -u)"
export DBUS_SESSION_BUS_ADDRESS="unix:path=${XDG_RUNTIME_DIR}/bus"
echo "using XDG_RUNTIME_DIR=${XDG_RUNTIME_DIR}"

echo
echo "=== live desktop processes ==="
ps -eo pid,ppid,stat,etime,cmd 2>/dev/null \
  | grep -Ei 'plasmashell|kwin_|kded|ksmserver|startplasma|gnome-shell|mutter' \
  | grep -v grep || echo "(no desktop processes found)"

echo
echo "=== shell unit status ==="
for unit in plasma-plasmashell.service plasma-kwin_wayland.service \
            plasma-ksmserver.service plasma-kded6.service; do
  state=$(systemctl --user is-active "$unit" 2>/dev/null)
  if [ -n "$state" ]; then
    printf '%-34s %s\n' "$unit" "$state"
  fi
done

echo
echo "=== restart counters (0 = settled, no crash loop) ==="
for unit in plasma-plasmashell.service plasma-kwin_wayland.service; do
  line=$(systemctl --user show "$unit" -p NRestarts -p MainPID 2>/dev/null | paste -sd' ' -)
  [ -n "$line" ] && printf '%-34s %s\n' "$unit" "$line"
done

echo
echo "=== recent crash lines (this boot) ==="
journalctl --user -b --no-pager 2>/dev/null \
  | grep -iE 'KCrash|core-dump|SIGSEGV' | tail -15 \
  || echo "(none)"

echo
echo "=== coredump inventory (this boot) ==="
coredumpctl list --no-pager 2>/dev/null | tail -12 || echo "(coredumpctl unavailable)"

echo
echo "=== hint: compare deep frames across ALL entries above ==="
echo "Same deep frames in unrelated apps => shared library, not an app bug."

echo
echo "=== font resolution sanity ==="
if command -v fc-match >/dev/null 2>&1; then
  for fam in sans serif monospace "Noto Color Emoji"; do
    printf '%-18s -> ' "$fam"
    timeout 20 fc-match "$fam" 2>&1
  done
  echo
  echo "cache format supported by system lib:"
  grep -ao '\.cache-[0-9]*' /usr/lib/x86_64-linux-gnu/libfontconfig.so.1* 2>/dev/null \
    | sort -u
  echo "cache formats present in user cache:"
  ls ~/.cache/fontconfig/ 2>/dev/null | sed 's/.*cache-/cache-/' | sort -u
  echo "(a version present in the user cache but NOT supported above = corruption)"
else
  echo "(fc-match not installed)"
fi

echo
echo "=== done (read-only) ==="
