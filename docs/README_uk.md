# RomSyncStudio — Повний посібник користувача

🌐 **Languages:** [English](../README.md) | [Español](README_es.md) | [Français](README_fr.md) | [Deutsch](README_de.md) | [Português (pt-BR)](README_pt.md) | [日本語](README_ja.md) | [Українська](README_uk.md) | [简体中文](README_zh.md)

Портативна утиліта для конвертації, перевірки, дедуплікації та синхронізації ROM і образів дисків.

## Зміст
1. [1. Огляд та платформи](#sec-1)
2. [2. Початкові файли](#sec-2)
3. [3. Зовнішні конвертери](#sec-3)
4. [4. Налаштування та запуск](#sec-4)
5. [5. BIOS, чити, DAT та оновлення](#sec-5)

## 1. Огляд та платформи
Працює на Windows, Linux та macOS (x86_64 і ARM64) через Python 3.10+ або автономний файл.
- Цілі: Batocera, Raspberry Pi (Batocera / RetroPie / Recalbox), Bazzite (EmuDeck / RetroDECK) та EZ-Flash Omega / Definitive Edition.
- Формати: .chd, .rvz, .cso, .xiso, .zar, .wua, стиснені .zip, плейлисти .m3u та розпаковані ROM.

## 2. Початкові файли
При першому запуску автоматично створюються:
- tools/: Зовнішні CLI-конвертери (chdman, 7z, DolphinTool, maxcso, zarchive, XGDTool, BigPEmu).
- rom_sync_config.txt і config_backups/: Конфігурація INI та резервні копії кожні 5 запусків.
- logs/RomSyncStudio_run_*.log: Детальний журнал кожного сеансу.

## 3. Зовнішні конвертери
Розпакуйте RomSyncStudio-Windows-x64-Tools.zip у tools/ та натисніть Пересканувати інструменти:
- 7z / 7zz, chdman і DolphinTool: Розпакування та перевірене стиснення .zip, .chd і .rvz.
- maxcso, zarchive, XGDTool і BigPEmu: Підтримка PSP .cso, Wii U .wua, Xbox .xiso/.zar та Atari Jaguar CD [ЕКСПЕРИМЕНТАЛЬНО].

## 4. Налаштування та запуск

- Підпапки NEW/ для картриджів, кореневі папки для CD/DVD. EBOOT .pbp для PS1 розміщуйте лише в 'psx'.
- 1–3 паралельні потоки, перевірка дублікатів, відкладене видалення в Кошик та фільтр безпеки архівів.

## 5. BIOS, чити, DAT та оновлення

- Перевірка BIOS, повна синхронізація бібліотеки, об'єднання .pnach/.cht та аудит DAT No-Intro/Redump (Dry Run).
- Автоматичні оновлення GitHub із резервною копією .bak.

## Режим супутника R3C та автоматизація Headless CLI
- Увімкніть Режим супутника R3C (--r3c-mode) на вкладці Запуск і синхронізація, щоб переносити перевірені файли R3C без повторного стиснення, ігноруючи карантин і зберігаючи .hidden_discs/, gamelist.xml та media/.
- Headless CLI (--headless): python3 RomSyncStudio.py --headless --r3c-mode --source "D:\R3C\Output" --dry-run
