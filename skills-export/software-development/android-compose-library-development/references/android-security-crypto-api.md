# Android security-crypto 1.1.0-alpha06 API Quirks

## MasterKey API Changes (Critical for ParanoidStore)

### ❌ WRONG - Doesn't compile in 1.1.0-alpha06
```kotlin
// MasterKeys.getOrCreate() returns String (alias), NOT MasterKey
val alias = MasterKeys.getOrCreate("my_alias")  // Returns String!

// MasterKey.Builder() has NO setKeyAlias() method in this version
MasterKey.Builder(context)
    .setKeyScheme(MasterKey.KeyScheme.AES256_GCM)
    .setKeyAlias(alias)  // COMPILE ERROR: Unresolved reference
    .build()
```

### ✅ CORRECT - Works in 1.1.0-alpha06
```kotlin
// Just use MasterKey.Builder directly with default alias
MasterKey.Builder(context)
    .setKeyScheme(MasterKey.KeyScheme.AES256_GCM)
    .build()  // Uses DEFAULT_MASTER_KEY_ALIAS internally
```

### MasterKeys.getOrCreate() signatures in this version:
- `MasterKeys.getOrCreate(String alias): String` — returns the alias
- `MasterKeys.getOrCreate(KeyGenParameterSpec spec): MasterKey` — returns MasterKey

### Working pattern for custom alias:
```kotlin
private fun createOrGetMasterKey(): MasterKey {
    return try {
        MasterKey.Builder(context)
            .setKeyScheme(MasterKey.KeyScheme.AES256_GCM)
            .build()
    } catch (e: Exception) {
        Log.e(TAG, "Failed to create master key: ${e.message}")
        throw RuntimeException("Master key creation failed", e)
    }
}
```

## Version-specific notes

| Version | MasterKey.Builder.setKeyAlias() | MasterKeys.getOrCreate() return |
|---------|--------------------------------|--------------------------------|
| 1.0.0   | ✅ Available                    | MasterKey                       |
| 1.1.0-alpha06 | ❌ NOT available             | String (alias)                  |
| 1.1.0+  | ✅ Back?                       | MasterKey                       |

**Recommendation:** Pin to 1.1.0-alpha06 and use default alias. If custom alias needed, use `MasterKeys.getOrCreate(KeyGenParameterSpec.Builder(alias).setKeyScheme(...).build())` but this requires API 23+.

## setRequestStrongBoxBacked + custom alias (verified live, ParanoidStore E2)

`MasterKey.Builder(context, ALIAS)` — the two-arg form IS available in alpha06
(alias goes in constructor, not a setter). StrongBox request is safe to add:
on devices without TEE it silently falls back to regular Keystore.

```kotlin
// Verified working (CryptoContainer.kt in store-app):
private var masterKey: MasterKey? = null

@Synchronized
fun masterKey(ctx: Context): MasterKey {
    masterKey?.let { return it }
    val mk = MasterKey.Builder(ctx, "px_store_master_key")
        .setKeyScheme(MasterKey.KeyScheme.AES256_GCM)
        .setRequestStrongBoxBacked(true) // fallback automatic if no TEE
        .build()
    masterKey = mk
    return mk
}
```

## EncryptedFile large-file pattern (APK-sized payloads)

Copy in 1 MB chunks; `EncryptedFile.openFileOutput()` streams fine but
`copyTo` default buffer is tiny for 100MB APKs:

```kotlin
val ef = EncryptedFile.Builder(
    ctx, destFile, masterKey(ctx), EncryptedFile.FileEncryptionScheme.AES256_GCM_HKDF_4KB
).build()
sourceApk.inputStream().use { input ->
    ef.openFileOutput().use { output -> input.copyTo(output, bufferSize = 1 shl 20) }
}
```

Decrypt-on-launch pattern for DexClassLoader guests: `decryptToTemp()` writes
plaintext into `ctx.cacheDir` with `deleteOnExit()` — plaintext lives seconds,
never in container dir. See `references/guest-container-poc-findings.md`.

## Dependency gotcha

Two `dependencies {}` blocks in one build.gradle.kts = only ONE wins silently
(last block replaces nothing, but Gradle merges — still keep single block).
security-crypto needs no extra repository beyond google()/mavenCentral().