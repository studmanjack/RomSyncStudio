# RomSyncStudio — 完整用户指南

🌐 **Languages:** [English](../README.md) | [Español](README_es.md) | [Français](README_fr.md) | [Deutsch](README_de.md) | [Português (pt-BR)](README_pt.md) | [日本語](README_ja.md) | [Українська](README_uk.md) | [简体中文](README_zh.md)

便携式跨平台图形工具，用于批量转换、校验、去重并同步复古游戏 ROM 和光盘镜像。

## 目录
1. [1. 概述与支持平台](#sec-1)
2. [2. 首次运行文件](#sec-2)
3. [3. 外部转换工具设置](#sec-3)
4. [4. 配置与运行提示](#sec-4)
5. [5. BIOS 验证、金手指、DAT 与自动更新](#sec-5)

## 1. 概述与支持平台
支持 Windows、Linux 和 macOS (x86_64 与 ARM64)，可通过 Python 3.10+ 或独立可执行文件运行。
- 目标设备: Batocera、Raspberry Pi (Batocera / RetroPie / Recalbox)、Bazzite (EmuDeck / RetroDECK) 及 EZ-Flash Omega / Definitive Edition。
- 输出格式: .chd、.rvz、.cso、.xiso、.zar、.wua、.zip 压缩、多盘 .m3u 以及未压缩 ROM。

## 2. 首次运行文件
首次启动时会自动在程序旁生成:
- tools/: 外部 CLI 转换工具 (chdman, 7z, DolphinTool, maxcso, zarchive, XGDTool, BigPEmu)。
- rom_sync_config.txt 与 config_backups/: INI 配置文件及每 5 次运行自动备份。
- logs/RomSyncStudio_run_*.log: 每次同步的详细日志。

## 3. 外部转换工具设置
将 RomSyncStudio-Windows-x64-Tools.zip 解压到程序旁的 tools/ 目录并点击重新扫描工具:
- 7z / 7zz、chdman 与 DolphinTool: .zip、.chd 和 .rvz 的解压与校验压缩。
- maxcso、zarchive、XGDTool 与 BigPEmu: 支持 PSP .cso、Wii U .wua、Xbox .xiso/.zar 和 Atari Jaguar CD [实验性]。

## 4. 配置与运行提示

- 卡带使用 NEW/ 子文件夹，CD/DVD 使用根目录。PS1 .pbp EBOOT 必须放入 'psx' (而非 'psp')。
- 支持 1–3 个并行任务、重复文件确认、所有目标完成后移入回收站及安全过滤。

## 5. BIOS 验证、金手指、DAT 与自动更新

- BIOS 检查、完整游戏库同步、.pnach/.cht 金手指合并以及 No-Intro/Redump DAT 校验 (Dry Run)。
- GitHub 自动更新，备份旧程序为 .bak 并自动重启。

## R3C 协同模式与无头 CLI 自动化
- 在运行与同步选项卡中勾选 R3C 协同模式（--r3c-mode），可直接同步已验证的 R3C 输出而无需重新压缩，自动忽略隔离目录并保留 .hidden_discs/、gamelist.xml 和 media/。
- 无头 CLI (--headless): python3 RomSyncStudio.py --headless --r3c-mode --source "D:\R3C\Output" --dry-run

### 自动归档与 ISO 兼容性保护
* **嵌套压缩包自动解压：** 自动解压封装下载包内的内层 `.zip` 和 `.7z` 文件（最多支持 2 层嵌套）。
* **2048 字节 ISO 扇区对齐与回退：** 在运行 `chdman createdvd` 前，自动将未对齐的 `.iso` 镜像补零至 2048 字节扇区边界，必要时自动回退至 `createcd`。
* **本地与目标端旧版本清理：** 在验证传输完成后删除被替代的旧版本时，本地源文件夹中的旧版本 ROM/压缩包也会安全移至回收站。
