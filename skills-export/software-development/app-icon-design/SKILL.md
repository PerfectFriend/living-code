---
name: app-icon-design
description: "Use when creating or replacing an app icon across platforms."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [icons, app-icon, flutter, android, adaptive-icon, svg, vector, ico, appiconset]
---

# App icon design (custom launcher icon across platforms)

Class-level skill for producing a **custom app icon** and installing it into every platform
target of an app project (Android, Windows, macOS, Linux), then proving it is legible at
real launcher size.

## When to use

- User asks for an icon/logo for an app and rejects the default/stock one.
- A shipped build still shows the framework's default launcher icon.
- Icon looks fine at 1024 px but turns into a blob at 48 px (launcher size).
- Icon works on one platform but not on another (Windows taskbar, macOS Dock, Linux .desktop).

## Procedure

### 1. Inventory the target assets before drawing anything

```bash
ls android/app/src/main/res/mipmap-*/ 2>/dev/null
ls windows/runner/resources/ 2>/dev/null
ls macos/Runner/Assets.xcassets/AppIcon.appiconset/ 2>/dev/null
ls linux/runner/resources/ linux/runner/*.desktop 2>/dev/null
```

Record the exact filenames each platform expects — macOS names are listed in
`Contents.json`, Linux uses the runner resource plus an `Icon=` key in the `.desktop` file,
Windows expects `app_icon.ico`.

### 2. Choose the source of the artwork

- **Raster generation** (image model): good for painterly/organic subjects.
- **Vector construction** (programmatic SVG): good for geometric/iconic subjects, and it is
  the **fallback whenever the raster service fails** — a billing/auth error (HTTP 402) or an
  unavailable endpoint is not a reason to retry the same call. Switch to vector and keep
  moving.
- Keep the generator **in the repo** (`assets/icon/make_icon.py` + the SVG) so the icon is
  reproducible and diffable; commit the generated assets too, not just the script.

See `references/icon-generation-techniques.md` for the vector painterly technique
(impasto ribbon strokes, silhouette rim light, adaptive-layer split) and render commands.

### 3. Produce one master and derive everything from it

- Master: 1024×1024 PNG, opaque, artwork centred with margin.
- Derive all platform sizes from the master with one script
  (`scripts/install_app_icons.py`) — hand-copying sizes is where icons drift apart.

### 4. Android 8+ needs a second, different artwork

Android ignores the legacy square icon when an adaptive icon XML exists. So install:

- `mipmap-anydpi-v26/ic_launcher.xml` → `<adaptive-icon>` with `@drawable/ic_launcher_background`
  and `@mipmap/ic_launcher_foreground`.
- `drawable/ic_launcher_background.xml` → a solid colour or gradient layer.
- `mipmap-*/ic_launcher_foreground.png` → the subject **only**, transparent background,
  scaled to ≈0.76 of the canvas so the launcher mask cannot crop it.
- `mipmap-*/ic_launcher.png` → the legacy flattened icon (still used by old launchers).

### 5. Prove legibility before calling it done

```bash
convert master.png -resize 48x48 -scale 384x384 /tmp/icon_48_zoom.png   # zoom the 48 px render
```

Inspect that image (vision) and confirm the subject still reads as the subject. Then
simulate the Android mask: flatten background + foreground and crop to a circle/squircle —
what survives the mask is what the user sees.

### 6. Rebuild and verify the artefact actually carries the icon

```bash
flutter build apk --release && unzip -l build/app/outputs/flutter-apk/app-release.apk | grep ic_launcher
```

Check that the packaged icons differ from the stock Flutter ones (compare sizes/hashes).

### 7. Commit

Stage the generator, the master, and every installed platform asset. Leave the project
working tree clean so the icon cannot be lost between a branch switch and a release.

## Pitfalls

| Symptom | Cause | Fix |
|---|---|---|
| Icon is a dark blob at launcher size | Dark subject on a dark background, no separation | Add a contrasting contour/rim light around the whole silhouette |
| Pupil invisible or covered | Iris shading drawn *after* the pupil | Order layers explicitly: iris → shading → pupil → highlights |
| Eye reads as an "egg" | Round/oval pupil on a feline face | Use a narrow vertical slit pupil |
| Whiskers merge into the muzzle | Strokes start too close to the nose | Start them well outside the nose triangle |
| Ears clipped on Android | Subject drawn edge-to-edge under the adaptive mask | Scale the foreground to ≤0.76 and keep the background in the background layer |
| Windows taskbar icon blurry | `.ico` written with one size | Write 16/32/48/64/128/256 into the `.ico` |
| macOS icon wrong/missing | Filenames do not match `Contents.json` | Generate the PNG names from that file |
| Linux desktop shows the default icon | `.desktop` `Icon=` points elsewhere or the file is not executable | Update `Icon=` and `chmod +x` the `.desktop` |
| Window shows the default icon on Linux | The runner sets the icon from a specific resource path | Check `linux/runner/my_application.cc` for the path it loads |
| Stock icon still in the build | Only some platform folders were updated | Re-run the installer, then rebuild and inspect the package contents |

## Support files

- `references/icon-generation-techniques.md` — vector painterly construction, layering rules,
  adaptive-layer split, renderers.
- `scripts/install_app_icons.py` — derive and install every platform icon from one master PNG.
