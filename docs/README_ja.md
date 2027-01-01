# RomSyncStudio — 完全ユーザーガイド

🌐 **Languages:** [English](../README.md) | [Español](README_es.md) | [Français](README_fr.md) | [Deutsch](README_de.md) | [Português (pt-BR)](README_pt.md) | [日本語](README_ja.md) | [Українська](README_uk.md) | [简体中文](README_zh.md)

ROMやディスクイメージの一括変換・検証・重複除外・同期を行うポータブルGUIツール。

## 目次
1. [1. 概要と対応プラットフォーム](#sec-1)
2. [2. 初回生成ファイル](#sec-2)
3. [3. 外部変換ツールのセットアップ](#sec-3)
4. [4. ステップバイステップ設定](#sec-4)
5. [5. 実行・注意点・セキュリティ](#sec-5)
6. [6. BIOS監査・フル同期・チート・DAT・自動更新](#sec-6)

## 1. 概要と対応プラットフォーム
Windows、Linux、macOS (x86_64 / ARM64) で Python 3.10+ または単体実行ファイルとして動作します。
- 同期先: Batocera、Raspberry Pi (Batocera / RetroPie / Recalbox)、Bazzite (EmuDeck / RetroDECK)、EZ-Flash Omega / Definitive Edition。
- 出力形式: .chd、.rvz、.cso、.xiso、.zar、.wua、.zip圧縮、複数ディスク .m3u、非圧縮ROM。

## 2. 初回生成ファイル
初回起動時に以下が自動作成されます:
- tools/: 外部CLI変換ツール (chdman, 7z, DolphinTool, maxcso, zarchive, XGDTool, BigPEmu)。
- rom_sync_config.txt & config_backups/: INI設定ファイルと5回実行ごとの自動バックアップ。
- logs/RomSyncStudio_run_*.log: 各実行の詳細ログ。

## 3. 外部変換ツールのセットアップ
Windows版は RomSyncStudio-Windows-x64-Tools.zip を tools/ に展開し、「ツールを再スキャン」を押します:
- 7z / 7zz, chdman, DolphinTool: .zip、.chd、.rvz の展開と検証付き圧縮。
- maxcso, zarchive, XGDTool, BigPEmu: PSP .cso、Wii U .wua、Xbox .xiso/.zar、Atari Jaguar CD [実験的] に対応。

## 4. ステップバイステップ設定

- タブ1 (ソース): カートリッジは NEW/ サブフォルダ、CD/DVDはルートフォルダを指定。
- タブ2 (出力先): プリセット、Local/SMB または SSH/SCP、メディア(Auto)、出力形式を選択。
- タブ3 (変換ツール): パスを確認して保存。

## 5. 実行・注意点・セキュリティ

- 1〜3個の並列ワーカー、重複確認ダイアログ、全出力先成功後のゴミ箱移動に対応。
- PS1 .pbp EBOOT: 'psp'ではなく必ず'psx'に配置。複数ディスクやホームコンピュータ (PC-88/PC-98/MSX, .d88/.hdm/.fdi/.dsk) は個別ファイルも単一 .zip/.7z 内セット (Disk 1 / Disk A) も非圧縮で .m3u に自動グループ化され、PC-98 の .hdi + dosbox-x.conf + .map は .pc フォルダに自動バンドルされます。
- セキュリティ検査: コンソール向けアーカイブ内の不正な実行ファイルを除去し、DOS/ScummVM/PCの正規 .exe/.bat は保持。

## 6. BIOS監査・フル同期・チート・DAT・自動更新

- BIOS監査とローカルファイルを削除せずに行うライブラリ完全同期。
- .pnach & .cht チート: PCSX2、RetroArch、EZ-Flash Omega (GameID2cht.bin) 向けの自動統合・リネーム。
- No-Intro/Redump DAT監査: .chd を展開して SHA-1/MD5/CRC32 を検証し、Dry Run プレビュー付きで自動リネーム。
- GitHub自動更新: 起動時または手動で最新版を確認し、旧バイナリを .bak 保存して再起動。

## R3C連携モードとHeadless CLI自動化
- 実行と同期タブでR3C連携モード（--r3c-mode）を有効にすると、検証済みのR3C出力を再圧縮せずに直接同期し、隔離フォルダを除外して .hidden_discs/・gamelist.xml・media/ を保持します。
- Headless CLI (--headless): python3 RomSyncStudio.py --headless --r3c-mode --source "D:\R3C\Output" --dry-run

### アーカイブおよび ISO 互換性の自動保護機能
* **ネストされたアーカイブの自動展開:** ラッパーアーカイブ内の `.zip` および `.7z` ファイルを自動的に展開します（最大2階層）。
* **2048バイト ISO セクタ補正とフォールバック:** セクタ境界が揃っていない `.iso` イメージを `chdman createdvd` 実行前に 2048 バイト境界へゼロ埋め補正し、必要に応じて `createcd` で再試行します。
* **ローカルおよび転送先の旧バージョン整理:** 検証済み転送後に古いバージョンを削除する際、ローカルフォルダ内の旧バージョンの ROM やアーカイブも安全にごみ箱へ移動します。
