#!/bin/bash
# Днём artist не генерирует, а ставит задания в очередь ~/LivingCode/queue/artist/.
# Ночью очередь разбирает wrapper_night_artist.sh.
set -o pipefail
exec /usr/bin/python3 /home/thomas/LivingCode/scripts/artist_entry.py --project elemental-life --cycle 9999
