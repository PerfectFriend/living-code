---
name: android-compose-refactoring
description: Extract large Compose functions into smaller components.
category: android
version: "1.0.0"
author: "Hermes Agent"
license: "Apache-2.0"
metadata.hermes:
  tags: [android, jetpack-compose, refactoring]
  related_skills: [android-compose-state-management, android-modularization]
---

# Android Jetpack Compose Refactoring: Extracting Components from Large Composables

## When to use
When a `@Composable` function grows large (hundreds or thousands of lines), becomes hard to read, or mixes multiple concerns (UI, state, side effects). Extracting smaller, reusable composables improves readability, testability, and compile times.

## Steps
1. **Identify cohesive blocks** within the large composable that represent a distinct UI concern (e.g., a sidebar, a dialog host, a lottery widget, a settings wizard).
2. **Determine inputs**: For each block, list all variables it reads (from parameters, viewModel, state) and all events it triggers (callbacks to update state).
3. **Create a new file** for the extracted composable in the same package or a relevant subpackage (e.g., `components/sidebar/`).
4. **Copy the block** into the new file, wrapping it in a `@Composable` function with appropriate parameters.
5. **Replace the original block** with a call to the new composable, passing the required inputs and callbacks.
6. **Add English comments** describing the purpose of each extracted composable and any non-obvious logic.
7. **Verify compilation** and run the app to ensure behavior unchanged.
8. **Optional**: Move UI state flags (like `show*Dialog`) to the ViewModel to follow unidirectional data flow, updating the composable to observe state from the ViewModel instead of holding local state.

## Pitfalls
- **Forgetting to pass all required state** leads to compilation errors or stale UI.
- **Over-extracting**: creating composables that are too granular and hinder readability.
- **Missing callback updates**: if the extracted composable mutates state via direct variable access, ensure you pass lambdas for those mutations.
- **Neglecting lifecycle effects**: `LaunchedEffect`, `SideEffect`, etc., must be moved correctly or re-created in the new composable if they depend on its inputs.
- **Incorrect imports**: ensure the new file has all necessary imports; Android Studio can help organize them.
- **Breaking the UI tree**: extracting a composable that was inside a conditional or loop may change recomposition semantics if not done carefully.
- **Casting `LocalContext.current` to `Activity` silently yields `null`** when Compose publishes a themed `ContextWrapper` around it; every `?.`-guarded call then does nothing, with no error and no log. Use a `Context.findActivity()` helper that walks the `ContextWrapper` chain, and pin it with a Robolectric test (activity / one wrapper / nested wrappers / context without activity). Full helper and test: `templates/context-find-activity.kt` in the `android-app-modernization` skill.

## References
- See `references/game-screen-refactoring.md` for a concrete example of extracting from `GameScreen.kt` in the ParanoidX MatrixX project.
- Official Compose docs: [Thinking in Compose](https://developer.android.com/jetpack/compose/thinking)
- Guide to [Layering UI](https://developer.android.com/jetpack/compose/phasing)

## Related skills
- `android-compose-state-management` (for moving state to ViewModel)
- `android-modularization` (for splitting large modules into features)