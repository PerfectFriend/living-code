#!/bin/bash
# Backup script for SuperGuard project to USB
# Based on /home/thomas/SuperGuard/scripts/backup-to-usb.sh from project context

SOURCE_DIR="/home/thomas/SuperGuard"
BACKUP_MOUNT="/run/media/$USER/SIMPLEX-USB/Projects/isle/simplex-node"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="$BACKUP_MOUNT/superguard-backup-$TIMESTAMP"

echo "Starting SuperGuard backup to USB..."
echo "Source: $SOURCE_DIR"
echo "Backup destination: $BACKUP_DIR"

# Check if USB is mounted
if [ ! -d "$BACKUP_MOUNT" ]; then
    echo "Error: USB not mounted at $BACKUP_MOUNT"
    echo "Please ensure the USB drive is mounted and try again."
    exit 1
fi

# Create backup directory
mkdir -p "$BACKUP_DIR"

# Copy project files, excluding unnecessary ones
rsync -av --progress \
    --exclude='node_modules/' \
    --exclude='web-dashboard/dist/' \
    --exclude='.git/' \
    --exclude='__pycache__/' \
    --exclude='*.pyc' \
    --exclude='.env' \
    --exclude='.hermes/' \
    --exclude='evolution_backups/' \
    --exclude='*.log' \
    "$SOURCE_DIR/" "$BACKUP_DIR/"

# Verify backup
if [ $? -eq 0 ]; then
    echo "Backup completed successfully!"
    echo "Backup size: $(du -sh "$BACKUP_DIR" | cut -f1)"
else
    echo "Backup failed!"
    exit 1
fi