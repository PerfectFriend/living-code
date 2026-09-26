# Compose Import Reference

Quick lookup for common Compose modifier imports.

## Layout Modifiers
```kotlin
import androidx.compose.foundation.layout.*
// Includes: weight, padding, fillMaxWidth, fillMaxHeight, fillMaxSize, size, height, width, 
// offset, offsetPx, requiredWidth, requiredHeight, requiredSize, wrapContentWidth, 
// wrapContentHeight, wrapContentSize, aspectRatio, matchParentSize, 
// Arrangement, ColumnScope, RowScope, BoxScope
```

## Drawing Modifiers
```kotlin
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.draw.rotate
import androidx.compose.ui.draw.scale
```

## Interaction Modifiers
```kotlin
import androidx.compose.foundation.clickable
import androidx.compose.foundation.combinedClickable
import androidx.compose.foundation.focusable
import androidx.compose.foundation.hoverable
import androidx.compose.foundation.indication
```

## Background & Border
```kotlin
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.shape.CircleShape
```

## Graphics
```kotlin
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Paint
import androidx.compose.ui.graphics.BlendMode
```

## Text
```kotlin
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.unit.sp
import androidx.compose.ui.unit.dp
import androidx.compose.material3.Text
```

## ComposeView Integration (IME/Activity)
```kotlin
import androidx.compose.ui.platform.ComposeView
import androidx.compose.ui.platform.ViewCompositionStrategy
import androidx.lifecycle.ProcessLifecycleOwner
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.Lifecycle
```