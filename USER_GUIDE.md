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
**RomSyncStudio** is a portable batch ROM converter, deduplicator, and multi-target sync tool built for **Windows, Linux, and macOS** (`x86_64` and `ARM64`). It converts incoming archives and disc images into emulator-ready formats and transfers them safely to **Batocera**, **Raspberry Pi** (Batocera / RetroPie / Recalbox), **Bazzite** (EmuDeck / RetroDECK), and **EZ-Flash Omega / Definitive Edition**.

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
* **Tab 1 — Sources & Systems:** Click **Auto-Detect from Base Folder** (or **Browse** on individual cartridge/home computer systems) to automatically detect system folders and optionally create `NEW` subfolders where missing. For CD/DVD systems stored in root folders, standard runs process incoming `.zip`, `.7z`, and `.rar` archives as well as uncompressed game folders (containing `.cue`, `.gdi`, `.iso`, or `.ccd` files)—automatically sanitizing non-ASCII characters in folder/file names and `.cue` sheets before `chdman` runs—while leaving existing `.chd`/`.rvz`/`.m3u` files untouched. Click **Auto-Detect from Base Folder** (e.g., `D:\ROMS`) or browse per system. Point cartridge systems to a `NEW` subfolder (`D:\ROMS\snes\NEW`) and point CD/DVD systems directly to their root folder (`D:\ROMS\saturn`) to avoid slow multi-GB moves. Toggle unused systems off inside the collapsible category drawers.
* **Tab 2 — Destinations & Formats:** Configure **Batocera**, **Raspberry Pi**, **Bazzite**, and **EZ-Flash Omega** independently. The **EZ-Flash Omega** preset maps /GB, /GBC, /GBA, /NES, /SMS, /GG, /PCE, /SG, /MSX, /WS, /WSC, and /CHEAT/eng using uncompressed ROMs and SD Card pacing. Choose a preset (`Batocera`, `RetroPie`, `Recalbox`, `EmuDeck`, `RetroDECK`), pick **Local/SMB** or **SSH/SCP**, leave **Medium** on `Auto` for safe I/O pacing, and select each system's target file format using the radio buttons.
* **Tab 3 — Converters:** Verify tool paths, customize **BigPEmu Menu Keys** if needed, and click **Save Converter Paths**.

## 5. Running Conversions & Multi-Target Sync
* **Parallel Workers:** Select `1`, `2`, or `3` conversions at a time (`2` caps disc systems at max 1; `3` caps disc systems at max 2, paired with non-blocking cartridge slots).
* **Pre-Transfer Review Dialog:** Resolves duplicates (**Discard / Skip** or **Overwrite**) and offers to delete older superseded versions of versioned ROMs/hacks after verified transfer.
* **Deferred Cleanup:** Source files are moved to the OS Recycle Bin / Trash only after **all selected destinations** succeed.

## 6. System-Specific Notes & Best Practices
* **PlayStation 1 EBOOTs (`.pbp`):** Always place PS1 `.pbp` files in your **`psx`** folder—never `psp`—when emulating.
* **Multi-Disc Games, Home Computers & PC-98 Bundles:** Multi-disc console sets and multi-disk home computer sets (`.dsk`, `.adf`, `.ipf`, `.st`, `.dim`, `.d64`, `.t64`, `.d88`, `.hdm`, `.fdi`, `.mx1`, `.mx2`)—whether loose or packed inside a single `.zip`/`.7z` archive, using `(Disk 1)` or `(Disk A)` naming—are automatically extracted uncompressed and grouped into `.m3u` playlists using `.hidden/` (Batocera/RetroDECK) or `<Title>.m3u/` subfolders (RetroPie/EmuDeck). For PC-98, loose `.hdi` images paired with `dosbox-x.conf` and `.map` files are automatically bundled into `<Title>.pc` folders.
* **Atari Jaguar CD (`jaguarcd`) `[EXPERIMENTAL]`:** Disabled by default. Uses automated `BigPEmu.exe * -devmode` GUI keystrokes; avoid touching the mouse or keyboard while a Jaguar CD disc is converting.

## 7. BIOS Audit & Logs
* **BIOS Audit Tab:** Select a destination, optionally load Batocera's `bios_status.json`, and click **Run BIOS Audit** to verify BIOS files for all active systems containing ROMs.
* **Logs & Error Toasts:** Every run writes `RomSyncStudio_run_YYYYMMDD_HHMMSS.txt` beside the program. Successful runs finish silently; a native OS toast notification appears **only if** an error occurred.



