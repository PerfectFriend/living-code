/**
 * Boilerplate InputMethodService with Jetpack Compose UI
 * Copy and customize for your keyboard implementation.
 */

package com.your.package

import android.inputmethodservice.InputMethodService
import android.view.View
import android.view.inputmethod.EditorInfo
import android.view.inputmethod.InputConnection
import android.util.Log
import androidx.compose.ui.platform.ComposeView
import androidx.compose.ui.platform.ViewCompositionStrategy
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.LifecycleOwner
import androidx.lifecycle.ProcessLifecycleOwner
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.launch

class YourIME : InputMethodService(), LifecycleEventObserver {

    private var composeView: ComposeView? = null
    private var currentInputConnection: InputConnection? = null
    private val coroutineJob = Job()
    private val coroutineScope = CoroutineScope(Dispatchers.Main.immediate + coroutineJob)

    override fun onCreate() {
        super.onCreate()
        ProcessLifecycleOwner.get().lifecycle.addObserver(this)
        Log.d("YourIME", "IME Service created")
    }

    override fun onCreateInputView(): View {
        composeView = ComposeView(this).apply {
            setViewCompositionStrategy(ViewCompositionStrategy.DisposeOnViewTreeLifecycleDestroyed)
            setContent {
                YourComposeUI(
                    onKey = this@YourIME::onKeyPressed,
                    // your state parameters
                )
            }
        }
        return composeView!!
    }

    override fun onStartInputView(editorInfo: EditorInfo, restarting: Boolean) {
        super.onStartInputView(editorInfo, restarting)
        currentInputConnection = currentInputConnection
    }

    override fun onFinishInputView(finishingInput: Boolean) {
        super.onFinishInputView(finishingInput)
        composeView = null
    }

    override fun onStartInput(editorInfo: EditorInfo, restarting: Boolean) {
        super.onStartInput(editorInfo, restarting)
        currentInputConnection = currentInputConnection
    }

    private fun onKeyPressed(key: YourKeyType) {
        val ic = currentInputConnection ?: return
        // Handle key press
    }

    override fun onStateChanged(source: LifecycleOwner, event: Lifecycle.Event) {
        if (event == Lifecycle.Event.ON_DESTROY) coroutineJob.cancel()
    }

    override fun onDestroy() {
        ProcessLifecycleOwner.get().lifecycle.removeObserver(this)
        coroutineJob.cancel()
        super.onDestroy()
    }

    // Trigger recomposition
    private fun triggerRecompose() = composeView?.invalidate()
}

// Your key sealed interface
sealed interface YourKeyType {
    data class CharKey(val text: String) : YourKeyType
    object Backspace : YourKeyType
    object Space : YourKeyType
    // Add more key types
}

@Composable
fun YourComposeUI(
    onKey: (YourKeyType) -> Unit,
    // your parameters
) {
    // Your Compose UI here
}