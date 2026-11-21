#!/bin/bash
# LV-promote-check — ежечасная проверка конвейера: готово → CompleteProjects + следующий из очереди.
# 21.11.2026: раньше стадия промоушена отсутствовала — проекты не выпускались никогда.
set -o pipefail
cd /home/thomas/LivingCode
/usr/bin/python3 /home/thomas/LivingCode/orchestration/scripts/promote_check.py --apply
