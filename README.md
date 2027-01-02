# RomSyncStudio

🌐 **Languages:** [English](README.md) | [Español](docs/README_es.md) | [Français](docs/README_fr.md) | [Deutsch](docs/README_de.md) | [Português (pt-BR)](docs/README_pt.md) | [日本語](docs/README_ja.md) | [Українська](docs/README_uk.md) | [简体中文](docs/README_zh.md)

**RomSyncStudio** is a portable, cross-platform GUI utility for batch-converting, verifying, deduplicating, and syncing retro video game ROMs, home computer disks, and optical disc images to **Batocera**, **Raspberry Pi** (Batocera / RetroPie / Recalbox), **Bazzite** (EmuDeck / RetroDECK), and **EZ-Flash Omega / Definitive Edition**.

It runs completely cold on **Python 3.10+** using only the Python standard library (`tkinter`), or as a standalone single-file executable on **Windows, Linux, and macOS (`x86_64` & `ARM64`)**.

---

## Supported Interface Languages

RomSyncStudio includes built-in localization selectable under **About -> Interface Language**:

<table>
  <tr>
    <td valign="top">
      <ul>
        <li><strong>English</strong> (<code>en</code>)</li>
        <li><strong>Español</strong> (<code>es</code>)</li>
        <li><strong>Français</strong> (<code>fr</code>)</li>
        <li><strong>Deutsch</strong> (<code>de</code>)</li>
        <li><strong>Português (pt-BR)</strong> (<code>pt</code>)</li>
        <li><strong>日本語</strong> (<code>ja</code>)</li>
        <li><strong>Українська</strong> (<code>uk</code>)</li>
        <li><strong>简体中文</strong> (<code>zh</code>)</li>
      </ul>
    </td>
    <td valign="top">
      <img src="screenshots/about_language_dropdown.png" alt="Interface Language Dropdown" height="225">
    </td>
  </tr>
</table>

## Key Features

- **Multi-Track `.cue` & Encoding-Aware `.md` Readme Handling**: Automatically repairs multi-track `.cue` sheets with comma-to-underscore or punctuation mismatches before `chdman` runs, ignores loose `.py`/`.pyc` helper scripts, and detects UTF-8 or Latin-1/Windows-1252 `.md` readme files so documentation is routed to `/readme/` instead of zipped as a Mega Drive/SNES ROM.

- **Live Stage & Per-Disc Progress Bar:** Displays active systems, current task stage (`extracting`, `compressing`, `verifying`, `transferring`), and real-time completion percentages streamed from `chdman` and `DolphinTool`, plus a startup toast notification if converters are missing.
- **CD/DVD Archive & Uncompressed Disc Folder Processing + `NEW` Subfolders:** Standard conversion processes both incoming `.zip`/`.7z`/`.rar` archives and uncompressed game folders (containing `.cue`, `.gdi`, `.iso`, or `.ccd` files) in root CD/DVD folders—never touching existing `.chd`/`.rvz`/`.m3u` libraries—and offers to create `NEW` subfolders for cartridge and home computer systems.
- **Automatic Cheat Detection, Renaming & Merging (`.pnach` & `.cht`):**
  - **During Sync Runs:** Automatically extracts, normalizes, renames, and installs `.pnach` (PCSX2 `<CRC>.pnach`) and `.cht` (RetroArch `<ROM_stem>.cht` & EZ-Flash Omega `CHEAT/eng/<0001-2819>.cht`) files found loose or bundled inside ROM/cheat archives.
  - **Batch Cheat Tools (`BIOS & Library Sync` tab):** Built-in **PCSX2 Cheat Merger, Renamer & Installer** (merges multi-collection `.pnach` folders, deduplicates `patch=` lines, preserves `[Widescreen]`/`[No-Interlace]` headers, and installs to `cheats/ps2/`) alongside the **EZ-Flash Omega Cheat Converter & Renamer**.
- **No-Intro / Redump DAT Audit, CHD Decompress & Auto-Rename (BIOS & Library Sync tab):** Parses standard No-Intro and Redump `.dat` XML files (indexed by SHA-1, MD5, and CRC32 + size), decompresses `.chd` images back to `.cue`/`.bin` (`chdman extractcd`) or `.iso` (`chdman extractdvd`) for verification, and supports both in-place `.chd` renaming and keeping decompressed `.cue`/`.bin` or `.iso` files with a **Dry Run** preview mode.
- **BIOS & Full Library Sync Tab:** Compares all local base ROM folders against a target destination to transfer missing games and newer translation/hack versions without disturbing existing libraries.

