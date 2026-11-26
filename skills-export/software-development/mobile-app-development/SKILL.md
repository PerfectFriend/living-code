---
name: mobile-app-development
category: software-development
description: Build Capacitor/Flutter Android APKs — sync, sign, test.
tags: [capacitor, flutter, android, apk, signing, webview, release, biometric, qrcode]
---

# Mobile App Development (Capacitor + Flutter)

Class-level skill for producing **installable, testable Android APKs** from web (Capacitor) and Flutter codebases — and, for small tools, as a plain native WebView app (see `references/minimal-webview-apk.md`). Covers the full loop: project init → native config → debug build → release build → signing → device install → logcat debugging.

## When to use
- User says "build APK", "Capacitor sync failed", "Flutter build error", "app crashes on device", "biometric not working", "QR code not showing", "push notifications missing", "release signing config"
- Any task that takes a web/Flutter project and produces an Android artifact for real-device testing

## Core workflow

### 1. Capacitor (React/Vue) → Android
```bash
# Prereqs
npm i -D @capacitor/cli @capacitor/core @capacitor/android
npx cap init "AppName" "com.app.id" --web-dir=dist
npx cap add android
npx cap sync android
```

**Critical Android config files** (must exist and be clean):
- `android/app/src/main/AndroidManifest.xml` — permissions, exported activities, FileProvider
- `android/app/src/main/java/.../MainActivity.java` — extends `BridgeActivity`, registers plugins
- `android/local.properties` — `sdk.dir=/home/user/Android/Sdk`
- `android/app/build.gradle` — `minSdkVersion 24+`, `compileSdkVersion 34+`, signing config
- `capacitor.config.ts` — `appId`, `appName`, `webDir`, `plugins` (biometric, camera, etc.)

**Common Capacitor plugin registration** (in `MainActivity.java`):
```java
// For @aparajita/capacitor-biometric-auth
import com.aparajita.capacitor.biometricauth.BiometricAuth;
// In onCreate:
registerPlugin(BiometricAuth.class);
```

### 2. Flutter → Android
```bash
flutter create --platforms=android .
flutter pub get
flutter build apk --debug          # Debug (large, unoptimised)
flutter build apk --release --split-per-abi  # Release (small, per-arch)
```

**Release signing** (`android/app/build.gradle`):
```gradle
android {
    signingConfigs {
        release {
            keyAlias keystoreProperties['keyAlias']
            keyPassword keystoreProperties['keyPassword']
            storeFile keystoreProperties['storeFile'] ? file(keystoreProperties['storeFile']) : null
            storePassword keystoreProperties['storePassword']
        }
    }
    buildTypes {
        release {
            signingConfig signingConfigs.release
            minifyEnabled true
            shrinkResources true
        }
    }
}
```
Create `android/keystore.properties` (never commit):
```
storeFile=../release.keystore
storePassword=***
keyAlias=release
keyPassword=***
```

### 3. Debug on device (both)
```bash
adb install -r app-debug.apk
adb logcat -s "Capacitor*" "chromium" "Flutter" "AndroidRuntime" "*Error*"
```

## Known pitfalls & fixes

| Symptom | Cause | Fix |
|---------|-------|-----|
| `SDK location not found` | Missing `local.properties` | Create `android/local.properties` with `sdk.dir` |
| `# HOT` comments in XML/Gradle/JS | Hot-reload artifact from dev | Strip first line: `sed -i '1s/^# HOT\n//' file` |
| `README.md` in `res/` or `assets/` | Template pollution | `find android -name "README.md" -delete` |
| Biometric auth crashes | Plugin not registered in `MainActivity.java` | Add `registerPlugin(BiometricAuth.class)` |
| QR code blank in WebView | `qrcode` lib uses Canvas, WebView may block | Use `qr-code-styling` or fallback to image API |
| Push notifications don't appear (Android 13+) | Missing `POST_NOTIFICATIONS` permission | Add to `AndroidManifest.xml` + request at runtime |
| APK 150 MB (Flutter debug) | Debug symbols, no split | `flutter build apk --release --split-per-abi` |
| PNG save not in gallery | `File()` writes to app-internal dir | Use `MediaStore` + `MediaScannerConnection` |
| Capacitor `dist/` not copied | `webDir` wrong or build not run | `npx cap sync` after `npm run build` |
| Keystore "keystore password was incorrect" | Special chars in password | Escape `$`, `!`, `*` in `keystore.properties` |

