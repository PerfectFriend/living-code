# Capacitor → Android Setup Checklist

## Prerequisites
- Android SDK installed (`/home/user/Android/Sdk` or set `ANDROID_HOME`)
- Node.js 18+, npm
- Capacitor CLI: `npm i -D @capacitor/cli @capacitor/core @capacitor/android`

## Init
```bash
npx cap init "AppName" "com.your.app" --web-dir=dist
npx cap add android
```

## Required config files (verify they exist)

### 1. `android/local.properties`
```
sdk.dir=/home/user/Android/Sdk
```

### 2. `android/app/src/main/AndroidManifest.xml`
- `android:exported="true"` on MainActivity (required for Android 12+)
- `launchMode="singleTask"` for deep links
- FileProvider for camera/file sharing
- Permissions: INTERNET, POST_NOTIFICATIONS, BIOMETRIC_STRONG, USE_BIOMETRIC

### 3. `android/app/src/main/java/.../MainActivity.java`
```java
package com.your.app;

import com.getcapacitor.BridgeActivity;
// Plugin imports
import com.aparajita.capacitor.biometricauth.BiometricAuth;
import com.capacitorjs.plugins.localnotifications.LocalNotifications;
import com.capacitorjs.plugins.splashscreen.SplashScreen;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        // Register plugins
        registerPlugin(BiometricAuth.class);
        registerPlugin(LocalNotifications.class);
        registerPlugin(SplashScreen.class);
    }
}
```

### 4. `capacitor.config.ts`
```ts
import type { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
  appId: 'com.your.app',
  appName: 'Your App',
  webDir: 'dist',
  plugins: {
    BiometricAuth: { /* config */ },
    LocalNotifications: { smallIcon: 'ic_stat_notify', iconColor: '#8C6CFF' },
    SplashScreen: { launchShowDuration: 2000, backgroundColor: '#0B0E1A', showSpinner: false },
  },
};

export default config;
```

### 5. `android/app/build.gradle`
```gradle
android {
    minSdkVersion 24
    compileSdkVersion 34
    targetSdkVersion 34
    // signingConfigs for release
}

dependencies {
    implementation "androidx.core:core-ktx:1.10.0"
    implementation "androidx.appcompat:appcompat:1.6.1"
    // Capacitor dependencies auto-added
}
```

## Build & Sync
```bash
npm run build          # Build web assets to dist/
npx cap sync android   # Copy web assets + update native deps
cd android && ./gradlew assembleDebug
```

## Common issues
| Issue | Fix |
|-------|-----|
| `SDK location not found` | Create `local.properties` with correct `sdk.dir` |
| `# HOT` in XML/JS | `sed -i '1s/^# HOT\n//' file` |
| `README.md` in res/ | `find android -name "README.md" -delete` |
| Plugin not working | Check `MainActivity.java` registerPlugin() |
| Web assets not updated | Run `npm run build` THEN `npx cap sync` |