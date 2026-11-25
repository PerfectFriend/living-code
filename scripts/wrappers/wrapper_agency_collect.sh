#!/bin/bash
# Сбор результатов Agency Hub в 09:00: новые изделия -> ~/LivingCode/agency/results,
# аудиты -> ~/LivingCode/reports
set -o pipefail
exec /usr/bin/python3 /home/thomas/LivingCode/orchestration/scripts/agency_hub.py collect
