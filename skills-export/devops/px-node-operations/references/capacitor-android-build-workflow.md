# Capacitor Android Build Workflow for React/Vite Projects

## Context
Building APKs from React/Vite web projects via Capacitor for the Isle/SuperGuard/ParanoidX ecosystem.

## Prerequisites
- Android SDK at `/home/thomas/Android/Sdk`
- Node.js + pnpm/npm
- Java 17+ (Gradle 8.x requirement)

## Step-by-Step Workflow

### 1. Project Setup (First Time)
```bash
cd /path/to/project
npm install
npx cap init "AppName" "com.example.app" --web-dir=dist
npx cap add android
```

### 2. Fix TypeScript Build Issues (Common)
**vite.config.ts** — Remove `test` config and fix `node:url` import:
```typescript
// vite.config.ts
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { fileURLToPath, URL } from "node:url";

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) },
  },
  // REMOVE: test: { environment: "jsdom" } — breaks tsc
});
```

**Install `@types/node`** for `node:url`:
```bash
npm install -D @types/node
```

**Network type fix** in service files:
```typescript
// WRONG — causes TS2367
type Network = 'mainnet' | 'testnet';
const NETWORK: Network = 'testnet';

// CORRECT — function return type narrows correctly
function getNetwork(): 'mainnet' | 'testnet' {
  return 'testnet';
}
const NETWORK = getNetwork();
```

### 3. Asset Handling for Large Files
**Critical**: Capacitor copies from `public/` → `dist/` → Android `assets/public/`

```bash
# Copy large assets (card images, etc.) to public/
cp -r /source/art/cards_final /project/public/cards

# Rebuild
npm run build  # or: npx tsc -b && npx vite build

# Verify in dist/
ls -la dist/cards/

# Sync to Android
npx cap sync android

# Verify in Android assets
ls -la android/app/src/main/assets/public/cards/
```

### 4. JSON Data Path Fixing
If `tarot-deck.json` has wrong paths:
```json
// BEFORE
"artPath": "/assets/cards/M00.webp"

// AFTER — matches actual filename in public/cards/
"artPath": "/cards/00_fool.png"
```

Script to fix:
```bash
# Update artPath for Major Arcana (0-21)
major_names=("the_fool" "the_magician" ...)
for i in {0..21}; do
  sed -i "s|/assets/cards/M${i}.webp|/cards/$(printf "%02d" $i)_${major_names[$i]}.png|" src/data/tarot-deck.json
done

# Minor Arcana (22-77) — no art, use fallback
# Set artPath to empty string
```

### 5. Android SDK Location
Create `android/local.properties`:
```properties
sdk.dir=/home/thomas/Android/Sdk
```

### 6. Build APK
```bash
cd android
./gradlew assembleDebug
# APK at: app/build/outputs/apk/debug/app-debug.apk
```

### 7. Release Build (Flutter)
```bash
flutter build apk --release --split-per-abi
# APKs at: build/app/outputs/flutter-apk/app-*-release.apk
```

## Common Pitfalls & Fixes

| Error | Fix |
|-------|-----|
| `tsc: Permission denied` | Fix shebang in `node_modules/.bin/tsc` → `#!/usr/bin/env node` |
| `node.exe: not found` | Same — Windows shebang in Linux env |
| `Cannot find module 'node:url'` | `npm install -D @types/node` |
| `TS2367: types 'testnet' and 'mainnet' have no overlap` | Use function returning union type |
| `SDK location not found` | Create `android/local.properties` with `sdk.dir` |
| APK too small (missing assets) | Assets must be in `public/`, not `src/assets/` or `art/` |
| `artPath` 404 in app | JSON paths must match `public/` filenames exactly |

## File Size Expectations
| Project Type | Debug APK | Release APK |
|--------------|-----------|-------------|
| React + Capacitor | 4-8 MB | 3-6 MB |
| Flutter | 150 MB | 15-20 MB (split-per-abi) |
| React + Capacitor + 200MB images | 220-230 MB | ~200 MB |

## Verification Checklist
- [ ] `npm run build` passes (tsc + vite)
- [ ] `dist/` contains all assets (check `dist/cards/`, `dist/assets/`)
- [ ] `npx cap sync android` copies to `android/app/src/main/assets/public/`
- [ ] `./gradlew assembleDebug` succeeds
- [ ] APK size matches expected (images included)
- [ ] Install on device: `adb install -r apk/app-debug.apk`
- [ ] Test image loading in app (Major Arcana cards render)

## References
- Capacitor docs: https://capacitorjs.com/docs/android
- Vite build: https://vitejs.dev/guide/build.html
- Android Gradle: https://developer.android.com/build