>#!/usr/bin/env python3
"""Derive and install an app icon into every platform target of a project.

Usage:
    python3 install_app_icons.py --master assets/icon/cat_icon_1024.png \
        --project-root . --android-bg "#101A3C"

The master must be a 1024x1024 PNG with the artwork centred.
Legacy (pre-Android-8) icons get the flattened master; the adaptive foreground is the
master scaled to ~76% on a transparent canvas so the launcher mask cannot crop it.

Missing platform folders are reported and skipped - the script never fails a build because
a platform is absent.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    sys.exit("Pillow is required: python3 -m pip install Pillow")

ANDROID_DENSITIES = {
    "mdpi": 48,
    "hdpi": 72,
    "xhdpi": 96,
    "xxhdpi": 144,
    "xxxhdpi": 192,
}
FOREGROUND_SCALE = 0.76

WINDOWS_ICO_SIZES = [(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
MACOS_ICON_NAMES = {
    "app_icon_16.png": 16,
    "app_icon_32.png": 32,
    "app_icon_64.png": 64,
    "app_icon_128.png": 128,
    "app_icon_256.png": 256,
    "app_icon_512.png": 512,
    "app_icon_1024.png": 1024,
}


def resized(img, size: int):
    return img.resize((size, size), Image.LANCZOS)


def foreground(img, size: int):
    """Subject-only, transparent background, scaled into the adaptive safe zone."""
    inner = max(1, int(size * FOREGROUND_SCALE))
    fg = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    fg.paste(resized(img.convert("RGBA"), inner), ((size - inner) // 2, (size - inner) // 2))
    return fg


def install_android(root: Path, master: Path, bg_color: str) -> None:
    res = root / "android/app/src/main/res"
    if not res.is_dir():
        print("android: no res dir, skipped")
        return
    img = Image.open(master).convert("RGBA")
    for density, size in ANDROID_DENSITIES.items():
        mip = res / f"mipmap-{density}"
        mip.mkdir(parents=True, exist_ok=True)
        resized(img, size).save(mip / "ic_launcher.png")
        foreground(img, size).save(mip / "ic_launcher_foreground.png")
    anydpi = res / "mipmap-anydpi-v26"
    anydpi.mkdir(parents=True, exist_ok=True)
    (anydpi / "ic_launcher.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
        '    <background android:drawable="@drawable/ic_launcher_background"/>\n'
        '    <foreground android:drawable="@mipmap/ic_launcher_foreground"/>\n'
        '</adaptive-icon>\n',
        encoding="utf-8",
    )
    drawable = res / "drawable"
    drawable.mkdir(parents=True, exist_ok=True)
    (drawable / "ic_launcher_background.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">\n'
        f'    <solid android:color="{bg_color}"/>\n'
        "</shape>\n",
        encoding="utf-8",
    )
    print("android: installed")


def install_windows(root: Path, master: Path) -> None:
    res = root / "windows/runner/resources"
    if not res.is_dir():
        print("windows: no resources dir, skipped")
        return
    img = Image.open(master).convert("RGBA")
    img.save(res / "app_icon.ico", format="ICO", sizes=WINDOWS_ICO_SIZES)
    print("windows: installed")


def install_macos(root: Path, master: Path) -> None:
    iconset = root / "macos/Runner/Assets.xcassets/AppIcon.appiconset"
    if not iconset.is_dir():
        print("macos: no appiconset dir, skipped")
        return
    img = Image.open(master).convert("RGBA")
    entries = []
    for name, size in MACOS_ICON_NAMES.items():
        resized(img, size).save(iconset / name)
        entries.append({"size": f"{size}x{size}", "idiom": "universal", "filename": name})
    (iconset / "Contents.json").write_text(
        json.dumps({"images": entries}, indent=2), encoding="utf-8"
    )
    print("macos: installed")


def install_linux(root: Path, master: Path) -> None:
    res = root / "linux/runner/resources"
    if not res.is_dir():
        print("linux: no resources dir, skipped")
        return
    img = Image.open(master).convert("RGBA")
    resized(img, 256).save(res / "app_icon.png")
    for desktop in (root / "linux/runner").glob("*.desktop"):
        text = desktop.read_text(encoding="utf-8")
        lines = [
            "Icon=resources/app_icon.png" if line.startswith("Icon=") else line
            for line in text.splitlines()
        ]
        if not any(line.startswith("Icon=") for line in lines):
            lines.append("Icon=resources/app_icon.png")
        desktop.write_text("\n".join(lines) + "\n", encoding="utf-8")
        desktop.chmod(0o755)
    print("linux: installed")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--master", required=True, type=Path)
    ap.add_argument("--project-root", default=".", type=Path)
    ap.add_argument("--android-bg", default="#101A3C")
    args = ap.parse_args()

    if not args.master.is_file():
        sys.exit(f"master not found: {args.master}")
    root = args.project_root.resolve()
    install_android(root, args.master, args.android_bg)
    install_windows(root, args.master)
    install_macos(root, args.master)
    install_linux(root, args.master)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
