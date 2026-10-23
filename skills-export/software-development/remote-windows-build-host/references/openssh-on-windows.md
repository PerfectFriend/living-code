# SSH-доступ к Windows-хосту: рецепты

## 1. Диагностика «не подключается»

| Симптом | Что это значит |
|---|---|
| `tailscale ping <host>` → `pong … via <ip>:41641` | путь в tailnet прямой и живой — дело не в VPN |
| `tailscale ping` → `via DERP(...)` | прямого канала нет, трафик идёт через релей: работает, но медленнее |
| все TCP-порты в таймаут при живом `tailscale ping` | на хосте не запущен сервис или блокирует файрвол |
| `ping` не отвечает, `tailscale ping` отвечает | норма для Windows: ICMP закрыт по умолчанию |
| `Permission denied (publickey)` | sshd работает, ключ не принят (права на файл, не тот файл, не тот пользователь) |
| `Connection timed out` | sshd не отвечает — смотреть службу и файрвол на хосте |

Порт-щуп без nmap: `timeout 5 bash -c "cat < /dev/null > /dev/tcp/<ip>/22" && echo open || echo closed`.

## 2. Ключ и конфиг (Linux-сторона)

```bash
ssh-keygen -t ed25519 -N '' -f ~/.ssh/id_ed25519_<host> -C "<user>@<machine>"
ssh-keygen -lf ~/.ssh/id_ed25519_<host>.pub    # отпечаток — показать пользователю
```

```
# ~/.ssh/config
Host <host>
    HostName 100.x.y.z
    IdentityFile ~/.ssh/id_ed25519_<host>
    IdentitiesOnly yes
    ServerAliveInterval 30
    StrictHostKeyChecking accept-new
    # User <логин-на-Windows>   # уточнить у пользователя
```

Публичный ключ отдавать пользователю как текст (ему его вставлять на хосте) плюс
копию в удобный файл (`~/<host>_key.pub`).

## 3. Windows-сторона (PowerShell от администратора)

```powershell
Add-WindowsCapability -Online -Name OpenSSH.Server~~~~0.0.1.0
Set-Service sshd -StartupType Automatic; Start-Service sshd
New-NetFirewallRule -Name OpenSSH-Server-In-TCP -DisplayName 'OpenSSH Server (sshd)' `
  -Enabled True -Direction Inbound -Protocol TCP -Action Allow -LocalPort 22
# без этого правило не применяется к трафику из tailnet:
Get-NetConnectionProfile | Where-Object InterfaceAlias -like 'Tailscale*' |
  Set-NetConnectionProfile -NetworkCategory Private
```

Ключ — в `C:\ProgramData\ssh\administrators_authorized_keys` для админской учётки
(обычный пользователь — `%USERPROFILE%\.ssh\authorized_keys`), затем ACL и перезапуск:

```powershell
Add-Content C:\ProgramData\ssh\administrators_authorized_keys '<публичный ключ>'
icacls C:\ProgramData\ssh\administrators_authorized_keys /inheritance:r /grant "Administrators:F" /grant "SYSTEM:F"
Restart-Service sshd
```

Готовый скрипт, делающий это одним запуском (включая проверку службы, файрвола и
профиля сети) — `~/build/cache/setup-totomoto-ssh.ps1`; переиспользовать как шаблон
для других Windows-хостов, заменив публичный ключ.

## 4. Проверка входа

```bash
ssh -o BatchMode=yes -o ConnectTimeout=10 <host> 'echo OK; whoami; ver'
```

`BatchMode=yes` заставляет ssh падать вместо запроса пароля — по этому сразу видно,
сработал ли ключ. Перебирать логины стоит по минимуму (пара вариантов): при рабочем
ключе неверный пользователь всё равно даёт отказ, а текст ошибки различается по стадии
(см. таблицу выше).

## 5. Работа с хостом после подключения

- Передача артефактов: `scp`, `rsync -e ssh`, монтирование — `sshfs`.
- Если `rsync` на хосте нет — только `scp`; путь под Git Bash писать в POSIX-виде.
- **GUI-приложение с локальным API проверяется без экрана**: `ssh -N -L 3900:localhost:3900 <host>`
  и затем запросы с этой стороны (`/health`, `/openapi.json`). Так проверяется
  работоспособность, а не наличие окна.
- Пробник железа хоста (перед решением «потянет ли»):

```powershell
Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion
nvidia-smi
[math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory/1GB,1)
Get-CimInstance Win32_OperatingSystem | Select-Object Caption,BuildNumber
Get-PSDrive C | Select-Object @{n='FreeGB';e={[math]::Round($_.Free/1GB,1)}}
```

- Для тяжёлых приложений с GPU смотреть не только VRAM: карта, у которой VRAM меньше
  заявленной модели, выгружает веса в системную RAM и считает **медленнее**, чем тот же
  CPU — поэтому системная RAM важна не меньше видеопамяти.

## 6. Чего ожидать от хоста, раздающего интернет (ICS)

Если Linux-машина выходит в сеть через Windows-хост (шлюз вида `192.168.x.1`,
имя `*.mshome.net`), то сам хост снаружи не отвечает ни на ping, ни на порты — это
нормальное поведение ICS, а не поломка. Работать с ним только по tailnet-адресу.
