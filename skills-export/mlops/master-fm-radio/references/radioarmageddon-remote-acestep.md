# RadioArmageddonFM на Linux-хосте: музыка удалённо (ACE-Step), голос локально (w420_tts)

Пайплайн радио из репозитория `PerfectFriend/RadioArmageddonFM`, адаптированный под эту машину:
музыкальные подложки генерит ACE-Step на соседнем Windows-ноуте через Tailscale, голос — локальный Qwen3-TTS на GPU.

## Раскладка

- Репо: `~/RadioArmageddonFM` (ветка main, `radio_gen.py` пропатчен).
- Музыка: `ACE_STEP_URL=http://100.124.152.97:8001` (totomoto в Tailscale; дефолт в коде уже этот).
- Голос: локальный w420_tts на `127.0.0.1:8420`, движок qwen3-tts-llamacpp; см. скилл `llamacpp-tts-amd` → `references/w420-tts-server-integration.md`.
- В `radio_gen.py`: `W420_TTS_URL`, `W420_TTS_TOKEN` (или читается из `~/.w420/tts.env`), `W420_VOICE_ID` (иначе первый профиль из `/voices`). `voicebox_speak()` сначала пробует w420_tts, при недоступности — `espeak-ng`.

## Запуск ACE-Step на Windows-ноуте

На ноуте выполнить `scripts/start-acestep-totomoto.ps1` от администратора: открывает порт 8001 в файрволе (netsh) и стартует `acestep.api_server --host 0.0.0.0 --port 8001` с `ACESTEP_INIT_LLM=false` и пустым `PYTHONPATH` (иначе OOM на 6 ГБ VRAM при лирике).

Проверка с Linux-хоста: `curl -s http://100.124.152.97:8001/health`.

## Питфолы удалённого хоста

- Через Tailscale до Windows-ноута проходят только ICMP/ping: SSH(22), RDP(3389), WinRM и порты сервисов снаружи закрыты файрволом, Tailscale SSH на нём не включён. **Удалённо «зайти и запустить» нельзя — ACE-Step стартует вручную на ноуте**, затем доступен по `100.124.152.97:8001`.
- Если `/health` на :8001 молчит — сервис не поднят или файрвол режет; сначала проверяй с самого ноута (`curl localhost:8001/health`), потом через Tailscale-IP.
- Не пинг-понгуй порты nmap'ом по Tailscale-IP: ответы будут "host up, все закрыты" — это файрвол, а не отсутствие хоста.

## Генерация контента

```bash
cd ~/RadioArmageddonFM
python radio_gen.py jingle --voice-text "Вы слушаете Radio Armageddon FM!" --out out/jingle1.mp3
python radio_gen.py ad --text "..." --style "dark psytrance 148bpm" --out out/ad1.mp3
python radio_gen.py newsfeed --text "..." --out out/news1.mp3
```

Сборка (ducking голоса поверх музыки, mp3 192k) — ffmpeg в `radio_gen.py`/`audio_stitcher.py`, локально.
