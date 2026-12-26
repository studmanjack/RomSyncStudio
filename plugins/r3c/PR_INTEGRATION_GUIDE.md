# PR Proposal: Lightweight Opt-In Post-Batch & Quick-Action Plugin System (`Plugins\`)

## Summary
Adds a zero-overhead, opt-in plugin discovery and execution module (`Modules\R3C_Core_Plugins.ps1`) that adheres strictly to R3C's 10 Ironclad Standards:
- **Standard 1 & 3 (Literal Paths & Private Runtime):** Discovers `<R3C_Root>\Plugins\<Id>\plugin.json` with explicit path resolution and zero `%PATH%` changes.
- **Standard 5, 7 & 10 (Runspace Hygiene & Bounded Execution):** Executes plugins in isolated background runspaces via `Invoke-R3CArsenalProcess` (stdin closed, async stdout/stderr drain, bounded timeout, cancel-safe).
- **Standard 2 (Dead Variable Purge):** Releases collections and strings in `finally` blocks.

Includes a reference companion plugin (`Plugins\RomSyncStudio\`) for **RomSyncStudio** (`--headless --r3c-mode`).

## Minimal Hook Points in Core R3C
1. **`R3C_Launcher.ps1` (`$ModulesToLoad`):** Add `"R3C_Core_Plugins.ps1"` right before `"R3C_UI_Theme.ps1"`.
2. **`ARCHITECTURE.md` (Module Map):** Document `R3C_Core_Plugins.ps1` in the launcher module table so `Tests\Test-R3CPhase5.ps1` passes.
3. **`R3C_UI_View.ps1` & `R3C_UI_Events.ps1`:** Enumerate `Get-R3CPlugins` to populate `Tools > Plugins` (and optional `QUICK ACTIONS` entries) wired to `Start-R3CPluginJob`.
4. **`R3C_Engine_Dispatcher.ps1` / `R3C_UI_Events.ps1` (Cycle Complete):** When `ALL CYCLES COMPLETE` fires, invoke `Start-R3CPluginJob` for any plugin with `"RunOnBatchComplete": true` (or `[Plugins] <Id>_AutoRun=True` in `R3C_Config.ini`).
