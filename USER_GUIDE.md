# RomSyncStudio — Complete User Guide & Reference Manual

## Table of Contents
1. [Overview & Supported Platforms](#1-overview--supported-platforms)
2. [Folder Structure & First-Run Files](#2-folder-structure--first-run-files)
3. [External Converter Tools Setup](#3-external-converter-tools-setup)
4. [Step-by-Step Configuration](#4-step-by-step-configuration)
5. [Running Conversions & Multi-Target Sync](#5-running-conversions--multi-target-sync)
6. [System-Specific Notes & Best Practices](#6-system-specific-notes--best-practices)
7. [BIOS Audit & Logs](#7-bios-audit--logs)
8. [Manual Configuration (.txt) & Backups](#8-manual-configuration-txt--backups)
9. [Troubleshooting](#9-troubleshooting)

---

## 1. Overview & Supported Platforms
**RomSyncStudio** is a portable batch ROM converter, deduplicator, and multi-target sync tool built for **Windows, Linux, and macOS** (`x86_64` and `ARM64`). It converts incoming archives and disc images into emulator-ready formats and transfers them safely to **Batocera**, **Raspberry Pi** (Batocera / RetroPie / Recalbox), and **Bazzite** (EmuDeck / RetroDECK).

## 2. Folder Structure & First-Run Files
Keep `RomSyncStudio` in its own dedicated folder. On first launch, it automatically generates:
* **`tools/`**: Folder for external CLI converter binaries (`chdman`, `7z`, `DolphinTool`, etc.).
* **`rom_sync_config.txt`**: Human-readable INI/TXT configuration file (auto-created on first run).
* **`config_backups/`**: Timestamped config backups created on initial setup, ROM path updates, and every 5th run.
* **`RomSyncStudio_run_*.txt`**: Detailed execution log written beside the program after each run.

## 3. External Converter Tools Setup
Windows users can download **`RomSyncStudio-Windows-x64-Tools.zip`** from the GitHub Releases page and extract its `tools/` folder directly next to `RomSyncStudio-Windows-x64.exe` (or place native binaries inside `tools/` / your system `PATH`), then open **3. Converters** and click **Rescan Tools**:
* **`7z` / `7zz`**: Archive extraction & `.zip` compression (keep `7z.dll` alongside `7z.exe` on Windows).
* **`chdman`**: CD/DVD `.chd` creation & verification (from MAME).
* **`DolphinTool`**: GameCube & Wii `.rvz` compression & verification (from Dolphin).
* **`maxcso`**: PSP `.cso` compression/decompression.
* **`zarchive`**: Wii U `.wua` single-file packaging.
* **`XGDTool`**: Original Xbox & Xbox 360 `.xiso`, `.cso`, `.cci`, `.god`, and `.zar` conversion + `--verify`.
* **`BigPEmu`**: Atari Jaguar CD `.bigpimg` `[EXPERIMENTAL]` (place the full `BigPEmu` folder inside `tools/`).

## 4. Step-by-Step Configuration
* **Tab 1 — Sources & Systems:** Click **Auto-Detect from Base Folder** (or **Browse** on individual cartridge/home computer systems) to automatically detect system folders and optionally create `NEW` subfolders where missing. For CD/DVD systems stored in root folders, standard runs strictly process incoming `.zip`, `.7z`, and `.rar` archives and leave existing `.chd`/`.rvz`/`.m3u` files untouched. Click **Auto-Detect from Base Folder** (e.g., `D:\ROMS`) or browse per system. Point cartridge systems to a `NEW` subfolder (`D:\ROMS\snes\NEW`) and point CD/DVD systems directly to their root folder (`D:\ROMS\saturn`) to avoid slow multi-GB moves. Toggle unused systems off inside the collapsible category drawers.
* **Tab 2 — Destinations & Formats:** Configure **Batocera**, **Raspberry Pi**, and **Bazzite** independently. Choose a preset (`Batocera`, `RetroPie`, `Recalbox`, `EmuDeck`, `RetroDECK`), pick **Local/SMB** or **SSH/SCP**, leave **Medium** on `Auto` for safe I/O pacing, and select each system's target file format using the radio buttons.
* **Tab 3 — Converters:** Verify tool paths, customize **BigPEmu Menu Keys** if needed, and click **Save Converter Paths**.

## 5. Running Conversions & Multi-Target Sync
* **Parallel Workers:** Select `1`, `2`, or `3` conversions at a time (`2` caps disc systems at max 1; `3` caps disc systems at max 2, paired with non-blocking cartridge slots).
* **Pre-Transfer Review Dialog:** Resolves duplicates (**Discard / Skip** or **Overwrite**) and offers to delete older superseded versions of versioned ROMs/hacks after verified transfer.
* **Deferred Cleanup:** Source files are moved to the OS Recycle Bin / Trash only after **all selected destinations** succeed.

## 6. System-Specific Notes & Best Practices
* **PlayStation 1 EBOOTs (`.pbp`):** Always place PS1 `.pbp` files in your **`psx`** folder—never `psp`—when emulating.
* **Multi-Disc Games & Home Computers:** Multi-disc console sets and multi-disk computer sets (`.dsk`, `.adf`, `.ipf`, `.st`, `.dim`, `.d64`, `.t64`, `.mx1`, `.mx2`) are automatically grouped into `.m3u` playlists using `.hidden/` (Batocera/RetroDECK) or `<Title>.m3u/` subfolders (RetroPie/EmuDeck).
* **Atari Jaguar CD (`jaguarcd`) `[EXPERIMENTAL]`:** Disabled by default. Uses automated `BigPEmu.exe * -devmode` GUI keystrokes; avoid touching the mouse or keyboard while a Jaguar CD disc is converting.

## 7. BIOS Audit & Logs
* **BIOS Audit Tab:** Select a destination, optionally load Batocera's `bios_status.json`, and click **Run BIOS Audit** to verify BIOS files for all active systems containing ROMs.
* **Logs & Error Toasts:** Every run writes `RomSyncStudio_run_YYYYMMDD_HHMMSS.txt` beside the program. Successful runs finish silently; a native OS toast notification appears **only if** an error occurred.



### Full Library Sync (Local Base Folders -> Destination)
Use the **Full Library Sync** panel on the **BIOS & Library Sync** tab to compare all enabled local base ROM folders (automatically stepping up from `.../NEW` to your root system library) against a target destination:
- Transfers any missing ROMs, disc images, and `.m3u` playlists (including `.hidden` or `<Title>.m3u/` companion folders) without deleting local files.
- Applies title normalization and version checks to queue newer versions of translations or hacks while skipping duplicate or older/equal versions.

## 8. Manual Configuration (.txt) & Backups
* Edit `rom_sync_config.txt` in any text editor while `RomSyncStudio` is closed.
* Automatic backups are saved to `config_backups/` on initial setup, whenever ROM source/destination paths are updated, and on every **5th execution**.
* Click **About -> Export Source Code (.py)** anytime to save a clean copy of the Python script.

## 9. Troubleshooting
* **Windows-only tools greyed out on Linux/macOS:** Install `wine` or `wine64`, click **Rescan Tools** in **3. Converters**, and re-enable `XGDTool` or `BigPEmu`.
* **SSH/SCP prompts for password:** Set up key-based SSH authentication (`ssh-keygen` + `ssh-copy-id`) and enter your **SSH Key** path in **2. Destinations & Formats**.
* **BigPEmu misses the Developer menu:** Adjust the comma-separated key sequence in **3. Converters** (`BigPEmu Menu Keys`) to match your BigPEmu UI version.

