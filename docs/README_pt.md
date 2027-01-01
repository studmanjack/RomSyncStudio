# RomSyncStudio — Guia Completo do Usuário

🌐 **Languages:** [English](../README.md) | [Español](README_es.md) | [Français](README_fr.md) | [Deutsch](README_de.md) | [Português (pt-BR)](README_pt.md) | [日本語](README_ja.md) | [Українська](README_uk.md) | [简体中文](README_zh.md)

Utilitário portátil multiplataforma para converter em lote, verificar, desduplicar e sincronizar ROMs e imagens de disco.

## Índice
1. [1. Visão Geral e Plataformas](#sec-1)
2. [2. Arquivos Iniciais](#sec-2)
3. [3. Conversores Externos](#sec-3)
4. [4. Configuração Passo a Passo](#sec-4)
5. [5. Execução, Dicas e Segurança](#sec-5)
6. [6. Auditoria BIOS, Sincronização, Cheats, DAT e Atualizações](#sec-6)

## 1. Visão Geral e Plataformas
Compatível com Windows, Linux e macOS (x86_64 e ARM64) via Python 3.10+ ou executável independente.
- Destinos: Batocera, Raspberry Pi (Batocera / RetroPie / Recalbox), Bazzite (EmuDeck / RetroDECK) e EZ-Flash Omega / Definitive Edition.
- Formatos: .chd, .rvz, .cso, .xiso, .zar, .wua, .zip compactado, listas .m3u multidisco e ROMs descompactadas.

## 2. Arquivos Iniciais
Na primeira execução são criados automaticamente:
- tools/: Binários CLI externos (chdman, 7z, DolphinTool, maxcso, zarchive, XGDTool, BigPEmu).
- rom_sync_config.txt e config_backups/: Configuração INI e backups automáticos a cada 5 execuções.
- logs/RomSyncStudio_run_*.log: Log detalhado de cada sessão.

## 3. Conversores Externos
Extraia RomSyncStudio-Windows-x64-Tools.zip em tools/ ao lado do executável e clique em Reescanear Ferramentas:
- 7z / 7zz, chdman e DolphinTool: Extração e compactação verificada .zip, .chd e .rvz.
- maxcso, zarchive, XGDTool e BigPEmu: Suporte a PSP .cso, Wii U .wua, Xbox .xiso/.zar e Atari Jaguar CD [EXPERIMENTAL].

## 4. Configuração Passo a Passo

- Aba 1 (Origens): Subpastas NEW/ para cartuchos e pastas raiz para CD/DVD.
- Aba 2 (Destinos): Predefinição, Local/SMB ou SSH/SCP, mídia (Auto) e formato por sistema.
- Aba 3 (Conversores): Verifique os caminhos e salve.

## 5. Execução, Dicas e Segurança

- 1, 2 ou 3 tarefas paralelas com revisão de duplicados e limpeza adiada para a Lixeira após todos os destinos concluírem.
- EBOOTs .pbp de PS1: Coloque sempre em 'psx' (nunca em 'psp'). Jogos multidisco e computadores (PC-88, PC-98, MSX, .d88, .hdm, .fdi, .dsk) soltos ou em um único arquivo .zip/.7z (Disk 1 ou Disk A) são agrupados em .m3u descompactados; no PC-98, pacotes .hdi + dosbox-x.conf + .map são reunidos em pastas .pc.
- Filtro de segurança: Bloqueia executáveis ocultos em arquivos de console preservando .exe/.bat legítimos para DOS/ScummVM/PC.

## 6. Auditoria BIOS, Sincronização, Cheats, DAT e Atualizações

- Auditoria de BIOS e sincronização completa da biblioteca sem apagar arquivos locais.
- Cheats .pnach e .cht: Mesclagem e renomeação automática para PCSX2, RetroArch e EZ-Flash Omega (GameID2cht.bin).
- Auditoria DAT No-Intro/Redump: Descompacta .chd para verificar SHA-1/MD5/CRC32 e renomeia com modo Dry Run.
- Atualizações GitHub: Verifica ao iniciar ou sob demanda, cria backup .bak e reinicia automaticamente.


## Modo Complementar R3C e Automação CLI Headless
- **Modo Complementar R3C (--r3c-mode):** Ative na aba **Executar e Sincronizar** para sincronizar saídas já verificadas do R3C sem recompressão, ignorando pastas de quarentena e preservando .hidden_discs/, gamelist.xml e media/. 
- **CLI Headless (--headless):** python3 RomSyncStudio.py --headless --r3c-mode --source "D:\R3C\Output" --dry-run

### Proteções Automáticas de Arquivos e ISO
* **Extração de Arquivos Aninhados:** Descompacta automaticamente arquivos `.zip` e `.7z` internos dentro de downloads empacotados (até 2 níveis).
* **Alinhamento de Setores ISO de 2048 Bytes e Fallback:** Preenche imagens `.iso` desalinhadas até o limite de setor de 2048 bytes antes do `chdman createdvd` e tenta novamente com `createcd` se necessário.
* **Limpeza Local e Remota de Versões Antiguas:** Ao remover versões antigas substituídas após uma transferência verificada, os arquivos locais antigos também são movidos com segurança para a Lixeira.
