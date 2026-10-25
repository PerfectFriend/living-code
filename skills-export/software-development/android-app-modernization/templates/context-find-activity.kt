// Template: resolve the hosting Activity from any Compose Context.
//
// WHY: `LocalContext.current` is not guaranteed to BE the Activity — Compose may
// publish a themed ContextWrapper around it. `context as? Activity` then returns
// null, and every `?.`-guarded call silently does nothing (orientation requests,
// keep-screen-on, hard exit) with no error and no log.
//
// Place in: app/src/main/java/<pkg>/core/util/ContextExtensions.kt
// Tests:    app/src/test/java/<pkg>/core/util/ContextExtensionsTest.kt (Robolectric)

package com.example.core.util

import android.app.Activity
import android.content.Context
import android.content.ContextWrapper

/**
 * Finds the [Activity] this context belongs to.
 *
 * A plain `context as? Activity` cast is not enough: the context that Compose
 * publishes through `LocalContext.current` is sometimes a [ContextWrapper]
 * (a themed wrapper around the activity, for example), and the cast then
 * silently yields `null`. Every caller that only guards its call with `?.`
 * therefore does nothing at all, without any error to notice.
 *
 * The wrapper chain is walked instead, so the activity is found no matter how
 * many wrappers sit between the caller and it.
 *
 * @return the hosting activity, or `null` when the context does not belong to
 *   one (an application context, for example).
 */
fun Context.findActivity(): Activity? {
  var context: Context? = this
  while (context is ContextWrapper) {
    if (context is Activity) return context
    context = context.baseContext
  }
  return null
}

// ---------------------------------------------------------------- test file

package com.example.core.util

import android.app.Activity
import android.content.Context
import android.content.ContextWrapper
import androidx.test.core.app.ApplicationProvider
import org.junit.Assert.assertNull
import org.junit.Assert.assertSame
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Robolectric
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config

/**
 * Regression cover for the orientation fix.
 *
 * The orientation code used to do `context as? Activity`. When Compose hands
 * out a themed wrapper around the activity, that cast yields `null` and the
 * orientation request is silently dropped. [findActivity] walks the wrapper
 * chain instead, so these tests pin that behaviour down.
 */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [36])
class ContextExtensionsTest {

  @Test
  fun `finds activity when context is the activity itself`() {
    val activity = Robolectric.buildActivity(Activity::class.java).setup().get()

    assertSame(activity, activity.findActivity())
  }

  @Test
  fun `finds activity through a context wrapper`() {
    val activity = Robolectric.buildActivity(Activity::class.java).setup().get()
    val wrapped = ContextWrapper(activity)

    assertNull("the wrapper itself must not be castable to Activity", wrapped as? Activity)
    assertSame(activity, wrapped.findActivity())
  }

  @Test
  fun `finds activity through nested context wrappers`() {
    val activity = Robolectric.buildActivity(Activity::class.java).setup().get()
    val wrapped = ContextWrapper(ContextWrapper(activity))

    assertSame(activity, wrapped.findActivity())
  }

  @Test
  fun `returns null for a context without an activity`() {
    val appContext = ApplicationProvider.getApplicationContext<Context>()

    assertNull(appContext.findActivity())
  }
}
