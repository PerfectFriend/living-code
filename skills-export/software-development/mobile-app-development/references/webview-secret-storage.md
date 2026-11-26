# WebView app secret storage — Android Keystore via EncryptedSharedPreferences

Use when a plain-WebView app (assets/www + native shell) must hold a secret (API token, PIN) so it never sits in cleartext prefs, assets, or the DOM beyond the input field.

## Procedure
1. Add the dependency to `app/build.gradle.kts`:
   ```kotlin
   implementation("androidx.security:security-crypto:1.1.0")
   ```
   (cached on this host after first resolution — keep the pinned version)
2. Native store class (plain Java — see pitfalls):
   ```java
   MasterKey masterKey = new MasterKey.Builder(ctx)
           .setKeyScheme(MasterKey.KeyScheme.AES256_GCM).build();
   SharedPreferences prefs = EncryptedSharedPreferences.create(
           ctx, "nexxus_secure", masterKey,
           EncryptedSharedPreferences.PrefKeyEncryptionScheme.AES256_SIV,
           EncryptedSharedPreferences.PrefValueEncryptionScheme.AES256_GCM);
   ```
   Master key lives in the Android Keystore; values are AES256-GCM encrypted at rest.
3. Expose a minimal JS bridge in `MainActivity.onCreate` BEFORE `loadUrl`:
   ```java
   web.addJavascriptInterface(new TokenStore.Bridge(new TokenStore(this)), "Android");
   ```
   Bridge methods annotated `@JavascriptInterface`: `getToken()`, `setToken(String)`, `clearToken()`.
4. Web side: prefill on `load` (`Android.getToken()`), save after successful auth (`Android.setToken(token)`), a "forget" button (`Android.clearToken()` + clear input). Guard with `typeof Android !== 'undefined'` so the same JS still runs in a desktop browser.
5. Keep WebView hardening: `setAllowUniversalAccessFromFileURLs(false)`, plain `WebViewClient` (no external URLs).

## Pitfalls
- **Plain-Java MainActivity has no Kotlin null-safe operators** — `??` does not compile in `.java` (`illegal start of expression`); use a ternary. Write the shell in Java, not Kotlin, for minimal apps (see minimal-webview-apk.md).
- `addJavascriptInterface` must be registered before `loadUrl`, otherwise the first page load sees no bridge.
- Don't log or persist the token in JS after auth — write it to the store immediately.
- EncryptedSharedPreferences init throws if the Keystore is unavailable (rare, some emulators) — fail closed (no token) rather than falling back to plain SharedPreferences.

## Verify
```bash
./gradlew :app:assembleDebug --console=plain   # BUILD SUCCESSFUL
adb shell run-as <applicationId> cat shared_prefs/nexxus_secure.xml  # must NOT contain the raw token
```
