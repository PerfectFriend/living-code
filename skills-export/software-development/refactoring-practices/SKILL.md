---
name: refactoring-practices
description: "Refactoring: extract components, eliminate hardcoded paths."
version: 1
author: Hermes Agent
license: MIT
category: software-development
metadata:
  hermes:
    tags: [refactoring, android, go, kotlin, abstraction]
    related_skills: []
---

# Refactoring Practices

This skill provides a workflow for improving code quality by refactoring large files, extracting components, and introducing abstractions to eliminate hardcoded paths and duplicated logic.

## When to Use

Apply this workflow when you encounter:
- Files exceeding 1000 lines that handle multiple responsibilities
- Hardcoded paths or environment-specific values scattered throughout the code
- Duplicated UI logic or boilerplate code in multiple places
- Complex conditional logic that could be better organized
- Code that violates the Single Responsibility Principle (SRP)
- A legacy Android app that must evolve into a layered, fully working product — for that workflow (behavior freeze via characterization tests, a static-analysis baseline that may only shrink, pure-domain extraction with independently computed vectors, one gate command per step) use the `android-app-modernization` skill

## Step-by-Step Workflow

### 1. Analyze and Plan
```bash
# Identify large files
find . -name "*.kt" -o -name "*.go" -o -name "*.java" | xargs wc -l | sort -nr

# Look for hardcoded paths
grep -r "/home/thomas/" . --include="*.go" --include="*.kt" --include="*.java"

# Identify duplicated UI patterns
grep -r "DialogHost\|show.*Dialog" . --include="*.kt"
```

### 2. Extract Components (For UI Files)
For large UI files (e.g., GameScreen.kt):
1. Identify logical sections that could be separate components (e.g., status displays, 3D animations, setup wizards)
2. Create new files for each component in the same directory:
   ```bash
   # Example: Extract lottery status display
   cp GameScreen.kt LotteryStatusMessage.kt
   # Then edit LotteryStatusMessage.kt to contain only the status display logic
   ```
3. Update the original file to use the extracted components:
   ```kotlin
   // Before: Large monolithic file with embedded logic
   // After: Clean composition of components
   LotteryStatusMessage(viewModel = viewModel)
   LotteryDiceCube(viewModel = viewModel)
   CryptocontainerSetupWizard(viewModel = viewModel)
   ```

### 3. Introduce Abstraction Layer (For Paths and Platform-Specific Code)
For hardcoded paths or platform-specific operations:
1. Define an interface for the abstraction:
   ```go
   // internal/pkg/paths/platform_paths.go
   package paths

   type PlatformPaths interface {
       Bin(name string) string
       DataDir() string
       ConfigDir() string
   }
   ```
2. Implement the interface for your platform:
   ```go
   // internal/pkg/paths/unix_paths.go
   package paths

   import "os/user"

   type UnixPaths struct{}

   func (u *UnixPaths) Bin(name string) string {
       return filepath.Join(os.Getenv("HOME"), ".local", "bin", name)
   }

   func (u *UnixPaths) DataDir() string {
       usr, _ := user.Current()
       return usr.HomeDir
   }

   func (u *UnixPaths) ConfigDir() string {
       return filepath.Join(u.DataDir(), ".config")
   }
   ```
3. Create a constructor function:
   ```go
   func NewLinuxPaths() PlatformPaths {
       return &UnixPaths{}
   }
   ```
4. Replace all hardcoded path usages with calls to the abstraction:
   ```go
   // Before: hardcoded path
   binPath := "/home/thomas/.hermes/bin/xray"
   
   // After: using abstraction
   binPath := platform.Bin("xray")
   ```
5. Set up the global provider in your application entry point:
   ```go
   // cmd/ParanoidX/main.go
   func main() {
       // Set global platform paths provider
       paths.SetGlobalProvider(paths.NewUnixPaths())
       // ... rest of main
   }
   ```

