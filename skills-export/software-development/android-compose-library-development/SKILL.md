---
name: android-compose-library-development
description: Build Android Compose libraries (AAR) with Gradle KTS.
trigger: Creating Android library modules with Jetpack Compose UI using Gradle Kotlin DSL.
---

# Android Compose Library Development

## When to Use
- Building Android library modules (`.aar`) with Jetpack Compose UI
- Creating `InputMethodService` (system keyboards) with Compose
- Setting up Gradle KTS projects with `composeOptions` and `kotlinCompilerExtensionVersion`
- Flash-drive git workflow for version control without GitHub

## Project Structure
```
module-name/
├── build.gradle.kts           # PluginManagement + dependencies
├── settings.gradle.kts        # pluginManagement { google(); mavenCentral(); gradlePluginPortal() }
├── gradle/
│   ├── libs.versions.toml     # Version catalog (AGP, Kotlin, Compose, Material3)
│   └── wrapper/               # Gradle wrapper
├── proguard-rules.pro         # Consumer ProGuard rules
└── library-submodule/         # Actual library code
    ├── build.gradle.kts       # android { namespace, compileSdk, compose=true }
    ├── src/main/
    │   ├── AndroidManifest.xml
    │   ├── java/com/package/  # Kotlin sources
    │   └── res/               # xml/method.xml, values/strings.xml, xml/preferences.xml
    └── proguard-rules.pro
```

## Critical Gradle Patterns

### Root `build.gradle.kts` (pluginManagement only)
```kotlin
plugins {
    id("com.android.library") version "8.5.0" apply false
    id("org.jetbrains.kotlin.android") version "2.0.0" apply false
}
allprojects {
    repositories { google(); mavenCentral() }
}
```

### Library `build.gradle.kts`
```kotlin
plugins {
    id("com.android.library")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose") version "2.0.0"
}
android {
    namespace = "com.your.package"
    compileSdk = 34
    defaultConfig { minSdk = 24 }
    buildFeatures { compose = true }
    composeOptions { kotlinCompilerExtensionVersion = "1.5.14" }
    packaging { resources.excludes.add("META-INF/*") }
}
dependencies {
    implementation("androidx.core:core-ktx:1.12.0")
    implementation("androidx.lifecycle:lifecycle-runtime-ktx:2.7.0")
    implementation("androidx.activity:activity-compose:1.8.2")
    implementation("androidx.compose.ui:ui:1.6.5")
    implementation("androidx.compose.material3:material3:1.2.1")
    implementation("androidx.preference:preference-ktx:1.2.1")
}
```

## Compose Import Pitfalls (Frequent Fixes)
| Missing Import | Correct Import |
|---|---|
| `Modifier.weight` | `import androidx.compose.foundation.layout.weight` |
| `clip()` | `import androidx.compose.ui.draw.clip` |
| `border()` | `import androidx.compose.foundation.border` |
| `clickable()` | `import androidx.compose.foundation.clickable` |
| `background()` | `import androidx.compose.foundation.background` |
| `Arrangement` | `import androidx.compose.foundation.layout.Arrangement` |

**Rule:** Use `import androidx.compose.foundation.layout.*` wildcard for layout modifiers.

## InputMethodService with Compose
```kotlin
class MyIME : InputMethodService(), LifecycleEventObserver {
    private var composeView: ComposeView? = null
   
    override fun onCreateInputView(): View {
        composeView = ComposeView(this).apply {
            setViewCompositionStrategy(ViewCompositionStrategy.DisposeOnViewTreeLifecycleDestroyed)
            setContent { MyComposeUI(...) }
        }
        return composeView!!
    }
   
    // Use ProcessLifecycleOwner for lifecycle events
    override fun onCreate() {
        super.onCreate()
        ProcessLifecycleOwner.get().lifecycle.addObserver(this)
    }
   
    // Recompose via invalidate() not recompose()
    private fun triggerRecompose() = composeView?.invalidate()
}
```

## Integrating Welcome Screens from External Projects

When incorporating a welcome/onboarding screen from another project (e.g., narde) into your Compose-based app:

- Copy the entire composable function (including all nested components and state) from the source file.
- Replace the existing welcome screen composable in your app with the copied one.
- Ensure that any state hoisted (like ViewModel) is either kept or replaced with your app's equivalent.
- Verify that the welcome screen's completion callback (e.g., `onFinish`) correctly triggers your app's main flow (e.g., `startGameWithSettings()` in MatrixX).
- Build and run to confirm that the welcome flow works without requiring manual network or PIN configuration.

Pitfall: Simply copying UI code without ensuring the completion logic is hooked up will leave the user stuck on the welcome screen.

## Manifest Requirements
```xml
<service android:name=".MyIME"
    android:permission="android.permission.BIND_INPUT_METHOD"
    android:label="@string/ime_name">
    <intent-filter><action android:name="android.view.InputMethod" /></intent-filter>
    <meta-data android:name="android.view.im" android:resource="@xml/method" />
</service>
<activity android:name=".SettingsActivity" android:exported="true" ... />
```

## Flash-Drive Git Workflow
```bash
# Sync to flash repo
rsync -av /home/thomas/XAudit/Project/module/ /run/media/thomas/FLASH/backup/projects/Project/module/

# Commit
cd /run/media/thomas/FLASH/backup/projects/Project
git add -A && git commit -m "🎯 Cycle N: Description"
```

## Verification Commands
```bash
./gradlew :library:assembleRelease    # Build AAR
./gradlew :library:test               # Run unit tests
ls library/build/outputs/aar/*.aar    # Verify artifact
```

## References
- `references/compose-imports.md` — Complete import map for Compose modifiers
- `references/ime-service-template.kt` — Boilerplate InputMethodService
- `references/gradle-setup-checklist.md` — Step-by-step module creation
- `references/android-security-crypto-api.md` — security-crypto 1.1.0-alpha06 MasterKey API quirks (ParanoidStore fix)
- `references/gradle-version-compat.md` — AGP↔Gradle version gates, AGP 8.5 downgrade cascade, Robolectric setup, android-stub jars for plain-Kotlin guest modules, mass TextField→secure-wrapper migration recipe, KMP + AGP mixed module pitfalls (kotlin-stdlib exclusion, Room compiler metadata, kapt in sourceSets)
- `references/pxstore-exchange-protocol-v11.md` — PXStoreExchange multi-agent APK delivery protocol (roles, guest contract, RC stage, production pipeline, anti-collusion)
- `references/guest-container-poc-findings.md` — live PoC traps: dexdump FQN tricks (@JvmStatic object), signature drift View/Int, zero-permission manifest rule, recipient-side shipping checklist
- `references/cathedral-bot-delivery.md` — Telegram-delivery of APKs to New Saint Crypto Inquizition (@CathedralMaster_bot, not config.yaml bot): exact curl recipe, forum topic 23616, trap of two bot tokens on host
- `references/paranoidstack-session-2026-08-25.md` — current ParanoidStack/PX SDK state: monorepo AAR builds, N2 migration done, store-app PoC architecture, owner workflow rules (ApkExport, KURILKA personas)