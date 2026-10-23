#!/usr/bin/env bash
# Create (or update) a local service account with sudo rights.
# Idempotent: safe to re-run to reset the password and groups.
#
# Run as root via whichever route the user approved:
#   sudo bash create-service-account.sh <user> [extra groups...]
#   docker run --rm -v /:/host alpine:3 chroot /host /bin/bash /home/<me>/create-service-account.sh <user>
#
# The password is NEVER taken as an argv (visible in ps). It comes from
# $PXNODE_PASSWORD, or from an interactive prompt when that is unset and a
# terminal is available.
#
# Intentionally does NOT touch sshd: remote-access setup is a separate scope
# and belongs to whoever owns the host's service policy.
set -euo pipefail

PXUSER="${1:?usage: create-service-account.sh <user> [extra groups...]}"
shift
PXGROUPS="sudo ${*:-}"

if [ "$(id -u)" -ne 0 ]; then
  echo "ERROR: must run as root (uid 0), got $(id -u)" >&2
  exit 1
fi

if command -v getent >/dev/null && getent passwd "$PXUSER" >/dev/null; then
  echo "User $PXUSER already exists - updating password and groups"
else
  useradd -m -s /bin/bash "$PXUSER"
  echo "Created $PXUSER"
fi

# --- password -------------------------------------------------------------
if [ -n "${PXNODE_PASSWORD:-}" ]; then
  printf '%s:%s\n' "$PXUSER" "$PXNODE_PASSWORD" | chpasswd
  echo "Password set from \$PXNODE_PASSWORD"
elif [ -t 0 ]; then
  # Read twice so a typo does not silently produce an unreachable account.
  read -r -s -p "Password for $PXUSER: " p1; echo
  read -r -s -p "Repeat: " p2; echo
  [ "$p1" = "$p2" ] || { echo "ERROR: passwords do not match" >&2; exit 1; }
  [ -n "$p1" ] || { echo "ERROR: empty password refused" >&2; exit 1; }
  printf '%s:%s\n' "$PXUSER" "$p1" | chpasswd
  unset p1 p2
  echo "Password set interactively"
else
  echo "ERROR: no password source. Set PXNODE_PASSWORD, or run with a TTY." >&2
  exit 1
fi

# --- password ageing ------------------------------------------------------
# Without an explicit age, some images force a change on first login, which
# makes the account unreachable for the very automation it was made for.
chage -M 99999 "$PXUSER" 2>/dev/null || echo "warn: chage unavailable, ageing not set"

# --- groups ---------------------------------------------------------------
for g in $PXGROUPS; do
  getent group "$g" >/dev/null || { echo "ERROR: no such group: $g" >&2; exit 1; }
  usermod -aG "$g" "$PXUSER"
done
# An account whose shell is not listed in sudoers' secure path cannot escalate.
usermod -s /bin/bash "$PXUSER"

# --- verify ---------------------------------------------------------------
echo
echo "Verification:"
id "$PXUSER"
getent passwd "$PXUSER"
if [ -r /etc/shadow ]; then
  shadow_field=$(grep "^$PXUSER:" /etc/shadow | cut -d: -f2)
  case "$shadow_field" in
    ''|'!'|'*'|'!!')
      echo "FAIL: shadow entry has no usable password hash: '${shadow_field:-empty}'" >&2
      exit 1
      ;;
    *)
      echo "OK: shadow password hash present (prefix ${shadow_field%%\$*}\$)"
      ;;
  esac
fi
chage -l "$PXUSER" 2>/dev/null | head -3 || true
echo
echo "DONE. Still required separately if the account must be reachable remotely:"
echo "  - openssh-server installed and enabled"
echo "  - a listener on :22 (ss -tlnp | grep ':22')"
echo "  - key-based auth preferred over the password above"