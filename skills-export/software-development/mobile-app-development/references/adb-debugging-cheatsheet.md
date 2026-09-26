# ADB Debugging Cheatsheet — Logcat Filters & Crash Patterns

## Install & Run
```bash
# Install APK (replace if exists)
adb install -r app-debug.apk

# Uninstall
adb uninstall com.your.app

# Launch app
adb shell monkey -p com.your.app -c android.intent.category.LAUNCHER 1
```

## Logcat Filters (copy-paste ready)

### Capacitor / WebView
```bash
adb logcat -s "Capacitor*" "chromium" "WebView" "ConsoleMessage" "Crashlytics" "*Error*"
```

### Flutter
```bash
adb logcat -s "Flutter" "flutter" "Dart" "AndroidRuntime" "*Error*"
```

### All app crashes + errors
```bash
adb logcat -s "AndroidRuntime" "System.err" "Crashlytics" "*Exception*" "*Error*"
```

### Specific package only
```bash
adb logcat --pid=$(adb shell pidof -s com.your.app)
```

### Save to file
```bash
adb logcat -d > logcat_$(date +%s).txt
```

## Common Crash Patterns

| Pattern | Likely Cause | Where to look |
|---------|--------------|---------------|
| `java.lang.SecurityException` | Missing permission in Manifest or runtime | `AndroidManifest.xml`, Capacitor plugin perm request |
| `android.content.ActivityNotFoundException` | Intent target not exported / missing | `AndroidManifest.xml` activity `exported="true"` |
| `java.lang.NullPointerException` at `BridgeActivity` | Capacitor plugin not registered | `MainActivity.java` `registerPlugin()` |
| `TransactionTooLargeException` | IPC parcel > 1MB (localStorage sync) | Move large data to IndexedDB |
| `NetworkOnMainThreadException` | Sync network call on UI thread | Use coroutines/async in plugin |
| `FileUriExposedException` | `file://` URI shared without FileProvider | Use `FileProvider.getUriForFile()` |
| `IllegalStateException: Could not execute method` | `onClick` target missing / wrong signature | Check XML `android:onClick` vs Kotlin method |
| `OutOfMemoryError` | Bitmap too large / memory leak | `inSampleSize`, Glide/Picasso, leakcanary |

## Useful ADB Commands

```bash
# List installed packages
adb shell pm list packages | grep your.app

# Clear app data
adb shell pm clear com.your.app

# Grant permission
adb shell pm grant com.your.app android.permission.POST_NOTIFICATIONS
adb shell pm grant com.your.app android.permission.BIOMETRIC_STRONG

# Revoke permission
adb shell pm revoke com.your.app android.permission.POST_NOTIFICATIONS

# Dump UI hierarchy (for inspector)
adb shell uiautomator dump /sdcard/window_dump.xml
adb pull /sdcard/window_dump.xml

# Screen record
adb shell screenrecord /sdcard/demo.mp4 --time-limit 30
adb pull /sdcard/demo.mp4

# Screenshot
adb shell screencap -p /sdcard/screen.png
adb pull /sdcard/screen.png

# App info
adb shell dumpsys package com.your.app | grep -A5 "versionCode\|versionName\|targetSdk"
```

## Capacitor-Specific Debugging

```bash
# Enable Capacitor verbose logging
adb shell setprop log.tag.Capacitor VERBOSE
adb shell setprop log.tag.CapacitorPlugin VERBOSE

# WebView remote debugging (debug build only)
# 1. In app: WebView.setWebContentsDebuggingEnabled(true)
# 2. Chrome: chrome://inspect → inspect device
```

## Flutter-Specific Debugging

```bash
# Flutter logs
flutter logs --device-id=$(adb devices | grep -v List | awk '{print $1}')

# Performance overlay (in app: FlutterJNI.setDebugPaintSizeEnabled(true))
# Or: flutter run --profile --trace-startup

# Dart VM service
adb forward tcp:8100 tcp:8100
# Then: Observatory at http://localhost:8100
```

## Quick Debug Flow
1. `adb logcat -c` (clear)
2. Reproduce crash on device
3. `adb logcat -d | tail -100` (get recent)
4. Search for `FATAL EXCEPTION` or `AndroidRuntime`
5. Trace to your code line