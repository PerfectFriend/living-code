# Complete Rebranding: simplex-node / Royal → PXNode — 2026-08-23

## Scope
Full codebase rebrand from legacy `simplex-node` and `Royal ParanoidX Transport Node` to `PXNode` / `PXNode Transport Node`.

## Files Modified

### Go Backend
| File | Changes |
|------|---------|
| `cmd/ParanoidX/main.go` | Build version: `px-node-C41-C60`, data dir default |
| `internal/api/nodeinfo.go` | `Build: "px-node-..."` |
| `README.md` | All references updated |
| `systemd/backup.sh` | Paths updated |
| `.gitignore` | Paths updated |

### Dashboard HTML Pages
| File | Changes |
|------|---------|
| `dashboard/pages/pxnode/*.html` (9 pages) | All `PXNode` branding, no `simplex`, no `Royal` |
| `dashboard/pages/login.html` | Complete rewrite (dark green, center image, 3 red cells) |
| `dashboard/pages/register.html` | Kept old (login.html handles onboarding) |

### Dashboard JavaScript
| Old File | New File | Class Rename |
|----------|----------|--------------|
| `simplex-chats.js` | `pxnode-chats.js` | `SimplexChats` → `PXNodeChats` |
| `simplex-contacts.js` | `pxnode-contacts.js` | `SimplexContacts` → `PXNodeContacts` |
| — | `send.js` (new) | `PXNodeSend` |

### Dashboard CSS
| File | Changes |
|------|---------|
| `dashboard/assets/css/main.css` | No legacy refs, CSS variables only |

### Data Directory
All files copied to `/home/thomas/.local/share/ParanoidX/` (what the server actually serves)

## Search & Replace Patterns Used
```bash
# Branding
simplex-node → px-node / ParanoidX
Royal ParanoidX Transport Node → PXNode Transport Node
Royal → PXNode
Simplex → PXNode (in class names, comments)

# File renames
dashboard/pages/simplex/ → dashboard/pages/pxnode/
simplex-chats.js → pxnode-chats.js
simplex-contacts.js → pxnode-contacts.js
```

## Verification Commands
```bash
# Zero legacy refs in served files
curl -s http://localhost:8080/login | grep -i "simplex\|royal" || echo "CLEAN"
curl -s http://localhost:8080/dashboard/pages/contacts.html | grep -i "simplex\|royal" || echo "CLEAN"
curl -s http://localhost:8080/dashboard/assets/js/pxnode-contacts.js | grep -i "simplex\|royal" || echo "CLEAN"

# All pages have PXNode
for p in contacts chats invites users transport send logs settings audit; do
  curl -s -H "Authorization: Bearer $TOKEN" http://localhost:8080/dashboard/pages/$p.html | grep -q "PXNode" && echo "✅ $p" || echo "❌ $p"
done
```

## Pitfall
The binary serves from `/home/thomas/.local/share/ParanoidX/` — NOT from the repo `dashboard/` directory. Always copy to dataDir after changes:
```bash
rsync -av /home/thomas/ParanoidX/dashboard/ /home/thomas/.local/share/ParanoidX/
```