### Full Library Sync (Local Base Folders -> Destination)
Use the **Full Library Sync** panel on the **BIOS & Library Sync** tab to compare all enabled local base ROM folders (automatically stepping up from `.../NEW` to your root system library) against a target destination:
- Transfers any missing ROMs, disc images, and `.m3u` playlists (including `.hidden` or `<Title>.m3u/` companion folders) without deleting local files.
- Applies title normalization and version checks to queue newer versions of translations or hacks while skipping duplicate or older/equal versions.


### EZ-Flash Omega GBA Cheat Converter & Renamer
Use the **EZ-Flash Omega GBA Cheat Converter & Renamer** panel on the **BIOS & Library Sync** tab to convert .cht, .xml, .zip, or .7z cheat files into EZ-Flash Omega format (<GameCode>.cht in /CHEAT/eng). It reads the 4-character GBA ROM header Game Code at offset 0xAC..0xAF (or looks up titles via tools/GameID2cht.bin) so cheats match your cartridge ROMs automatically.

## 8. Manual Configuration (.txt) & Backups
* Edit `rom_sync_config.txt` in any text editor while `RomSyncStudio` is closed.
* Automatic backups are saved to `config_backups/` on initial setup, whenever ROM source/destination paths are updated, and on every **5th execution**.
* Click **About -> Export Source Code (.py)** anytime to save a clean copy of the Python script.

## 9. Troubleshooting
* **Windows-only tools greyed out on Linux/macOS:** Install `wine` or `wine64`, click **Rescan Tools** in **3. Converters**, and re-enable `XGDTool` or `BigPEmu`.
* **SSH/SCP prompts for password:** Set up key-based SSH authentication (`ssh-keygen` + `ssh-copy-id`) and enter your **SSH Key** path in **2. Destinations & Formats**.
* **BigPEmu misses the Developer menu:** Adjust the comma-separated key sequence in **3. Converters** (`BigPEmu Menu Keys`) to match your BigPEmu UI version.

## Automatic Updates (About Tab)

RomSyncStudio includes built-in update checking and self-replacement powered by GitHub Releases (`studmanjack/RomSyncStudio`):

1. **Startup Check:** By default, RomSyncStudio checks GitHub silently 1.5 seconds after launch (`AutoCheckUpdates = True` in `rom_sync_config.txt`). You can toggle **Automatically check for updates on startup** at any time on the **About** tab.
2. **Manual Check:** Click **About → Check for Updates Now** to compare your embedded build commit against `main` immediately.
3. **One-Click Install & Restart:** When an update is available, RomSyncStudio downloads the matching standalone binary for your OS/architecture (or `RomSyncStudio.py` if running from source), creates a `.bak` backup of your current file, swaps in the new build, and restarts automatically.

---

## Automatic Cheat Detection, Merging & Renaming (`.pnach` & `.cht`)

RomSyncStudio handles cheat files both **automatically during standard sync runs** and **on demand** in the **BIOS & Library Sync** tab:

### 1. Automatic Cheat Processing During Sync Runs
- **PlayStation 2 (`.pnach`):** Any `.pnach` file found inside an incoming `ps2` archive (either bundled with a disc image or inside a cheat-only archive) is automatically extracted, normalized to `<CRC>.pnach` (or `<SERIAL>_<CRC>.pnach`), deduplicated, and installed into `cheats/ps2/` on every active destination.
- **GBA on EZ-Flash Omega (`.cht`):** Incoming `.cht` files (loose or inside archives) are converted to ASCII with Windows `CRLF` line endings, matched against the `.gba` ROM's 4-character Game Code, and installed to `CHEAT/eng/<0001-2819>.cht` (or `CHEAT/<ROM_stem>.cht` for homebrew/hacks).
- **RetroArch Systems (`.cht`):** Incoming `.cht` files on Batocera, Raspberry Pi, and Bazzite targets are automatically renamed to `<ROM_stem>.cht` and installed into `<share>/cheats/<system>/`.

### 2. Batch PCSX2 & EZ-Flash Cheat Installers (`BIOS & Library Sync` Tab)
- **PCSX2 Cheat Merger, Renamer & Installer:** Point to a single `.pnach` file or an entire multi-pack cheat directory (e.g., `D:\CHEATS`). RomSyncStudio unifies `SERIAL_CRC.pnach` and `CRC.pnach` files by CRC, removes duplicate `patch=` memory entries, labels `[Widescreen]` and `[No-Interlace]` sections, and installs the clean files directly to `cheats/ps2/`.
- **EZ-Flash Omega Cheat Converter & Renamer:** Select any `.cht` file, its matching `.gba` ROM, and your EZ-Flash SD root to convert and install the cheat file automatically.