### 4. Fix UI Dialog Handling
For duplicated dialog logic:
1. Consolidate all dialog flags into a single state object or individual boolean flags
2. Rewrite the dialog host to use a proper if-elseif chain:
   ```kotlin
   @Composable
   fun DialogHost(
       viewModel: GameViewModel,
       lang: String,
       showSettingsDialog: Boolean,
       onSettingsDismiss: () -> Unit,
       // ... other dialog flags and dismissers
   ) {
       if (showSettingsDialog) {
           SettingsDialog(
               viewModel = viewModel,
               onDismiss = onSettingsDismiss
           )
       } else if (showStatsDialog) {
           StatsDialog(
               viewModel = viewModel,
               onDismiss = onStatsDismiss
           )
       } // ... continue for all dialogs
       // else if chain for remaining dialogs
   }
   ```
3. Update the caller to pass all required flags and dismissers:
   ```kotlin
   DialogHost(
       viewModel = viewModel,
       lang = lang,
       showSettingsDialog = showSettingsDialog,
       onSettingsDismiss = { showSettingsDialog = false },
       // ... repeat for all dialogs
   )
   ```

### 5. Verification and Cleanup
1. Back up files before making changes:
   ```bash
   cp GameScreen.kt GameScreen.kt.backup_$(date +%Y%m%d_%H%M%S)
   ```
2. Verify changes with appropriate tools:
   ```bash
   # For Go projects
   go vet ./internal/paths/ ./internal/protocols/ ./internal/cryptocloud/ ./internal/vpnchain/
   
   # For Kotlin projects
   ./gradlew assembleDebug --quiet
   ```
3. Ensure no hardcoded paths remain:
   ```bash
   grep -r "/home/thomas/" . --include="*.go" --include="*.kt" --include="*.java" | grep -v ".git"
   ```
4. Check that the original file complexity is reduced:
   ```bash
   wc -l GameScreen.kt  # Should be significantly lower than before
   ```
5. Update project documentation to reflect changes
6. Follow project-specific conventions for commits and documentation

## Common Pitfalls

### Pitfall 1: Extracting Too Little or Too Much
- **Symptom**: Extracted components still have multiple responsibilities or are too trivial to justify separation
- **Fix**: Ensure each extracted component has a single, clear responsibility. If a component is too small, consider if it belongs in a utility file instead.

### Pitfall 2: Incomplete Abstraction Updates
- **Symptom**: Some callers still use hardcoded paths while others use the abstraction
- **Fix**: After creating the abstraction, search for all instances of the old pattern and update them systematically. Search by the **literal value itself** (`grep -rn '"127\.0\.0\.1"'`), not only by the identifier — an inline copy of the value survives a symbol-level search and then drifts from the config silently.

### Pitfall 3: Длинные «случайные» значения не перепечатывают из вывода
- **Symptom**: замена по набранной вручную строке даёт 0 совпадений, а значение, скопированное из вывода инструментов, оказывается короче оригинала — правка проходит, а данные испорчены.
- **Fix**: извлекай значение из исходника программно и вставляй его в правку, сверяя короткий sha256-префикс до и после; ищи по коротким уникальным маркерам вместо длинного литерала; проверяй ожидаемое число совпадений. При несовпадении сначала подозревай набранную иглу — внутри исходных литералов встречаются невидимые пробелы (U+00A0), — а не файл.

### Pitfall 4: Skipping Backups
- **Symptom**: Accidental loss of work or inability to revert changes
- **Fix**: Always create a timestamped backup before modifying files: `cp file file.backup_$(date +%Y%m%d_%H%M%S)`

### Pitfall 5: Ignoring Build Errors
- **Symptom**: Proceeding with changes despite compilation errors indicating missing updates
- **Fix**: Treat build errors as signals that more work is needed. Fix all errors before considering the task complete.

