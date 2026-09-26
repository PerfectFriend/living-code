# ParanoidStack Build Fixes — Reference (2026-08-22)

## security-crypto 1.1.0-alpha06 MasterKey API

**Problem:** `MasterKeys.getOrCreate(MasterKey.Builder)` returns `String` (alias), not `MasterKey`. `MasterKey.Builder` has no `setKeyAlias()` in this version.

**Working Pattern:**
```kotlin
private fun createOrGetMasterKey(): MasterKey {
    return try {
        MasterKey.Builder(context)
            .setKeyScheme(MasterKey.KeyScheme.AES256_GCM)
            .build()  // Uses default alias internally
    } catch (e: Exception) {
        Log.e(TAG, "Failed to create master key: ${e.message}")
        throw RuntimeException("Master key creation failed", e)
    }
}
```

**Note:** `MasterKeys` class is deprecated. Use `MasterKey.Builder` directly.

## Kotlin Function Return Fixes

**BinaryDownloader.kt — verifyBinary():**
```kotlin
// WRONG (implicit return):
match

// CORRECT (explicit return):
return match
```

**DomainFronting.kt — nullable httpClient:**
```kotlin
// WRONG:
httpClient.newWebSocket(request, listener)

// CORRECT (safe call):
httpClient?.newWebSocket(request, listener)
```

## Gradle Configuration for Linux

**gradle.properties — Comment Windows JDK path:**
```properties
# org.gradle.java.home=C:/Temp/jdk17/jdk-17.0.19+10
```

**local.properties — Add SDK path:**
```properties
sdk.dir=/home/thomas/Android/Sdk
```

## Build Order (All Modules Success)

```bash
cd store && ./gradlew assembleDebug      # ✅
cd keyboard-ime && ./gradlew assembleDebug  # ✅
cd guard && ./gradlew assembleDebug      # ✅
cd sdk && ./gradlew assembleDebug        # ✅
cd android/Nexus && ./gradlew assembleDebug  # ✅ (after fixes)
```

All modules build successfully on Linux (Ubuntu 24.04, JDK 17, Android SDK 34).