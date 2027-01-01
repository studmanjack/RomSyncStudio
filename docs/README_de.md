# RomSyncStudio — Vollständiges Benutzerhandbuch

🌐 **Languages:** [English](../README.md) | [Español](README_es.md) | [Français](README_fr.md) | [Deutsch](README_de.md) | [Português (pt-BR)](README_pt.md) | [日本語](README_ja.md) | [Українська](README_uk.md) | [简体中文](README_zh.md)

Portables plattformübergreifendes Tool zum Konvertieren, Prüfen, Deduplizieren und Synchronisieren von ROMs und Disc-Images.

## Inhaltsverzeichnis
1. [1. Überblick & Plattformen](#sec-1)
2. [2. Startdateien & Ordnerstruktur](#sec-2)
3. [3. Externe Konverter](#sec-3)
4. [4. Schritt-für-Schritt-Konfiguration](#sec-4)
5. [5. Ausführung, Hinweise & Sicherheit](#sec-5)
6. [6. BIOS-Audit, Voll-Sync, Cheats, DAT & Updates](#sec-6)

## 1. Überblick & Plattformen
Läuft unter Windows, Linux und macOS (x86_64 & ARM64) mit Python 3.10+ oder als Standalone-Binary.
- Ziele: Batocera, Raspberry Pi (Batocera / RetroPie / Recalbox), Bazzite (EmuDeck / RetroDECK) und EZ-Flash Omega / Definitive Edition.
- Formate: .chd, .rvz, .cso, .xiso, .zar, .wua, .zip-Komprimierung, Multi-Disc-.m3u und unkomprimierte ROMs.

## 2. Startdateien & Ordnerstruktur
Beim ersten Start werden automatisch erstellt:
- tools/: Externe CLI-Konverter (chdman, 7z, DolphinTool, maxcso, zarchive, XGDTool, BigPEmu).
- rom_sync_config.txt & config_backups/: INI-Konfiguration und automatische Backups alle 5 Durchläufe.
- logs/RomSyncStudio_run_*.log: Ausführliches Protokoll jedes Durchlaufs.

## 3. Externe Konverter
Entpacken Sie RomSyncStudio-Windows-x64-Tools.zip nach tools/ und klicken Sie auf Tools neu scannen:
- 7z / 7zz, chdman & DolphinTool: Extraktion und verifizierte Komprimierung für .zip, .chd und .rvz.
- maxcso, zarchive, XGDTool & BigPEmu: PSP .cso, Wii U .wua, Xbox .xiso/.zar und Atari Jaguar CD [EXPERIMENTELL].

## 4. Schritt-für-Schritt-Konfiguration

- Tab 1 (Quellen): NEW-Unterordner für Module, Stammordner für CD/DVD.
- Tab 2 (Ziele): Vorlage, Lokal/SMB oder SSH/SCP, Speichermedium (Auto) und Zielformat pro System.
- Tab 3 (Konverter): Pfade prüfen und speichern.

## 5. Ausführung, Hinweise & Sicherheit

- 1, 2 oder 3 parallele Worker mit Duplikat-Prüfung und verzögertem Papierkorb-Cleanup nach Abschluss aller Ziele.
- PS1-.pbp-EBOOTs: Immer in 'psx' ablegen (niemals in 'psp'). Multi-Disc-Spiele und Heimcomputer-Sets (PC-88, PC-98, MSX, .d88, .hdm, .fdi, .dsk) werden lose oder aus einzelnen .zip/.7z-Archiven (Disk 1 oder Disk A) unkomprimiert als .m3u gruppiert; für PC-98 werden .hdi + dosbox-x.conf + .map automatisch in .pc-Ordner gebündelt.
- Sicherheitsfilter: Blockiert versteckte Windows-Executables in Konsolen-Archiven, behält aber legitime .exe/.bat für DOS/ScummVM/PC.

## 6. BIOS-Audit, Voll-Sync, Cheats, DAT & Updates

- BIOS-Audit und vollständige Bibliothekssynchronisierung ohne Löschen lokaler Dateien.
- .pnach & .cht Cheats: Automatische Zusammenführung und Umbenennung für PCSX2, RetroArch und EZ-Flash Omega (GameID2cht.bin).
- No-Intro/Redump DAT-Audit: Entpackt .chd zur Prüfung von SHA-1/MD5/CRC32 und benennt mit Dry-Run-Vorschau um.
- GitHub-Updates: Prüft beim Start oder manuell, sichert die alte Datei als .bak und startet neu.

## R3C-Begleitmodus & Headless-CLI-Automatisierung
- Aktivieren Sie den R3C-Begleitmodus (--r3c-mode) unter Start &amp; Sync, um bereits geprüfte R3C-Ausgaben ohne Neukomprimierung zu übertragen, Quarantäne-Ordner zu ignorieren und .hidden_discs/, gamelist.xml sowie media/ beizubehalten.
- Headless-CLI (--headless): python3 RomSyncStudio.py --headless --r3c-mode --source "D:\R3C\Output" --dry-run

### Automatische Archiv- & ISO-Kompatibilitätsschutzfunktionen
* **Verschachtelte Archiv-Entpackung:** Entpackt automatisch innere `.zip`- und `.7z`-Archive in Wrapper-Downloads (bis zu 2 Ebenen tief).
* **2048-Byte-ISO-Sektorausrichtung & Fallback:** Füllt nicht ausgerichtete `.iso`-Images vor `chdman createdvd` auf eine 2048-Byte-Sektorgrenze auf und wechselt bei Bedarf auf `createcd`.
* **Lokale & Entfernte Bereinigung Alter Versionen:** Beim Entfernen älterer ersetzter Versionen nach verifizierter Übertragung werden auch ältere lokale Dateien sicher in den Papierkorb verschoben.
