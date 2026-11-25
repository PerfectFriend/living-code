#!/bin/bash
# Приём заданий в Agency Hub (окно 09:00-03:00): локальные очереди -> POST /api/tasks
set -o pipefail
exec /usr/bin/python3 /home/thomas/LivingCode/orchestration/scripts/agency_hub.py drain
