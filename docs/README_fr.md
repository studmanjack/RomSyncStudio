# RomSyncStudio — Guide Complet d'Utilisation

🌐 **Languages:** [English](../README.md) | [Español](README_es.md) | [Français](README_fr.md) | [Deutsch](README_de.md) | [Português (pt-BR)](README_pt.md) | [日本語](README_ja.md) | [Українська](README_uk.md) | [简体中文](README_zh.md)

Utilitaire portable multiplateforme pour convertir par lots, vérifier, dédupliquer et synchroniser vos ROMs et images disque.

## Table des Matières
1. [1. Présentation et Plateformes](#sec-1)
2. [2. Fichiers Initiaux](#sec-2)
3. [3. Convertisseurs Externes](#sec-3)
4. [4. Configuration Étape par Étape](#sec-4)
5. [5. Exécution, Conseils et Sécurité](#sec-5)
6. [6. Audit BIOS, Synchro Complète, Codes de Triche, DAT et Mises à Jour](#sec-6)

## 1. Présentation et Plateformes
Fonctionne sur Windows, Linux et macOS (x86_64 et ARM64) via Python 3.10+ ou binaire autonome.
- Cibles : Batocera, Raspberry Pi (Batocera / RetroPie / Recalbox), Bazzite (EmuDeck / RetroDECK) et EZ-Flash Omega / Definitive Edition.
- Formats : .chd, .rvz, .cso, .xiso, .zar, .wua, .zip compressé, listes .m3u multidisques et ROMs décompressées.

## 2. Fichiers Initiaux
Au premier lancement, RomSyncStudio crée automatiquement :
- tools/ : Outils CLI externes (chdman, 7z, DolphinTool, maxcso, zarchive, XGDTool, BigPEmu).
- rom_sync_config.txt et config_backups/ : Configuration INI et sauvegardes automatiques toutes les 5 exécutions.
- logs/RomSyncStudio_run_*.log : Journal détaillé de chaque exécution.

## 3. Convertisseurs Externes
Extrayez RomSyncStudio-Windows-x64-Tools.zip dans tools/ à côté de l'exécutable puis cliquez sur Rechercher les outils :
- 7z / 7zz, chdman et DolphinTool : Extraction et compression vérifiée .zip, .chd et .rvz.
- maxcso, zarchive, XGDTool et BigPEmu : Support PSP .cso, Wii U .wua, Xbox .xiso/.zar et Atari Jaguar CD [EXPÉRIMENTAL].

## 4. Configuration Étape par Étape

- Onglet 1 (Sources) : Sous-dossiers NEW/ pour cartouches et dossiers racines pour CD/DVD.
- Onglet 2 (Destinations) : Préréglage, Local/SMB ou SSH/SCP, support (Auto) et format cible par système.
- Onglet 3 (Convertisseurs) : Vérifiez les chemins et enregistrez.

## 5. Exécution, Conseils et Sécurité

- 1, 2 ou 3 processus parallèles avec revue des doublons et nettoyage différé vers la Corbeille après réussite de toutes les cibles.
- EBOOTs PS1 (.pbp) : Placez-les toujours dans 'psx' (jamais dans 'psp'). Jeux multidisques et micro-ordinateurs (PC-88, PC-98, MSX, .d88, .hdm, .fdi, .dsk) en fichiers séparés ou dans une seule archive .zip/.7z (Disk 1 ou Disk A) regroupés en .m3u non compressés ; pour PC-98, les ensembles .hdi + dosbox-x.conf + .map sont regroupés en dossiers .pc.
- Filtre de sécurité : Bloque les exécutables dissimulés dans les archives consoles tout en préservant .exe/.bat pour DOS/ScummVM/PC.

## 6. Audit BIOS, Synchro Complète, Codes de Triche, DAT et Mises à Jour

- Audit BIOS et Synchro complète de bibliothèque sans supprimer les fichiers locaux.
- Codes .pnach et .cht : Fusion et renommage automatique pour PCSX2, RetroArch et EZ-Flash Omega (GameID2cht.bin).
- Audit DAT No-Intro/Redump : Décompresse .chd pour vérifier SHA-1/MD5/CRC32 et renomme avec mode Simulation (Dry Run).
- Mises à jour GitHub : Vérifie au démarrage ou à la demande, sauvegarde l'ancien binaire en .bak et redémarre.

## Mode Compagnon R3C et Automatisation CLI Headless
- Cochez Mode Compagnon R3C (--r3c-mode) sous Exécuter &amp; Sync pour synchroniser les sorties R3C déjà vérifiées sans recompression, ignorer la quarantaine et conserver .hidden_discs/, gamelist.xml et media/.
- CLI Headless (--headless) : python3 RomSyncStudio.py --headless --r3c-mode --source "D:\R3C\Output" --dry-run

### Protections Automatiques d'Archives et d'ISO
* **Extraction d'Archives Imbriquées :** Décompresse automatiquement les archives `.zip` et `.7z` internes (jusqu'à 2 niveaux de profondeur).
* **Alignement de Secteurs ISO 2048 Octets :** Complète les images `.iso` non alignées jusqu'à la limite de secteur de 2048 octets avant `chdman createdvd`, avec repli sur `createcd` si nécessaire.
* **Nettoyage Local et Distant des Anciennes Versions :** Lors de la suppression des versions obsolètes après un transfert vérifié, les anciens fichiers locaux sont également déplacés vers la Corbeille.
