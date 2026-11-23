#!/bin/bash
# Днём musician не генерирует, а ставит задания в очередь ~/LivingCode/queue/musician/.
# Ночью очередь разбирает wrapper_night_musician.sh.
set -o pipefail
exec /usr/bin/python3 /home/thomas/LivingCode/scripts/musician_entry.py --project elemental-life --cycle 9999