## AndroidManifest.xml minimal template
```xml
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <application android:allowBackup="true" android:icon="@mipmap/ic_launcher"
        android:label="@string/app_name" android:roundIcon="@mipmap/ic_launcher_round"
        android:supportsRtl="true" android:theme="@style/AppTheme">
        <activity android:name=".MainActivity" android:exported="true"
            android:launchMode="singleTask"
            android:configChanges="orientation|keyboardHidden|keyboard|screenSize|locale|smallestScreenSize|screenLayout|uiMode|navigation|density"
            android:theme="@style/AppTheme.NoActionBarLaunch">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
        <provider android:name="androidx.core.content.FileProvider"
            android:authorities="${applicationId}.fileprovider"
            android:exported="false" android:grantUriPermissions="true">
            <meta-data android:name="android.support.FILE_PROVIDER_PATHS"
                android:resource="@xml/file_paths" />
        </provider>
    </application>
    <uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />
    <uses-permission android:name="android.permission.BIOMETRIC_STRONG" />
    <uses-permission android:name="android.permission.USE_BIOMETRIC" />
</manifest>
```

## Capacitor.config.ts with plugins
```ts
import type { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
  appId: 'com.your.app',
  appName: 'Your App',
  webDir: 'dist',
  plugins: {
    BiometricAuth: {
      androidBiometricTitle: 'App Authentication',
      androidBiometricSubtitle: 'Use biometric to unlock',
      androidBiometricDescription: 'App needs to verify your identity',
    },
    LocalNotifications: {
      smallIcon: 'ic_stat_notify',
      iconColor: '#8C6CFF',
    },
    SplashScreen: {
      launchShowDuration: 2000,
      backgroundColor: '#0B0E1A',
      showSpinner: false,
    },
  },
};

export default config;
```

## File save to gallery (Flutter)
```dart
Future<void> _savePng() async {
  final image = await _canvasKey.currentState?.captureImage();
  if (image == null) return;
  final bytes = await image.toByteData(format: ui.ImageByteFormat.png);
  image.dispose();
  if (bytes == null) return;

  // Use MediaStore for gallery visibility
  final dir = await getExternalStorageDirectory();
  final file = File('${dir!.path}/elemental-life-${DateTime.now().millisecondsSinceEpoch}.png');
  await file.writeAsBytes(bytes.buffer.asUint8List());
  await MediaScannerConnection.scanFile([file.absolute.path]);
}
```

## APK naming convention for export
```bash
mkdir -p ~/ApkExport
cp android/app/build/outputs/apk/debug/app-debug.apk ~/ApkExport/project-name.apk
# Flutter release
cp build/app/outputs/flutter-apk/app-arm64-v8a-release.apk ~/ApkExport/project-name.apk
```

## References
- `references/minimal-webview-apk.md` — Minimal native WebView APK on this host (no Capacitor/Flutter): AGP/Gradle/JDK pins from the local cache, plain-Java MainActivity, tmux build pattern, aapt verification, export naming
- `references/capacitor-android-setup.md` — Full Capacitor→Android setup checklist
- `references/flutter-release-signing.md` — Keystore generation + Gradle signing config
- `references/webview-quirks.md` — Canvas, QR, biometric, storage quirks in Android WebView
- `references/webview-secret-storage.md` — Keystore-backed secrets (API token) in a plain-WebView app via EncryptedSharedPreferences + JS bridge; prefill/save/forget flow
- `references/adb-debugging-cheatsheet.md` — Logcat filters, common crash patterns
- `references/nexus-android-build-fixes.md` — Nexus app (ParanoidStack) build fixes: APK export path, nullable OkHttpClient, Kotlin return, gradle.properties
- `references/flutter-multiplatform-release-artifacts.md` — Linux bundle + Android APK artifacts, runtime-dependency check, live smoke, publishing instructions in the repo