### System-Aware Malware & Disguised Archive Scrubber
- Inspects archive file headers prior to unpacking to catch disguised Windows executables.
- Permanently overwrites and unlinks unsafe scripts or executable payloads inside console/handheld archives.
- Leaves legitimate `.exe`, `.bat`, and `.com` files untouched for DOS, ScummVM, Windows 3.1/9x, and retro PC systems.

### No-Intro / Redump DAT Audit, CHD Decompress & Auto-Rename
- Parses standard No-Intro and Redump `.dat` XML files (SHA-1, MD5, CRC32 + size).
- Decompresses `.chd` files back to `.cue`/`.bin` or `.iso` via `chdman` to verify raw disc hashes.
- Supports verifying and renaming `.chd` files in-place or keeping the decompressed `.cue`/`.bin` / `.iso` files, with a Dry Run preview toggle.
---

## R3C Companion Mode & Headless CLI Automation

**R3C Companion Mode** allows RomSyncStudio to consume the pre-verified `Output` library generated by **R3C (ROM Compression Command Center)** without re-encoding or disturbing R3C's folder and metadata structure.

### Enabling R3C Companion Mode
* **In the GUI:** Tick **R3C Companion Mode** on the **Run & Sync** tab (next to *Readmes & Docs*). Your preference is saved automatically to `rom_sync_config.txt` (`r3c_mode = true`) and adds `[R3C Mode]` to the window title.
* **Via Command Line:** Pass `--r3c-mode` when launching `RomSyncStudio.py`.

### Behavior When Active
1. **Pass-Through Sync (No Re-Compression):** Trusts R3C's already-compressed `.chd`, `.rvz`, `.cso`, `.wua`, `.xiso`, and `.dkey` outputs and transfers them directly.
2. **Automatic Quarantine Filtering:** Ignores `0_R3C_QUARANTINE`, `_Recovered`, and `Phantom_WorkZones` so failed dumps or 1G1R duplicates are never copied to target devices.
3. **Multi-Disc Layout Preservation:** Keeps R3C's `.m3u` playlists, `.hidden_discs/` subfolders, and `noload.txt` files intact for Batocera, ES-DE, EmuDeck, and RetroDECK.
4. **Metadata & Artwork Sync:** Automatically copies `gamelist.xml` and `media/` folders alongside your ROMs.

### Headless CLI Flags
Run automated syncs from Windows Task Scheduler, Linux `cron`, or R3C post-batch hooks without opening the GUI:

```bash
python3 RomSyncStudio.py --headless --r3c-mode --source "D:\R3C\Output" [OPTIONS]
```

* `--headless`: Executes the sync pipeline in the terminal without launching Tkinter.
* `--r3c-mode`: Enables R3C Companion Mode pass-through behavior.
* `--source <PATH>`: Overrides the master source root directory (e.g., `D:\R3C\Output`).
* `--targets <LIST>`: Comma-separated destinations (`batocera`, `pi`, `bazzite`, `ezflashomega`).
* `--systems <LIST>`: Comma-separated system IDs (`psx,ps2,saturn,snes`).
* `--config <PATH>`: Path to a custom `rom_sync_config.txt`.
* `--dry-run`: Previews transfers without copying or deleting files.
* `--quiet`: Prints only warnings, errors, and the final summary.

### Automatic Archive & ISO Compatibility Safeguards
* **Nested Archive Extraction:** Automatically unpacks inner `.zip` and `.7z` archives found inside wrapper downloads (up to 2 levels deep).
* **2048-Byte ISO Sector Padding & Fallback:** Pads unaligned `.iso` images with zero bytes to the nearest 2048-byte sector boundary before `chdman createdvd`, and retries with `createcd` if needed.
* **Local & Remote Superseded Cleanup:** When removing older superseded versions after a verified transfer, older local ROMs/archives in the source folder are also moved safely to the Recycle Bin.

## Recent Improvements

- **Multi-Track `.cue` & Encoding-Aware `.md` Readme Handling**: Automatically repairs multi-track `.cue` sheets with comma-to-underscore or punctuation mismatches before `chdman` runs, ignores loose `.py`/`.pyc` helper scripts, and detects UTF-8 or Latin-1/Windows-1252 `.md` readme files so documentation is routed to `/readme/` instead of zipped as a Mega Drive/SNES ROM.