### Pitfall 6: Forgotten Variable Initialization
- **Symptom**: Service fails at runtime due to uninitialized variables (e.g., missing alert_duration in Python classes, nil pointers in Go structs)
- **Fix**: Review all __init__ constructors (Python) and struct initializers (Go) to ensure all fields are properly initialized. Add logging or assertions to catch uninitialized values early.

### Pitfall 7: Violating Project Conventions
- **Symptom**: Changes don't follow project-specific patterns for documentation, commits, or file organization
- **Fix**: Before starting, review the project's contributing guidelines (e.g., Kurilka for PXNode/MatrixX) and follow them strictly.

## Verification Checklist

- [ ] Extracted components are used and reduce complexity in the original file
- [ ] Abstraction layer works correctly for all target platforms
- [ ] No hardcoded paths remain in the codebase
- [ ] Build passes and tests still work (if applicable)
- [ ] Project documentation is updated to reflect changes
- [ ] Commits follow project conventions (message format, etc.)
- [ ] File backups exist and are labeled with timestamps

## Reference
See `references/pxnode-matrixx-refactoring-august-2026.md` for a detailed example of this workflow applied to PXNode and MatrixX codebases.

## Additional References
- `references/matrixx-audit-august-28-2026.md`: MatrixX audit from August 28, 2026
- `references/path-auditing.md`: Techniques for finding hardcoded absolute paths
- `references/verify-working-directory.md`: How to verify correct project context before audits

## Lessons from 2026-08-28 PXNode hardcoded-path cleanup (D-02)
- After introducing a path abstraction, immediately add a **convenience entry point** such as `DefaultPlatformPaths()` so callers don't depend on a constructor they can't easily resolve from deep code.
- Replacing stanzas with the new API is error-prone through shell `sed` over a multiline block: repeated passes often leave a half-changed `if ... { dataDir = newValue }` instead of a single assignment. Prefer one-shot whole-file rewrites anchored on the complete old text, then verify with `grep`.
- When a file provides the abstraction (`paths.go`), other packages can reference it directly — no need for global setters in `main.go`. Remove unused package imports immediately after unblocking the build.
- Verification order after wide refactors: **(1)** build, **(2)** targeted package tests, **(3)** diff grep, **(4)** update `DEBTS.md` result field + Telegram notice. Never claim closure before build is green.
- Before editing debts/ledger artifacts, read the current file — templates and build scripts can gate writes on unseen content guards.

## Lessons learned from autonomous debt resolution
- Read the current state of `DEBTS.md` before updating; write attempts may be silently rejected by content gates or the slot may already be occupied.
- Close a debt only after **verifiable build/test/diff results** and update `DEBTS.md` in the same turn — status left as "in progress" with no change is worse than working code with an incomplete note.
- Autonomous loops must pick the next highest-priority 🔴/⚠️ debt, not revisit already-closed ones.
- When auditing GodModePolyBot, verify NotImplementedError claims by checking actual code - comments may describe intentional stubs (like LiveBlockError) rather than missing implementations.
- In GodModePolyBot, validate that dry_run=true invariant is properly enforced throughout the codebase before claiming debts resolved.
- When refactoring Telegram bot classes with large handler methods, extract callback and message handling into a mixin class (e.g., MenuHandlerMixin) and move UI logic (keyboards, menus) to separate modules to reduce complexity and improve maintainability.
- Use consistent callback_data naming conventions (e.g., "confirm:action:data", "strat_info:name") to enable clean routing in handler mixins.
- After extracting components, verify that the original class delegation works correctly by checking that all external interfaces (message handling, callback processing) remain unchanged.
- **GodModePolyBot StubStrategy pattern**: When implementing stub strategies for testing, prefer concrete implementations that inherit from base classes and implement all abstract methods, rather than leaving @abstractmethod or NotImplementedError placeholders. Use RuntimeError subclasses (like LiveBlockError) for intentional live-trading blocks to make the intent clear in code.