- **Multi-Target Simultaneous Sync:** Convert and deploy a single source library to **Batocera**, **Raspberry Pi**, **Bazzite**, and **EZ-Flash Omega** in one pass, with per-system output format radio buttons tailored independently for each target device.
- **System-Aware Malware & Disguised Archive Scrubber:** Validates archive headers before extraction (blocking disguised Windows PE binaries hidden inside `.zip`/`.7z`/`.iso` files), strips malicious scripts and executable payloads from console/handheld archives via permanent byte-overwrite destruction, and preserves legitimate `.exe`/`.bat`/`.com` files for DOS, ScummVM, Windows 3.1/9x, and retro PC systems.
- **Deferred Source Cleanup:** Holds original source archives and raw disc images until **all selected destinations** have finished converting, verifying, and transferring—protecting multi-target workflows from premature deletion.
- **Smart Parallel Scheduling:** Choose `1`, `2`, or `3` concurrent conversion workers. Automatically caps optical disc conversions (`max 1` disc system on `2` workers; `max 2` on `3` workers) while pairing them with non-blocking cartridge slots.
- **Full System & Format Support:**
  - **Cartridges & Home Computers:** High-compression `.zip` (`7z`), raw extraction, automatic multi-disk `.m3u` playlist generation for both loose files and single-archive multi-disk sets (`.dsk`, `.adf`, `.ipf`, `.st`, `.dim`, `.d64`, `.t64`, `.d88`, `.hdm`, `.fdi`, `.mx1`, `.mx2`, including `(Disk 1)` and `(Disk A)` naming), and automatic PC-98 `.pc` directory bundling (`.hdi` + `dosbox-x.conf` + `.map`).
  - **Optical CD/DVD Systems:** Verified `.chd` compression (`chdman createcd` / `createdvd` + `verify`), automatic non-ASCII/Unicode filename and `.cue` sheet sanitization before `chdman` runs, and multi-disc `.m3u` grouping (`.hidden/` or `<Title>.m3u/` subfolder styles).
  - **GameCube & Wii:** Verified Zstd `.rvz` compression (`DolphinTool`).
  - **Original Xbox & Xbox 360:** `.xiso`, `.cso`, `.cci`, `.god`, and `.zar` conversion + integrity verification via [Ashnar2602/XGDTool](https://github.com).
  - **Wii U:** Single-file `.wua` packaging (`zarchive`).
  - **Atari Jaguar CD `[EXPERIMENTAL]`:** Automated `BigPEmu.exe * -devmode` `.bigpimg` batch conversion with customizable UI navigation keystrokes.
- **Pre-Transfer Review & Safe Medium Pacing:**
  - Unified pre-transfer review dialog per destination to **Overwrite** or **Discard** duplicates and optionally remove older superseded versions of versioned ROMs/hacks at both the destination and local source folder (via Recycle Bin) after verified transfer.
  - Adaptive transfer pacing for **External HDD**, **SD Card**, **External SSD**, and **Network (SMB / SSH / SCP)** targets to prevent USB bridge lockouts or Linux I/O buffer saturation.
- **Automatic GitHub Updates:** Checks `studmanjack/RomSyncStudio` in the background on startup (toggleable under **About**) or on demand via **Check for Updates Now**, downloading the platform-matched binary (or `RomSyncStudio.py`), backing up the previous build to `.bak`, and restarting automatically.
- **Built-In BIOS Audit & Config Backups:**
  - Human-editable `rom_sync_config.txt` generated automatically on first launch, with automatic backups on initial setup, ROM path updates, and every 5th run, plus real-time verbose logs written to logs/RomSyncStudio_run_YYYYMMDD_HHMMSS.log.
  - Integrated **BIOS Audit** tab to verify active system BIOS files.
  - **About → Export Source Code** button to extract a clean `.py` copy for personal customization.

---

## R3C Companion Mode & Headless CLI Automation

RomSyncStudio includes a built-in **R3C Companion Mode** (`--r3c-mode`) and a **Headless CLI Runner** (`--headless`) so it can operate either standalone or as an automated downstream deployment engine for **[R3C (ROM Compression Command Center)](https://github.com)**.

### What R3C Companion Mode Does
Enable **R3C Companion Mode** on the **Run & Sync** tab (or pass `--r3c-mode` on launch) when pointing RomSyncStudio at an R3C `Output` directory:
* **Skips Re-Compression:** Trusts R3C's already-verified `.chd`, `.rvz`, `.cso`, `.wua`, `.xiso`, and `.dkey` outputs and syncs them directly without re-encoding.
* **Ignores Quarantine & Recovery Directories:** Automatically excludes `0_R3C_QUARANTINE`, `_Recovered`, and `Phantom_WorkZones` so unverified dumps or 1G1R duplicates are never pushed to target devices.
* **Preserves Multi-Disc Layouts:** Keeps R3C's `.m3u` playlists, `.hidden_discs/` subfolders, and `noload.txt` files intact for Batocera, ES-DE, EmuDeck, and RetroDECK.
* **Syncs Scraped Metadata & Artwork:** Automatically transfers `gamelist.xml` and `media/` folders alongside your ROMs.

### Headless CLI Usage
Run RomSyncStudio without opening the Tkinter GUI—ideal for post-batch hooks, Windows Task Scheduler, or Linux `cron` jobs:

```bash
python3 RomSyncStudio.py --headless [OPTIONS]
```

| Flag | Description |
| :--- | :--- |
| `--headless` | Runs the sync pipeline directly in the terminal without initializing the GUI. |
| `--r3c-mode` | Activates R3C Companion Mode (pass-through sync, `.hidden_discs` + `gamelist.xml` preservation, quarantine exclusions). |
| `--source <PATH>` | Overrides the master source root directory (for example, `D:\R3C\Output`). |
| `--targets <LIST>` | Comma-separated list of targets to sync (`batocera`, `pi`, `bazzite`, `ezflashomega`). Defaults to `active_targets` in `rom_sync_config.txt`. |
| `--systems <LIST>` | Comma-separated system IDs to sync (for example, `psx,ps2,saturn,snes`). Defaults to all enabled systems. |
| `--config <PATH>` | Uses a custom `rom_sync_config.txt` file instead of the default config in the app folder. |
| `--dry-run` | Simulates transfers and prints what would be copied or upgraded without writing files. |
| `--quiet` | Suppresses per-file progress lines, outputting only warnings, errors, and the final summary. |

#### Example CLI Commands
```bash
# Preview an R3C Output sync without copying files
python3 RomSyncStudio.py --headless --r3c-mode --source "D:\R3C\Output" --dry-run

# Sync specific R3C-processed systems to Batocera and Bazzite
python3 RomSyncStudio.py --headless --r3c-mode --source "D:\R3C\Output" --targets batocera,bazzite --systems psx,ps2,gamecube

# Launch the GUI pre-configured in R3C Companion Mode
python3 RomSyncStudio.py --r3c-mode
```
## Quick Start

### Option 1: Standalone Executable (No Python Required)
1. Download the executable for your OS from the **Releases** page (for example, `RomSyncStudio-Windows-x64.exe`).
2. **Windows Users:** Download **`RomSyncStudio-Windows-x64-Tools.zip`** from the same Release page and extract its `tools/` folder right next to `RomSyncStudio-Windows-x64.exe` for instant auto-detection. *(Linux and macOS users should install native `7zz`, `chdman`, `dolphin-emu`, `maxcso`, and `zarchive` via their package manager or place them in `./tools/`.)*
3. Double-click `RomSyncStudio` to launch. On first run, it automatically creates `rom_sync_config.txt`, `config_backups/`, and detects all converters inside `tools/`.

### Option 2: Run Cold from Python (Zero `pip install` Required)
```bash
python3 RomSyncStudio.py
```
*(Note: On some Linux distributions, install `python3-tk` via your package manager if Tkinter is not included with Python.)*

---

## External Converter Tools (`./tools/`)

`RomSyncStudio` automatically detects converters placed in `./tools/` alongside the application or in your system `PATH`:

| Tool | Purpose | Platforms |
| :--- | :--- | :--- |
| **`7z` / `7zz`** | Archive extraction & `.zip` compression | Windows, Linux, macOS |
| **`chdman`** | CD/DVD `.chd` creation & verification (from MAME) | Windows, Linux, macOS |
| **`DolphinTool`** | GameCube / Wii `.rvz` conversion & verification | Windows, Linux, macOS |
| **`maxcso`** | PSP `.cso` compression / decompression | Windows, Linux, macOS |
| **`zarchive`** | Wii U `.wua` archive packaging | Windows, Linux, macOS |
| **`XGDTool`** | Xbox / Xbox 360 `.xiso`, `.cso`, `.cci`, `.god`, `.zar` | Windows (or Linux/macOS via Wine) |
| **`BigPEmu`** | Atari Jaguar CD `.bigpimg` `[EXPERIMENTAL]` | Windows (or Linux/macOS via Wine) |

---

## Helpful Tips
- **Disc vs. Cartridge Source Folders:** Point cartridge systems to a `NEW/` subfolder (e.g., `D:\ROMS\snes\NEW`) and point CD/DVD systems directly to their root ROM folder (e.g., `D:\ROMS\saturn`) to avoid slow multi-gigabyte file moves after conversion.
- **PlayStation 1 EBOOTs:** Always place PS1 `.pbp` files in your **`psx`** folder—not `psp`—when emulating.



