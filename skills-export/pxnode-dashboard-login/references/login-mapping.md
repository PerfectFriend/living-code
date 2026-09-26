# PXNode Login Mapping - Condensed Reference

## Key CSS Values (Final)

### Field 1 (username)
- top: calc(42% + 30px)
- left: calc(50% + 75px)
- width: 289px
- height: 60px
- font-size: 40px
- color: #00ff41

### Field 2 (password)
- top: calc(56% + 15px)
- left: calc(50% + 120px)
- width: 218px
- height: 60px
- font-size: 28px
- color: #00ff41

### Eye button
- left: calc(50% + 238px)
- top: calc(56% + 15px)
- width: 100px
- height: 100px

### Button 3 (invite)
- top: calc(70% + 30px)
- width: 476px
- height: 84px
- font-size: 35px

## Deployment

```
pkill -9 -f ParanoidX
sleep 1
go build -ldflags="-s -w" -o ~/bin/ParanoidX
nohup ~/bin/ParanoidX -listen 0.0.0.0:8000 -data /home/thomas/.local/share/ParanoidX > /dev/null 2>&1 &
sleep 3
```

## Quick Test

```bash
# 3 consecutive 200 OK tests
for i in 1 2 3; do
  code=$(curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8000/)
  echo "Test $i: HTTP $code"
  [ "$code" != "200" ] && break
done
```
