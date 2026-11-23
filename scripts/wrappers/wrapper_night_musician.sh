#!/bin/bash
# Ночной Музыкант: --script в кроне не поддерживает аргументы (это путь, а не команда),
# поэтому аргументы живут здесь.
set -o pipefail
# Окно генераций: ночью 03:00-09:00, когда модели простаивают
export NIGHT_START=3 NIGHT_END=9
exec /usr/bin/python3 /home/thomas/LivingCode/scripts/musician_entry.py --project elemental-life --cycle 9999 --force
