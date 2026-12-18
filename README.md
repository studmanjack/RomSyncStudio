# RomSyncStudio

**RomSyncStudio** is a portable, cross-platform GUI utility for batch-converting, verifying, deduplicating, and syncing retro video game ROMs, home computer disks, and optical disc images to **Batocera**, **Raspberry Pi** (Batocera / RetroPie / Recalbox), and **Bazzite** (EmuDeck / RetroDECK).

It runs completely cold on **Python 3.10+** using only the Python standard library (`tkinter`), or as a standalone single-file executable on **Windows, Linux, and macOS (`x86_64` & `ARM64`)**.

## Screenshots

| Run & Sync | Sources & Systems |
| :---: | :---: |
| ![Run & Sync](screenshots/01_run_and_sync.png) | ![Sources & Systems](screenshots/02_sources_and_systems.png) |

| Destinations & Formats | Converters |
| :---: | :---: |
| ![Destinations & Formats](screenshots/03_destinations_and_formats.png) | ![Converters](screenshots/04_converters.png) |

---

## Key Features

- **Multi-Target Simultaneous Sync:** Convert and deploy a single source library to **Batocera**, **Raspberry Pi**, and **Bazzite** in one pass, with per-system output format radio buttons tailored independently for each target device.
- **Deferred Source Cleanup:** Holds original source archives and raw disc images until **all selected destinations** have finished converting, verifying, and transferring—protecting multi-target workflows from premature deletion.
- **Smart Parallel Scheduling:** Choose `1`, `2`, or `3` concurrent conversion workers. Automatically caps optical disc conversions (`max 1` disc system on `2` workers; `max 2` on `3` workers) while pairing them with non-blocking cartridge slots.
- **Full System & Format Support:**
  - **Cartridges & Home Computers:** High-compression `.zip` (`7z`), raw extraction, and automatic multi-disk `.m3u` playlist generation (`.dsk`, `.adf`, `.ipf`, `.st`, `.dim`, `.d64`, `.t64`, `.mx1`, `.mx2`, etc.).
  - **Optical CD/DVD Systems:** Verified `.chd` compression (`chdman createcd` / `createdvd` + `verify`) and multi-disc `.m3u` grouping (`.hidden/` or `<Title>.m3u/` subfolder styles).
  - **GameCube & Wii:** Verified Zstd `.rvz` compression (`DolphinTool`).
  - **Original Xbox & Xbox 360:** `.xiso`, `.cso`, `.cci`, `.god`, and `.zar` conversion + integrity verification via [Ashnar2602/XGDTool](https://github.com "Ashnar2602 XGDTool GitHub repository").
  - **Wii U:** Single-file `.wua` packaging (`zarchive`).
  - **Atari Jaguar CD `[EXPERIMENTAL]`:** Automated `BigPEmu.exe * -devmode` `.bigpimg` batch conversion with customizable UI navigation keystrokes.
- **Pre-Transfer Review & Safe Medium Pacing:**
  - Unified pre-transfer review dialog per destination to **Overwrite** or **Discard** duplicates and optionally remove older superseded versions of versioned ROMs/hacks after verified transfer.
  - Adaptive transfer pacing for **External HDD**, **SD Card**, **External SSD**, and **Network (SMB / SSH / SCP)** targets to prevent USB bridge lockouts or Linux I/O buffer saturation.
- **Built-In BIOS Audit & Config Backups:**
  - Human-editable `rom_sync_config.txt` generated automatically on first launch, with automatic backups on initial setup, ROM path updates, and every 5th run.
  - Integrated **BIOS Audit** tab to verify active system BIOS files.
  - **About → Export Source Code** button to extract a clean `.py` copy for personal customization.

---

## Quick Start

### Option 1: Standalone Executable (No Python Required)
1. Download the executable for your OS from the **Releases** page (e.g., `RomSyncStudio-Windows-x64.exe`).
2. **Windows Users:** Download **`RomSyncStudio-Windows-x64-Tools.zip`** from the same Release page and extract its `tools/` folder directly next to `RomSyncStudio-Windows-x64.exe` for instant, zero-configuration converter detection. *(Linux and macOS users should install native builds of `7zz`, `chdman`, `dolphin-emu`, `maxcso`, and `zarchive` via their package manager or place them in `./tools/`.)*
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
---

## Credits & Third-Party Tools

`RomSyncStudio` acts as a front-end orchestrator and relies on the following open-source and community converter tools (distributed separately in `RomSyncStudio-Windows-x64-Tools.zip` under their respective licenses):

| Tool | Author / Project | License |
| :--- | :--- | :--- |
| **7-Zip (`7z`)** | Igor Pavlov ([7-zip.org](https://7-zip.org)) | GNU LGPL-2.1+ |
| **chdman** | MAMEdev Team ([mamedev.org](https://mamedev.org)) | GPL-2.0 / BSD-3-Clause |
| **DolphinTool** | Dolphin Emulator Project ([dolphin-emu.org](https://dolphin-emu.org)) | GPL-2.0+ |
| **maxcso** | Unknown W. Brackets ([github.com/unknownbrackets/maxcso](https://github.com/unknownbrackets/maxcso)) | ISC License |
| **zarchive** | Exzap ([github.com/Exzap/ZArchive](https://github.com/Exzap/ZArchive)) | MIT License |
| **XGDTool** | Ashnar2602 ([github.com/Ashnar2602/XGDTool](https://github.com/Ashnar2602/XGDTool)) — forked from [wiredopposite/XGDTool](https://github.com/wiredopposite/XGDTool) | Open Source |
| **extract-xiso** | XboxDev / in ([https://github.com/XboxDev/extract-xiso](https://github.com/XboxDev/extract-xiso)) | BSD-4-Clause |
| **BigPEmu** | Rich Whitehouse ([richwhitehouse.com](https://richwhitehouse.com)) | Freeware (Author's Terms) |

