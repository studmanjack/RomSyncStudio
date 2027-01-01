# RomSyncStudio — Guía Completa de Usuario

🌐 **Languages:** [English](../README.md) | [Español](README_es.md) | [Français](README_fr.md) | [Deutsch](README_de.md) | [Português (pt-BR)](README_pt.md) | [日本語](README_ja.md) | [Українська](README_uk.md) | [简体中文](README_zh.md)

Utilidad portátil multiplataforma para convertir por lotes, verificar, desduplicar y sincronizar ROMs e imágenes de disco.

## Tabla de Contenidos
1. [1. Descripción General y Plataformas](#sec-1)
2. [2. Archivos Iniciales](#sec-2)
3. [3. Conversores Externos](#sec-3)
4. [4. Configuración Paso a Paso](#sec-4)
5. [5. Ejecución, Notas y Seguridad](#sec-5)
6. [6. Auditoría BIOS, Sincronización, Trucos, DAT y Actualizaciones](#sec-6)

## 1. Descripción General y Plataformas
Compatible con Windows, Linux y macOS (x86_64 y ARM64) con Python 3.10+ o ejecutable independiente.
- Destinos: Batocera, Raspberry Pi (Batocera / RetroPie / Recalbox), Bazzite (EmuDeck / RetroDECK) y EZ-Flash Omega / Definitive Edition.
- Formatos: .chd, .rvz, .cso, .xiso, .zar, .wua, .zip comprimido, .m3u multidisco y ROMs descomprimidas.

## 2. Archivos Iniciales
En el primer inicio se crean automáticamente junto al programa:
- tools/: Binarios CLI externos (chdman, 7z, DolphinTool, maxcso, zarchive, XGDTool, BigPEmu).
- rom_sync_config.txt y config_backups/: Configuración INI y copias de seguridad cada 5 ejecuciones.
- logs/RomSyncStudio_run_*.log: Registro detallado de cada sesión.

## 3. Conversores Externos
Extrae RomSyncStudio-Windows-x64-Tools.zip en tools/ junto al ejecutable y pulsa Volver a buscar herramientas:
- 7z / 7zz, chdman y DolphinTool: Extracción y compresión verificada .zip, .chd y .rvz.
- maxcso, zarchive, XGDTool y BigPEmu: Soporte para PSP .cso, Wii U .wua, Xbox .xiso/.zar y Atari Jaguar CD [EXPERIMENTAL].

## 4. Configuración Paso a Paso

- Pestaña 1 (Orígenes): Usa subcarpetas NEW/ para cartuchos y carpetas raíz para CD/DVD.
- Pestaña 2 (Destinos): Elige preajuste, Local/SMB o SSH/SCP, medio de almacenamiento (Auto) y formato por sistema.
- Pestaña 3 (Conversores): Verifica rutas y pulsa Guardar rutas de conversores.

## 5. Ejecución, Notas y Seguridad

- Trabajadores en paralelo (1, 2 o 3) con revisión de duplicados y limpieza diferida a la Papelera tras confirmar todos los destinos.
- EBOOTs de PS1 (.pbp): Colócalos siempre en 'psx' (nunca en 'psp'). Juegos multidisco y ordenadores (PC-88, PC-98, MSX, .d88, .hdm, .fdi, .dsk) sueltos o en un solo .zip/.7z (Disk 1 o Disk A) se agrupan automáticamente en .m3u sin comprimir; para PC-98, los paquetes .hdi + dosbox-x.conf + .map se agrupan en carpetas .pc.
- Filtro de seguridad: Bloquea ejecutables maliciosos ocultos en archivos de consola preservando .exe/.bat legítimos en DOS/ScummVM/PC.

## 6. Auditoría BIOS, Sincronización, Trucos, DAT y Actualizaciones

- Auditoría BIOS y Sincronización completa de biblioteca sin borrar archivos locales.
- Trucos .pnach y .cht: Fusión y limpieza automática para PCSX2, RetroArch y EZ-Flash Omega (GameID2cht.bin).
- Auditoría DAT No-Intro/Redump: Descomprime .chd para verificar SHA-1/MD5/CRC32 y renombra con vista previa Dry Run.
- Actualizaciones GitHub: Comprueba nuevas versiones al iniciar o bajo demanda, respaldando el binario anterior en .bak.

## Modo Compañero R3C y Automatización CLI Headless
- Active el Modo Compañero R3C (--r3c-mode) en Ejecutar y Sincronizar para sincronizar salidas ya verificadas de R3C sin recomprimir, ignorando carpetas de cuarentena y conservando .hidden_discs/, gamelist.xml y media/.
- CLI Headless (--headless): python3 RomSyncStudio.py --headless --r3c-mode --source "D:\R3C\Output" --dry-run

### Protecciones Automáticas de Archivos e ISO
* **Extracción de Archivos Anidados:** Descomprime automáticamente archivos `.zip` y `.7z` internos dentro de descargas empaquetadas (hasta 2 niveles).
* **Relleno de Sectores ISO de 2048 Bytes y Respaldo:** Alinea imágenes `.iso` desalineadas a límites de sector de 2048 bytes antes de ejecutar `chdman createdvd` y reintenta con `createcd` si es necesario.
* **Limpieza Local y Remota de Versiones Antiguas:** Al eliminar versiones antiguas reemplazadas tras una transferencia verificada, los archivos locales antiguos también se envían de forma segura a la Papelera de reciclaje.
