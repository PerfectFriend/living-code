# Refactoring GameScreen.kt in ParanoidX MatrixX

## Overview
This reference documents the refactoring of a large Jetpack Composable (`GameScreen.kt` at ~11,000 lines) into smaller, reusable components to improve readability, maintainability, and compile times.

## Extracted Components

### 1. LotteryStatusMessage.kt
- **Purpose**: Displays the status of the dice lottery phase (rolling, results, prompts).
- **Location**: `app/src/main/java/com/example/ui/screens/LotteryStatusMessage.kt`
- **Key logic**: Handles different game statuses (`LOT_STAGE1`, `LOT_STAGE2`) and sub-states (rolling, online play, dice values) to show appropriate messages.
- **Parameters**: `viewModel: GameViewModel`
- **State used**: `viewModel.gameStatus`, `viewModel.isRollingDice`, various online play flags, `viewModel.diceLot1User`, `viewModel.diceLot1Bot`, etc.

### 2. LotteryDiceCube.kt
- **Purpose**: Animates 3D dice cubes during the lottery roll.
- **Location**: `app/src/main/java/com/example/ui/screens/LotteryDiceCube.kt`
- **Key logic**: Uses `animateFloatAsState` for multi-axis rotation (X, Y, Z), vertical drop, shaking, and scale impact to simulate dice rolling.
- **Parameters**: `value: Int`, `isRolling: Boolean`, `themeId: String = "warm"`, `isLeftPlaySide: Boolean = false`
- **Animation specs**: Infinite repeatable tweens for rolling state, spring animations for settled state.

### 3. CryptocontainerSetupWizard.kt
- **Purpose**: Guides user through configuring or restoring the secure SimpleX cryptocontainer.
- **Location**: `app/src/main/java/com/example/ui/screens/CryptocontainerSetupWizard.kt`
- **Key logic**: Three-step wizard (Option Picker → Config Wizard → Restore Wizard) with input fields for handle, SMP address, XTP address, and seed phrase backup.
- **Parameters**: `viewModel: GameViewModel`, `onDismiss: () -> Unit`
- **State managed locally**: `currentStep`, `setupHandle`, `setupSmpAddress`, `setupXftpAddress`, `showSeedPhraseBackupStep`, `hasConfirmedMnemonicBackup`, `restoreSeedPhrase`, `restoreContainerBlock`, etc.
- **Side effects**: Uses `SecureWindowEffect()` to prevent screenshots.

## Remaining Refactoring Work

### 4. GameSidebar.kt (To be extracted)
- **Purpose**: The right-side column (weight 1.3f) containing:
  - Header: Turn indicator, exit button, settings button
  - Conditional content based on `viewModel.isMatchStarted`:
    - When not started: Start match view (READY TO PLAY! 🎲, mode selector, START button)
    - When started: Compact scores box, then vertical arrangement of:
      - Stats, Leaderboard, Logs, Radio, Online Matchmaking, Settings dialog buttons
      - VPN/Tor status indicators
      - Radio controls (language selection, lock alert)
  - All buttons set state flags like `showSettingsDialog = true`
- **Parameters needed**: `viewModel: GameViewModel`, `lang: String`, and lambdas for each dialog toggle (or move dialog state to ViewModel)
- **Complexity**: Contains nested conditionals and multiple UI states.

### 5. DialogHost.kt (To be extracted)
- **Purpose**: Host for all modal dialogs (PIN, Settings, Stats, About Rules, Logs, Leaderboard, Radio, Online Matchmaking, Radio Language, Radio Lock Alert).
- **Location**: To be created in `app/src/main/java/com/example/ui/screens/DialogHost.kt`
- **Key logic**: Series of `if` statements or a `when` statement showing the appropriate dialog based on boolean flags.
- **Parameters needed**: All dialog show flags (e.g., `showPinDialog`, `showSettingsDialog`, etc.) and corresponding `on*Dismiss` lambdas.
- **Alternative approach**: Move dialog state to `GameViewModel` as a sealed class or individual StateFlows, then have DialogHost observe `uiState` from ViewModel.

## Benefits Observed
- **Improved readability**: Each extracted file is under 500 lines, focused on a single concern.
- **Faster iteration**: Changes to one component (e.g., dice animation) don't require reparsing the entire GameScreen file.
- **Reusability**: Components like `LotteryDiceCube` could potentially be reused in other screens.
- **Easier testing**: Each composable can be unit tested in isolation.

## Migration Notes
1. **Preserved behavior**: All extracted components were copied verbatim (aside from adding necessary parameters) to ensure identical behavior.
2. **Import management**: Each new file includes the same imports as the original file, plus any additional ones needed.
3. **English comments**: All new files include English comments describing their purpose, as requested by the user.
4. **Build verification**: After each extraction, the project was built to ensure no regressions.

## Next Steps
1. Extract the sidebar (`GameSidebar.kt`)
2. Extract the dialog host (`DialogHost.kt`)
3. Consider moving UI state flags to `GameViewModel` for better state management
4. Create individual dialog components (e.g., `SettingsDialog.kt`) to further simplify `DialogHost.kt`