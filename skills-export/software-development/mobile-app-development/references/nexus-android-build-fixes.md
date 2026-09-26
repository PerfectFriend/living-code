# Nexus Android App — Build Fixes & Patterns

## APK Export Path Fix (Critical for Linux builds)

### ❌ WRONG - Windows path hardcoded (breaks on Linux)
```groovy
// android/Nexus/app/build.gradle
applicationVariants.configureEach { variant ->
    if (variant.name == 'debug') {
        variant.assembleProvider.configure {
            doLast {
                copy {
                    from variant.outputs.first().outputFile
                    into 'C:/ApkExport'  // ❌ FAILS on Linux: "Cannot convert URL to file"
                    rename '.*', 'Nexus.apk'
                }
            }
        }
    }
}
```

### ✅ CORRECT - Uses Gradle buildDir variable
```groovy
applicationVariants.configureEach { variant ->
    if (variant.name == 'debug') {
        variant.assembleProvider.configure {
            doLast {
                copy {
                    from variant.outputs.first().outputFile
                    into "$buildDir/outputs/apk/debug"  // ✅ Works on all platforms
                    rename '.*', 'Nexus.apk'
                }
            }
        }
    }
}
```

**Result:** APK outputs to `app/build/outputs/apk/debug/Nexus.apk` (65 MB verified).

## Nexus Module Structure (ParanoidStack)

```
android/Nexus/
├── gradle.properties          # org.gradle.java.home commented out for Linux
├── local.properties           # sdk.dir=/home/thomas/Android/Sdk (gitignored)
├── gradlew                    # Wrapper (chmod +x)
├── app/
│   ├── build.gradle           # Main app config with Tor, SMP, V2Ray deps
│   └── src/main/
│       ├── AndroidManifest.xml
│       └── java/com/nexuschat/app/
│           ├── services/
│           │   ├── BinaryDownloader.kt    // Fixed: return match in verifyBinary()
│           │   ├── DomainFronting.kt      // Fixed: httpClient?.newWebSocket()
│           │   ├── BinaryDownloader.kt
│           │   ├── ChainProxy.kt
│           │   ├── NexusVpnService.kt
│           │   └── TransportManager.kt
│           └── MainActivity.kt
```

## Fixed Compilation Errors (Cycle 4)

| File | Error | Fix |
|------|-------|-----|
| `BinaryDownloader.kt:173` | `'return' expression required in function with block body` | Added `return match` |
| `DomainFronting.kt:93` | `Only safe (?.) or non-null asserted (!!.) calls allowed on nullable receiver` | Changed `httpClient.newWebSocket()` → `httpClient?.newWebSocket()` |

## Dependencies (app/build.gradle highlights)

```groovy
dependencies {
    // Tor
    implementation 'info.guardianproject:tor-android:0.4.7.14'
    implementation 'info.guardianproject:jtorctl:0.4.5.7'
    implementation 'info.guardianproject.netcipher:netcipher:2.1.0'
    
    // Networking
    implementation 'com.squareup.okhttp3:okhttp:4.12.0'
    implementation 'com.squareup.retrofit2:retrofit:2.9.0'
    implementation 'com.google.code.gson:gson:2.10.1'
    
    // Crypto
    implementation 'com.google.crypto.tink:tink-android:1.12.0'
    implementation 'org.conscrypt:conscrypt-android:2.5.2'
    implementation 'org.bouncycastle:bcprov-jdk15on:1.70'
    implementation 'androidx.security:security-crypto:1.1.0-alpha06'
    
    // Biometric
    implementation 'androidx.biometric:biometric-ktx:1.2.0-alpha05'
    
    // WebRTC (voice)
    implementation 'io.github.webrtc-sdk:android:114.5735.02'
    
    // Native libs included: libconscrypt_jni.so, libjingle_peerconnection_so.so, libtor.so
}
```

## Build Verification

```bash
cd /home/thomas/XAudit/ParanoidStack/android/Nexus
./gradlew assembleDebug

# Verify APK
ls -la app/build/outputs/apk/debug/Nexus.apk
# -rw-rw-r-- 1 thomas thomas 65435151 Aug 22 20:03 Nexus.apk
```

## Key Learnings for Future

1. **Never hardcode Windows paths** (`C:/ApkExport`) in Gradle — use `$buildDir` or `project.buildDir`
2. **Nullable OkHttpClient** requires safe calls throughout the codebase
3. **Kotlin functions with block body** require explicit `return` (not implicit last expression)
4. **gradlew needs +x** on fresh clones: `chmod +x gradlew`
5. **local.properties** must be gitignored (contains absolute SDK path)
6. **org.gradle.java.home** in gradle.properties must be commented for cross-platform