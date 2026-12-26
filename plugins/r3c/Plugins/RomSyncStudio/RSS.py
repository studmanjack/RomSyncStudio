#!/usr/bin/env python3
"""
R3C Post-Batch Plugin for RomSyncStudio (RSS.py)
Automatically reads R3C_Config.ini (or <R3C_Root>/Output) and your active
rom_sync_config.txt, deploying R3C's verified Output library using
RomSyncStudio's headless R3C Companion Mode.
"""
import argparse
import configparser
import pathlib
import subprocess
import sys

def find_r3c_root() -> pathlib.Path:
    here = pathlib.Path(__file__).resolve().parent
    if (here.parent / "R3C_Launcher.ps1").is_file():
        return here.parent
    if (here.parent.parent / "R3C_Launcher.ps1").is_file():
        return here.parent.parent
    return here

def resolve_r3c_output(explicit_output: str, explicit_r3c_cfg: str, r3c_root: pathlib.Path) -> pathlib.Path:
    if explicit_output:
        return pathlib.Path(explicit_output).expanduser().resolve()

    ini_path = pathlib.Path(explicit_r3c_cfg).expanduser().resolve() if explicit_r3c_cfg else (r3c_root / "R3C_Config.ini")
    if ini_path.is_file():
        cfg = configparser.ConfigParser()
        try:
            cfg.read(ini_path, encoding="utf-8-sig")
            for section in cfg.sections():
                for key in ("output", "outputdir", "output_dir", "outputpath"):
                    if key in cfg[section] and cfg[section][key].strip():
                        val = cfg[section][key].strip().strip('"').strip("'")
                        p = pathlib.Path(val)
                        return p if p.is_absolute() else (r3c_root / p).resolve()
        except Exception:
            pass

    return (r3c_root / "Output").resolve()

def find_romsync(explicit_path: str = "") -> pathlib.Path | None:
    if explicit_path:
        p = pathlib.Path(explicit_path).expanduser().resolve()
        return p if p.is_file() else None

    here = pathlib.Path(__file__).resolve().parent
    candidates = [
        here / "RomSyncStudio-Windows-x64.exe",
        here / "RomSyncStudio.exe",
        here / "RomSyncStudio.py",
        pathlib.Path(r"C:\Users\jcsta\OneDrive\Desktop\RomSyncStudio-Windows-x64-Tools\RomSyncStudio-Windows-x64.exe"),
        pathlib.Path(r"C:\Users\jcsta\OneDrive\Desktop\RomSyncStudio.py"),
        pathlib.Path(r"C:\Users\jcsta\OneDrive\Desktop\RomSyncStudio_GitHub\RomSyncStudio.py"),
    ]
    for c in candidates:
        if c.is_file():
            return c
    return None

def find_config(explicit_cfg: str = "", romsync_path: pathlib.Path | None = None) -> pathlib.Path | None:
    if explicit_cfg:
        p = pathlib.Path(explicit_cfg).expanduser().resolve()
        return p if p.is_file() else None

    here = pathlib.Path(__file__).resolve().parent
    candidates = [
        here / "rom_sync_config.txt",
        pathlib.Path(r"C:\Users\jcsta\OneDrive\Desktop\RomSyncStudio-Windows-x64-Tools\rom_sync_config.txt"),
        pathlib.Path(r"C:\Users\jcsta\OneDrive\Desktop\rom_sync_config.txt"),
    ]
    if romsync_path:
        candidates.append(romsync_path.parent / "rom_sync_config.txt")

    for c in candidates:
        if c.is_file():
            try:
                txt = c.read_text(encoding="utf-8", errors="ignore")
                for line in txt.splitlines():
                    if "base_roms_path" in line and "=" in line and line.split("=", 1)[1].strip():
                        return c
            except Exception:
                pass
    for c in candidates:
        if c.is_file():
            return c
    return None

def main() -> int:
    parser = argparse.ArgumentParser(description="R3C Post-Batch Plugin for RomSyncStudio")
    parser.add_argument("--r3c-output", default="", help="Path to R3C Output directory")
    parser.add_argument("--r3c-config", default="", help="Path to R3C_Config.ini")
    parser.add_argument("--romsync-path", default="", help="Explicit path to RomSyncStudio.exe or RomSyncStudio.py")
    parser.add_argument("--config", default="", help="Custom rom_sync_config.txt path")
    parser.add_argument("--targets", default="", help="Comma-separated targets (e.g., batocera,bazzite)")
    parser.add_argument("--systems", default="", help="Comma-separated system IDs (e.g., psx,ps2,saturn)")
    parser.add_argument("--dry-run", action="store_true", help="Preview transfers without copying files")
    parser.add_argument("--quiet", action="store_true", help="Show only warnings, errors, and summary")
    args = parser.parse_args()

    r3c_root = find_r3c_root()
    romsync = find_romsync(args.romsync_path)
    if not romsync:
        print("[R3C-Plugin] ERROR: RomSyncStudio not found. Pass --romsync-path explicitly.", file=sys.stderr)
        return 2

    out_dir = resolve_r3c_output(args.r3c_output, args.r3c_config, r3c_root)
    if not out_dir.is_dir():
        print(f"[R3C-Plugin] ERROR: R3C Output directory does not exist yet: {out_dir}", file=sys.stderr)
        return 2

    cfg_path = find_config(args.config, romsync)

    cmd = [sys.executable, str(romsync)] if romsync.suffix.lower() == ".py" else [str(romsync)]
    cmd.extend(["--headless", "--r3c-mode", "--source", str(out_dir)])
    if cfg_path:
        cmd.extend(["--config", str(cfg_path)])
    if args.targets:
        cmd.extend(["--targets", args.targets])
    if args.systems:
        cmd.extend(["--systems", args.systems])
    if args.dry_run:
        cmd.append("--dry-run")
    if args.quiet:
        cmd.append("--quiet")

    print(f"[R3C-Plugin] Launching RomSyncStudio sync from: {out_dir}", flush=True)
    if cfg_path:
        print(f"[R3C-Plugin] Using config: {cfg_path}", flush=True)

    proc = subprocess.run(cmd)
    if proc.returncode == 0:
        print("[R3C-Plugin] Sync completed cleanly.")
    else:
        print(f"[R3C-Plugin] RomSyncStudio exited with code {proc.returncode}.", file=sys.stderr)
    return proc.returncode

if __name__ == "__main__":
    sys.exit(main())
