# GuestEntrypoint Contract — PX Store Container

## Purpose
Every PX guest application must expose this object for the Store host to load via `PathClassLoader` and invoke. The contract decouples guest UI rendering from host implementation details.

## Contract Methods

### `createGuestView(hostContext: Context): View`
- **Returns:** `android.view.View` — корневой View интерфейса гостя
- **Called by:** `GuestActivityHost.mountGuest()` via `PathClassLoader`
- **Contract:** Guest must implement `object GuestEntrypoint { @JvmStatic fun createGuestView(hostContext: Context): View }`
- **Purpose:** Host inserts returned View into host `FrameLayout`, effectively mounting guest UI inside store

### `onGuestResume()`
- **Called by:** Host before guest UI becomes visible
- **Purpose:** Guest can start any background threads, register receivers, etc.

### `onGuestPause()`
- **Called by:** Host when guest UI is about to be hidden/removed
- **Purpose:** Guest should pause operations, unregister receivers

### `onGuestDestroy()`
- **Called by:** Host when guest is being unloaded from container
- **Purpose:** Guest should clean up: stop threads, close files, release resources

## Example Implementation (minimal)

```kotlin
package com.px.guest.test

import android.content.Context
import android.view.View
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Gravity

object GuestEntrypoint {
    @JvmStatic
    fun createGuestView(hostContext: Context): View {
        val layout = LinearLayout(hostContext).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(0xFF0A1410)
            setPadding(48, 48, 48, 48)
        }
        val title = TextView(hostContext).apply {
            text = "◈ ГОСТЕВСКОЕ ПРИЛОЖЕНИЕ"
            setTextColor(0xFF00FF41)
            typeface = android.graphics.Typeface.MONOSPACE
            textSize = 22f
            gravity = Gravity.CENTER
        }
        layout.addView(title)
        val body = TextView(hostContext).apply {
            text = "PoC контейнера работает!\n\n✓ APK загружен через PathClassLoader\n✓ GuestEntrypoint реализован\n✓ UI смонтирован в хосте"
            setTextColor(0xFF39FF88)
            typeface = android.graphics.Typeface.MONOSPACE
            textSize = 14f
            setLineSpacing(6f, 1f)
        }
        layout.addView(body)
        return layout
    }

    @JvmStatic fun onGuestResume() { }
    @JvmStatic fun onGuestPause() { }
    @JvmStatic fun onGuestDestroy() { }
}
```

## Host Invocation Pattern

```kotlin
// В StoreActivity.kt
val loader = ContainerManager.guestClassLoader(activity, appId)
            ?: return "Гость '$appId' не загружен"
try {
    val entryClass = loader.loadClass("com.px.guest.test.GuestEntrypoint")
    val method = entryClass.getMethod("createGuestView", Context::class.java)
    val guestView = method.invoke(null, activity) as android.view.View
    guestFrameHost.addView(
        guestView,
        FrameLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            ViewGroup.LayoutParams.MATCH_PARENT
        )
    )
    "OK: гость '$appId' смонтирован"
} catch (e: Exception) {
    "Ошибка: ${e.message}"
}
```

## Known Constraints
1. Guest View must NOT have `match_parent`/`wrap_content` issues — it fills the host `FrameLayout` directly
2. Guest must NOT call any Android framework APIs that rely on full Application/Activity lifecycle — use only View construction
3. All guest classes must be public (or at least `internal` if in same jar, but `public` is safer for `PathClassLoader` loading)
4. `android.content.Context` passed to `createGuestView` is the **host context**, not the guest's — guest should not attempt `getSystemService` for host-private services

## Evolution
- **PoC (v0.1):** `createGuestView()` returns a minimal LinearLayout with text — demonstrates loading + injection
- **v0.2:** Full Compose UI via `androidx.compose.ui.viewinterop.AndroidView` host factory
- **v1.0:** Full guest Application model with `onGuestResume/Pause/Destroy` lifecycle hooks, encrypted APK support (E2)