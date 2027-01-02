#!/usr/bin/env python3
import argparse
import base64
import configparser
import hashlib
import json
import os
import pathlib
import platform
import re
import shutil
import subprocess
import sys

if sys.platform == "win32":
    try:
        import ctypes
        hwnd = ctypes.windll.kernel32.GetConsoleWindow()
        if hwnd:
            ctypes.windll.user32.ShowWindow(hwnd, 6)
            ctypes.windll.user32.ShowWindow(hwnd, 0)
    except Exception:
        pass
import tempfile
import threading
import time
import unicodedata
import urllib.parse
import xml.etree.ElementTree as ET
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

IS_WIN = sys.platform.startswith("win")
IS_MAC = sys.platform == "darwin"
IS_LINUX = sys.platform.startswith("linux")

APP_DIR = pathlib.Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else pathlib.Path(__file__).resolve().parent
CONFIG_FILE = APP_DIR / "rom_sync_config.txt"
BACKUP_DIR = APP_DIR / "config_backups"
TOOLS_DIR = APP_DIR / "tools"
LOG_DIR = APP_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)

WIKI_CATEGORIES = ["Arcade", "Home console", "Portable game console", "Home computer", "Port, Flatpak & Miscellaneous"]
M3U_EXTS = {".chd", ".rvz", ".pbp", ".zar", ".iso", ".cue", ".dsk", ".adf", ".ipf", ".st", ".dim", ".hdm", ".d88", ".fdi", ".nib", ".do", ".po", ".cas", ".tap", ".t64", ".d64", ".mx1", ".mx2"}

_RAW_CAT = [
    ("Arcade", "mame", "MAME", "cart", [".zip", ".7z"], ".zip", False),
    ("Arcade", "fbneo", "FinalBurn Neo", "cart", [".zip", ".7z"], ".zip", False),
    ("Arcade", "naomi", "Sega NAOMI", "disc", [".chd", ".zip"], ".chd", False),
    ("Home console", "nes", "NES / Famicom", "cart", [".zip", ".nes"], ".zip", False),
    ("Home console", "snes", "SNES", "cart", [".zip", ".sfc"], ".zip", False),
    ("Home console", "n64", "Nintendo 64", "cart", [".zip", ".z64"], ".zip", False),
    ("Home console", "mastersystem", "Master System", "cart", [".zip", ".sms"], ".zip", False),
    ("Home console", "megadrive", "Mega Drive / Genesis", "cart", [".zip", ".md"], ".zip", False),
    ("Home console", "pcengine", "PC Engine / TG-16", "cart", [".zip", ".pce"], ".zip", False),
    ("Home console", "megacd", "Mega CD / Sega CD", "disc", [".chd", ".cue"], ".chd", True),
    ("Home console", "saturn", "Sega Saturn", "disc", [".chd", ".cue"], ".chd", True),
    ("Home console", "dreamcast", "Sega Dreamcast", "disc", [".chd", ".gdi"], ".chd", True),
    ("Home console", "psx", "PlayStation", "disc", [".chd", ".pbp", ".cue"], ".chd", True),
    ("Home console", "ps2", "PlayStation 2", "disc", [".chd", ".iso"], ".chd", True),
    ("Home console", "ps3", "PlayStation 3", "disc", [".ps3", ".iso", ".psn"], ".ps3", False),
    ("Home console", "gamecube", "GameCube", "disc", [".rvz", ".iso"], ".rvz", True),
    ("Home console", "wii", "Nintendo Wii", "disc", [".rvz", ".iso"], ".rvz", False),
    ("Home console", "wiiu", "Nintendo Wii U", "disc", [".wua", "folder"], ".wua", False),
    ("Home console", "xbox", "Microsoft Xbox", "disc", [".xiso", ".cso", ".iso"], ".xiso", False),
    ("Home console", "xbox360", "Xbox 360", "disc", [".zar", ".god", ".xiso", ".iso"], ".zar", True),
    ("Home console", "jaguarcd", "Jaguar CD [EXPERIMENTAL]", "disc", [".bigpimg", ".cue"], ".bigpimg", False),
    ("Portable game console", "gb", "Game Boy", "cart", [".zip", ".gb"], ".zip", False),
    ("Portable game console", "gbc", "Game Boy Color", "cart", [".zip", ".gbc"], ".zip", False),
    ("Portable game console", "gba", "Game Boy Advance", "cart", [".zip", ".gba"], ".zip", False),
    ("Portable game console", "nds", "Nintendo DS", "cart", [".zip", ".nds"], ".zip", False),
    ("Portable game console", "3ds", "Nintendo 3DS", "cart", [".3ds", ".cia", ".zip"], ".3ds", False),
    ("Portable game console", "psp", "PlayStation Portable", "disc", [".chd", ".cso", ".iso"], ".chd", False),
    ("Portable game console", "psvita", "PlayStation Vita", "disc", [".zip", ".vpk"], ".zip", False),
    ("Home computer", "amiga500", "Amiga 500", "cart", [".zip", ".adf", ".ipf", ".lha"], ".zip", True),
    ("Home computer", "amiga1200", "Amiga 1200", "cart", [".zip", ".adf", ".lha"], ".zip", True),
    ("Home computer", "c64", "Commodore 64", "cart", [".zip", ".d64", ".t64", ".crt"], ".zip", True),
    ("Home computer", "msx1", "Microsoft MSX1", "cart", [".zip", ".mx1", ".rom", ".dsk", ".cas"], ".zip", True),
    ("Home computer", "msx2", "Microsoft MSX2", "cart", [".zip", ".mx2", ".rom", ".dsk", ".cas"], ".zip", True),
    ("Home computer", "atarist", "Atari ST", "cart", [".zip", ".st", ".stx", ".msa"], ".zip", True),
    ("Home computer", "x68000", "Sharp X68000", "cart", [".zip", ".dim", ".hdf"], ".zip", True),
    ("Home computer", "pc98", "NEC PC-98", "cart", [".zip", ".hdi", ".fdi", ".d88"], ".zip", True),
    ("Home computer", "zxspectrum", "ZX Spectrum", "cart", [".zip", ".tzx", ".tap", ".z80"], ".zip", True),
    ("Home computer", "amstradcpc", "Amstrad CPC", "cart", [".zip", ".dsk", ".cdt"], ".zip", True),
    ("Home computer", "apple2", "Apple II", "cart", [".zip", ".dsk", ".do", ".po", ".nib"], ".zip", True),
    ("Port, Flatpak & Miscellaneous", "dos", "DOSBox", "cart", [".zip", ".dosz"], ".zip", False),
    ("Port, Flatpak & Miscellaneous", "scummvm", "ScummVM", "cart", [".zip", ".scummvm"], ".zip", False),
    ("Port, Flatpak & Miscellaneous", "ports", "Native Ports", "cart", [".zip", ".sh"], ".zip", False),
]

SYSTEM_CATALOG = {s: {"cat": cat, "name": nm, "kind": kd, "formats": fmts, "default_fmt": df, "m3u": m3u,
    "experimental": (s == "jaguarcd"),
    "extra_paths": {"3ds": ["updates_dlc", "saves"], "psp": ["saves_dlc", "textures"], "psvita": ["updates_dlc", "saves"], "ps3": ["exdata", "pkg_staging"], "xbox360": ["content"]}.get(s, [])
} for cat, s, nm, kd, fmts, df, m3u in _RAW_CAT}
_MORE_GROUPS = {
    "Arcade": ["daphne", "singe", "model2", "model3", "hikaru", "atomiswave", "cave3rd", "lindbergh", "triforce", "chihiro"],
    "Home console": ["atari2600", "atari5200", "atari7800", "colecovision", "intellivision", "vectrex", "odyssey2", "channelf", "sg1000", "fds", "supergrafx", "neogeo", "cdi", "snes-msu1", "jaguar", "3do", "amigacd32", "sega32x", "pcfx", "neogeocd", "virtualboy", "satellaview", "sufami", "n64dd", "ps4", "pico8", "tic80", "uzebox"],
    "Portable game console": ["gameandwatch", "lynx", "gamegear", "supervision", "megaduck", "gamecom", "ngp", "ngpc", "wswan", "wswanc", "pokemini", "gp32", "arduboy"],
    "Home computer": ["apple2gs", "atari800", "bbcmicro", "c20", "c128", "cplus4", "coco", "dragon64", "electron", "fm7", "fmtowns", "macintosh", "msx2+", "msxturbor", "oricatmos", "pc88", "samcoupe", "sc3000", "thomson", "ti99", "trs80", "vic20", "x1", "xegs", "zx81", "adam", "pet"],
    "Port, Flatpak & Miscellaneous": ["windows", "flatpak", "steam", "flash", "moonlight", "vgmplay", "easyrpg", "gzdoom", "openbor", "quake", "quake2", "quake3", "raze", "solarus", "sonic-mania", "sonic3-air", "vpinball", "zc210"],
}
for _cat, _ids in _MORE_GROUPS.items():
    for _sid in _ids:
        if _sid not in SYSTEM_CATALOG:
            _is_disc = _sid in {"3do", "amigacd32", "cdi", "daphne", "fmtowns", "neogeocd", "pcfx", "singe"}
            SYSTEM_CATALOG[_sid] = {
                "cat": _cat, "name": _sid.upper(),
                "kind": "disc" if _is_disc else "cart",
                "formats": [".chd", ".cue"] if _is_disc else [".zip", "raw"],
                "default_fmt": ".chd" if _is_disc else ".zip",
                "m3u": _cat in {"Home computer", "Home console"} and _is_disc or _cat == "Home computer",
                "experimental": False, "extra_paths": [],
            }
FOLDER_ALIASES = {
    "genesis": "megadrive", "md": "megadrive", "megadrive": "megadrive",
    "tg16": "pcengine", "pce": "pcengine", "pcengine": "pcengine",
    "tgcd": "pcenginecd", "pcecd": "pcenginecd", "pcenginecd": "pcenginecd",
    "segacd": "megacd", "megacd": "megacd",
    "gc": "gamecube", "ngc": "gamecube", "gamecube": "gamecube",
    "ps1": "psx", "psx": "psx", "playstation": "psx",
    "vita": "psvita", "psvita": "psvita",
    "sms": "mastersystem", "mastersystem": "mastersystem",
    "gg": "gamegear", "gamegear": "gamegear",
    "sfc": "snes", "snes": "snes", "fc": "nes", "nes": "nes",
    "msx": "msx1", "msx1": "msx1", "msx2": "msx2", "msx2+": "msx2+",
    "msxturbo": "msxturbor", "msxturbor": "msxturbor",
}
TARGET_PRESETS = {
    "batocera": {
        "Batocera (Standard)": {"aliases": {}, "m3u_style": "hidden_folder"},
    },
    "pi": {
        "Raspberry Pi - Batocera": {"aliases": {}, "m3u_style": "hidden_folder"},
        "Raspberry Pi - RetroPie": {"aliases": {"megadrive": "genesis", "pcengine": "tg16", "megacd": "segacd"}, "m3u_style": "subfolder"},
        "Raspberry Pi - Recalbox": {"aliases": {}, "m3u_style": "hidden_folder"},
    },
    "bazzite": {
        "Bazzite - EmuDeck": {"aliases": {"megadrive": "genesis", "gamecube": "gc"}, "m3u_style": "subfolder"},
        "Bazzite - RetroDECK": {"aliases": {}, "m3u_style": "hidden_folder"},
    },
    "ezflashomega": {
        "EZ-Flash Omega (Standard SD)": {
            "aliases": {"gbc": "GB"},
            "folder_case": "upper",
            "allowed_systems": {"gba", "gb", "gbc", "nes"},
            "m3u_style": "hidden_folder",
        },
    },
}

MEDIUM_PACING = {
    "External HDD": {"bwlimit_kbps": 45000, "chunk_delay_s": 0.35, "batch_pause_s": 1.0},
    "SD Card": {"bwlimit_kbps": 25000, "chunk_delay_s": 0.50, "batch_pause_s": 1.5},
    "External SSD": {"bwlimit_kbps": 120000, "chunk_delay_s": 0.10, "batch_pause_s": 0.25},
    "Network (LAN/SMB/SSH)": {"bwlimit_kbps": 60000, "chunk_delay_s": 0.25, "batch_pause_s": 0.75},
}

TOOL_SPECS = {
    "7z": {"names": ["7z.exe", "7z", "7zz"], "win_only": False},
    "chdman": {"names": ["chdman.exe", "chdman"], "win_only": False},
    "DolphinTool": {"names": ["DolphinTool.exe", "DolphinTool", "dolphin-tool"], "win_only": False},
    "maxcso": {"names": ["maxcso.exe", "maxcso"], "win_only": False},
    "XGDTool": {"names": ["XGDTool-CLI.exe", "XGDTool.exe", "XGDTool-v1.0.0-win-x64-CLI.exe", "XGDTool"], "win_only": True},
    "zarchive": {"names": ["zarchive.exe", "zarchive"], "win_only": False},
    "BigPEmu": {"names": ["BigPEmu.exe"], "win_only": True},
    "wine": {"names": ["wine", "wine64"], "win_only": False},
}


def detect_tool_path(tool_key: str) -> str:
    search_dirs = []
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        meipass = pathlib.Path(sys._MEIPASS)
        search_dirs.extend([meipass / "tools", meipass])
    search_dirs.append(TOOLS_DIR)

    for base_dir in search_dirs:
        if tool_key == "BigPEmu":
            for sub in ("BigPEmu", "BigPEmu_v1221"):
                bp_cand = base_dir / sub / "BigPEmu.exe"
                if bp_cand.is_file():
                    return str(bp_cand)
        for name in TOOL_SPECS[tool_key]["names"]:
            cand = base_dir / name
            if cand.is_file():
                return str(cand)

    for name in TOOL_SPECS[tool_key]["names"]:
        which_cand = shutil.which(name)
        if which_cand:
            return which_cand
    if IS_WIN and tool_key == "7z":
        for p in (r"C:\Program Files\7-Zip\7z.exe", r"C:\Program Files (x86)\7-Zip\7z.exe"):
            if os.path.isfile(p):
                return p
    return ""


def detect_storage_medium(path_str: str, mode: str) -> str:
    if mode == "SSH/SCP" or path_str.startswith(("\\\\", "//", "smb://")):
        return "Network (LAN/SMB/SSH)"
    low = path_str.lower()
    if any(k in low for k in ("sd", "mmc", "sdcard", "deck")):
        return "SD Card"
    if any(k in low for k in ("nvme", "ssd")):
        return "External SSD"
    return "External HDD"


def move_to_trash(target: pathlib.Path) -> bool:
    if not target.exists():
        return True
    try:
        from send2trash import send2trash
        send2trash(str(target))
        return not target.exists()
    except Exception:
        pass
    abs_p = str(target.resolve())
    if IS_WIN:
        esc = abs_p.replace("'", "''")
        m = "DeleteDirectory" if target.is_dir() else "DeleteFile"
        cmd = f"Add-Type -AssemblyName Microsoft.VisualBasic; [Microsoft.VisualBasic.FileIO.FileSystem]::{m}('{esc}','OnlyErrorDialogs','SendToRecycleBin')"
        subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", cmd], capture_output=True)
        return not target.exists()
    if IS_MAC:
        esc = abs_p.replace('"', '\\"')
        subprocess.run(["osascript", "-e", f'tell application "Finder" to delete POSIX file "{esc}"'], capture_output=True)
        return not target.exists()
    trash_dir = pathlib.Path.home() / ".local/share/Trash"
    (trash_dir / "files").mkdir(parents=True, exist_ok=True)
    (trash_dir / "info").mkdir(parents=True, exist_ok=True)
    dest = trash_dir / "files" / target.name
    if dest.exists():
        dest = trash_dir / "files" / f"{target.stem}_{int(time.time())}{target.suffix}"
    shutil.move(str(target), str(dest))
    info = f"[Trash Info]\nPath={urllib.parse.quote(abs_p)}\nDeletionDate={datetime.now().strftime('%Y-%m-%dT%H:%M:%S')}\n"
    (trash_dir / "info" / f"{dest.name}.trashinfo").write_text(info, encoding="utf-8")
    return True

class ConfigManager:
    def __init__(self, path: pathlib.Path = CONFIG_FILE):
        self.path = path
        self.cfg = configparser.ConfigParser()
        self.cfg.optionxform = str
        if not self.path.exists():
            self.write_clean_default()
            self.create_backup("initial_setup")
        else:
            self.cfg.read(self.path, encoding="utf-8")
            self._ensure_sections()

    def _ensure_sections(self):
        for sec in ("General", "Tools", "SystemsEnabled", "Sources", "ExtraSources", "Target_batocera", "Target_pi", "Target_bazzite", "Target_ezflashomega"):
            if not self.cfg.has_section(sec):
                self.cfg.add_section(sec)

    def write_clean_default(self):
        self.cfg = configparser.ConfigParser()
        self.cfg.optionxform = str
        self._ensure_sections()
        self.cfg["General"]["run_count"] = "0"
        self.cfg["General"]["concurrency"] = "2"
        self.cfg["General"]["active_targets"] = "batocera"
        self.cfg["General"]["bigpemu_keys"] = "{ESC},{DOWN},{DOWN},{DOWN},{ENTER},{ENTER}"
        self.cfg["General"]["readme_action"] = "ask"
        for k in TOOL_SPECS:
            self.cfg["Tools"][k] = detect_tool_path(k)
        for sys_id, meta in SYSTEM_CATALOG.items():
            self.cfg["SystemsEnabled"][sys_id] = "false" if (meta.get("experimental") or meta.get("cat") in {"Home computer", "Port, Flatpak & Miscellaneous"}) else "true"
            self.cfg["Sources"][sys_id] = ""
            for ep in meta.get("extra_paths", []):
                self.cfg["ExtraSources"][f"{sys_id}.{ep}"] = ""
        defaults = {
            "batocera": ("Batocera (Standard)", "Local/SMB", "", "BATOCERA", "root", "22", ""),
            "pi": ("Raspberry Pi - RetroPie", "Local/SMB", "", "retropie.local", "pi", "22", ""),
            "bazzite": ("Bazzite - EmuDeck", "Local/SMB", "", "bazzite.local", "bazzite", "22", ""),
            "ezflashomega": ("EZ-Flash Omega (Standard SD)", "Local/SMB", "", "", "", "22", ""),
        }
        for t_key, (preset, mode, base_path, host, user, port, key_path) in defaults.items():
            sec = f"Target_{t_key}"
            self.cfg[sec]["preset"] = preset
            self.cfg[sec]["mode"] = mode
            self.cfg[sec]["base_roms_path"] = base_path
            self.cfg[sec]["bios_path"] = ""
            self.cfg[sec]["medium"] = "Auto"
            self.cfg[sec]["ssh_host"] = host
            self.cfg[sec]["ssh_user"] = user
            self.cfg[sec]["ssh_port"] = port
            self.cfg[sec]["ssh_key"] = key_path
            ez_fmts = {"gba": ".gba", "gb": ".gb", "gbc": ".gbc", "nes": ".nes"}
            for sys_id, meta in SYSTEM_CATALOG.items():
                self.cfg[sec][f"fmt.{sys_id}"] = ez_fmts.get(sys_id, meta["default_fmt"]) if t_key == "ezflashomega" else meta["default_fmt"]
                for ep in meta.get("extra_paths", []):
                    self.cfg[sec][f"extra.{sys_id}.{ep}"] = ""
        self.save(backup_reason=None)

    def apply_reference_layout(self):
        for sys_id, meta in SYSTEM_CATALOG.items():
            self.cfg["Sources"][sys_id] = rf"D:\ROMS\{sys_id}\NEW" if meta["kind"] == "cart" else rf"D:\ROMS\{sys_id}"
        self.cfg["Target_batocera"]["mode"] = "SSH/SCP"
        self.cfg["Target_batocera"]["ssh_host"] = "BATOCERA"
        self.cfg["Target_batocera"]["ssh_user"] = "root"
        self.cfg["Target_batocera"]["base_roms_path"] = "/userdata/roms"
        self.cfg["Target_batocera"]["bios_path"] = "/userdata/bios"
        self.cfg["Target_pi"]["mode"] = "Local/SMB"
        self.cfg["Target_pi"]["base_roms_path"] = "/home/pi/RetroPie/roms"
        self.cfg["Target_bazzite"]["mode"] = "Local/SMB"
        self.cfg["Target_bazzite"]["base_roms_path"] = "/var/home/bazzite/Emulation/roms"
        self.save(backup_reason="reference_preset")

    def save(self, backup_reason: str | None = None):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("# RomSyncStudio Portable Configuration (.txt / INI format)\n")
            f.write("# Tip: Keep CD/DVD systems in their root folder rather than NEW to avoid slow moves.\n")
            f.write("# Note: PlayStation 1 .pbp EBOOT files belong in 'psx', NOT 'psp' when emulating.\n\n")
            self.cfg.write(f)
        if backup_reason:
            self.create_backup(backup_reason)

    def create_backup(self, reason: str):
        BACKUP_DIR.mkdir(exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        shutil.copy2(self.path, BACKUP_DIR / f"rom_sync_config_{stamp}_{reason}.txt")

    def increment_run_and_maybe_backup(self):
        count = int(self.cfg["General"].get("run_count", "0") or 0) + 1
        self.cfg["General"]["run_count"] = str(count)
        self.save(backup_reason=f"every_5th_run_{count}" if count % 5 == 0 else None)


def send_error_toast(title: str, message: str):
    if IS_WIN:
        ps = (
            "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null;"
            "$t = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent(0);"
            "$n = $t.GetElementsByTagName('text');"
            f"$n.Item(0).AppendChild($t.CreateTextNode('{title.replace(chr(39), '')}')) > $null;"
            f"$n.Item(1).AppendChild($t.CreateTextNode('{message.replace(chr(39), '')}')) > $null;"
            "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('RomSyncStudio').Show($t)"
        )
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True)
    elif IS_MAC:
        subprocess.run(["osascript", "-e", f'display notification "{message}" with title "{title}"'], capture_output=True)
    elif shutil.which("notify-send"):
        subprocess.run(["notify-send", title, message], capture_output=True)

RE_TAGS = re.compile(r"\([^)]*\)|\[[^\]]*\]")
RE_NON_ALNUM = re.compile(r"[^a-z0-9]+")
RE_VER = re.compile(r"\bv(?:er)?\.?\s*(\d+(?:\.\d+)+)", re.IGNORECASE)
RE_REV = re.compile(r"\(Rev\s*([0-9A-Za-z]+)\)", re.IGNORECASE)
DISC_RE = re.compile(r"[\(\[]\s*(?:disc|disk|cd|side)\s*0*(\d+|[A-Za-z])(?:\s*(?:of|/)\s*(?:\d+|[A-Za-z]))?\s*[\)\]]", re.IGNORECASE)


def normalize_title(stem: str) -> str:
    no_tags = RE_TAGS.sub(" ", stem)
    dm = re.search(r"\b(?:disc|disk|cd)\s*0*(\d+)", stem, re.IGNORECASE)
    ds = f"disc{int(dm.group(1))}" if dm else ""
    return f"{RE_NON_ALNUM.sub('', no_tags.lower())}{ds}"


def parse_version_tuple(stem: str) -> tuple:
    low = stem.lower()
    is_beta = 0 if re.search(r"\b(?:beta|alpha|demo|proto|preview)\b", low) else 1
    m = re.search(r"\bv(?:er)?\.?\s*(\d+(?:\.\d+)*)", stem, re.IGNORECASE)
    if m:
        nums = tuple(int(p) for p in m.group(1).split(".") if p.isdigit())
        if nums:
            return (2, *nums, is_beta)
    m_rel = re.search(r"\b(?:release|rc)\s*0*(\d+(?:\.\d+)*)", stem, re.IGNORECASE)
    if m_rel:
        nums = tuple(int(p) for p in m_rel.group(1).split(".") if p.isdigit())
        if nums:
            return (2, *nums, is_beta)
    m_dt = re.search(r"\b(20\d{2})[-.](\d{2})[-.](\d{2})\b", stem)
    if m_dt:
        return (2, int(m_dt.group(1)), int(m_dt.group(2)), int(m_dt.group(3)), is_beta)
    mr = RE_REV.search(stem)
    if mr:
        rv = mr.group(1).upper()
        return (2, int(rv) if rv.isdigit() else (ord(rv) - 64), 1)
    if any(w in low for w in ("complete", "definitive", "final", "proper", "fixed")):
        return (2, 1, 1)
    if re.search(r"\b(?:english|t-en|hack|translated)\b", low):
        return (1, 0, is_beta)
    return (0,)



EZFLASH_GAME_INDEX = {
    "AFZJ": "0001", "AMAJ": "0002", "AREJ": "0003", "AKRJ": "0004", "AD2J": "0005",
    "ACRJ": "0006", "AAMJ": "0007", "AG7J": "0008", "AKWJ": "0009", "ADFJ": "0010",
    "APBJ": "0011", "AP3J": "0012", "ANPJ": "0013", "AGTJ": "0014", "AFPJ": "0015",
    "AMJJ": "0016", "AGRJ": "0017", "AWPJ": "0018", "ASHJ": "0019", "AYDJ": "0020",
    "ABCJ": "0021", "AJPJ": "0022", "AMMJ": "0023", "AMNJ": "0024", "AMZE": "0025",
    "AFFJ": "0026", "ABSJ": "0027", "AI3E": "0028", "APBE": "0029", "AR2E": "0030",
    "AKWE": "0031", "AAMP": "0032", "ATHE": "0033", "ACAE": "0034", "ANME": "0035",
    "ACRE": "0036", "AEJE": "0037", "APFE": "0038", "ASAE": "0039", "ADFE": "0040",
    "AFZE": "0041", "AFPE": "0042", "AKWP": "0043", "AR2P": "0044", "AAME": "0045",
    "ARYE": "0046", "ATOJ": "0047", "AKRP": "0048", "ATCP": "0049", "AMAE": "0050",
    "BAEE": "1098", "BAEP": "1099",
}

def read_gba_game_code(gba_path: pathlib.Path) -> str:
    if not gba_path.is_file() or gba_path.suffix.lower() != ".gba":
        return ""
    try:
        with open(gba_path, "rb") as f:
            hdr = f.read(0xB4)
        if len(hdr) >= 0xB0:
            code = hdr[0xAC:0xB0].decode("ascii", errors="ignore").strip()
            if len(code) == 4 and code.isalnum():
                return code.upper()
    except Exception:
        pass
    return ""

_EZFLASH_INDEX_CACHE: dict[str, str] = {}

def load_ezflash_game_index(cheat_root: pathlib.Path | None = None) -> dict[str, str]:
    if not _EZFLASH_INDEX_CACHE:
        _EZFLASH_INDEX_CACHE.update(EZFLASH_GAME_INDEX)
        candidates = [TOOLS_DIR / "GameID2cht.bin", TOOLS_DIR / "ezflash_cheat_index.txt"]
        if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
            mp = pathlib.Path(sys._MEIPASS)
            candidates.extend([mp / "tools" / "GameID2cht.bin", mp / "GameID2cht.bin"])
        for cand in candidates:
            if cand.is_file():
                raw = cand.read_text(encoding="utf-8", errors="ignore")
                for gcode, cid in re.findall(r"([A-Z0-9]{4})(\d{4})", raw.upper()):
                    _EZFLASH_INDEX_CACHE[gcode] = cid
                break
    if cheat_root and cheat_root.is_dir():
        for idx_name in ("GameID2cht.bin", "index.txt", "cheat_index.txt", "list.txt"):
            idx_file = cheat_root / idx_name
            if idx_file.is_file():
                raw = idx_file.read_text(encoding="utf-8", errors="ignore")
                for gcode, cid in re.findall(r"([A-Z0-9]{4})(\d{4})", raw.upper()):
                    _EZFLASH_INDEX_CACHE[gcode] = cid
                break
    return _EZFLASH_INDEX_CACHE

def lookup_ezflash_index_id(game_code: str, cheat_root: pathlib.Path | None = None) -> str:
    code = game_code.strip().upper()
    if not code:
        return ""
    return load_ezflash_game_index(cheat_root).get(code, "")


def install_staged_cht_files(
    sys_id: str,
    mapped_sys: str,
    t_key: str,
    t_cfg: dict,
    cht_stage: pathlib.Path,
    staged_roms: list[pathlib.Path],
    pacing: dict,
    log_fn=None,
) -> int:
    if not cht_stage.is_dir():
        return 0
    cht_files = [f for f in sorted(cht_stage.iterdir()) if f.is_file() and f.suffix.lower() == ".cht"]
    if not cht_files:
        return 0

    base_roms = t_cfg.get("base_roms_path", "").strip()
    if not base_roms:
        return 0

    installed = 0
    # EZ-Flash Omega: convert to ASCII/CRLF and rename to CHEAT/eng/<0001-2819>.cht or CHEAT/<ROM_stem>.cht
    if t_key == "ezflashomega" and sys_id == "gba":
        sd_root = pathlib.Path(base_roms)
        if sd_root.name.upper() in {"GBA", "GB", "NES"}:
            sd_root = sd_root.parent
        gba_roms = [r for r in staged_roms if r.suffix.lower() == ".gba"]
        for cf in cht_files:
            matched_rom = None
            if len(gba_roms) == 1:
                matched_rom = gba_roms[0]
            else:
                nk_c = normalize_title(cf.stem.split("__")[-1])
                matched_rom = next((r for r in gba_roms if normalize_title(r.stem) == nk_c), None)
            if convert_and_stage_ezflash_cheat(cf, sd_root, gba_rom_path=matched_rom, cheat_lib_dir=(sd_root / "CHEAT"), log_fn=log_fn):
                installed += 1
        return installed

    # RetroArch systems (Batocera, Raspberry Pi, Bazzite): rename to <ROM_stem>.cht & copy to cheats/<mapped_sys>/
    tmp_ra = pathlib.Path(tempfile.mkdtemp(prefix=f"rss_cht_{sys_id}_"))
    try:
        to_send: list[pathlib.Path] = []
        for cf in cht_files:
            raw_stem = cf.stem.split("__")[-1]
            target_name = f"{raw_stem}.cht"
            if len(staged_roms) == 1 and staged_roms[0].is_file():
                target_name = f"{staged_roms[0].stem}.cht"
            else:
                nk_c = normalize_title(raw_stem)
                m_rom = next((r for r in staged_roms if r.is_file() and normalize_title(r.stem) == nk_c), None)
                if m_rom:
                    target_name = f"{m_rom.stem}.cht"
            out_c = tmp_ra / target_name
            shutil.copy2(cf, out_c)
            to_send.append(out_c)

        if t_cfg.get("mode") == "SSH/SCP":
            parent_share = str(pathlib.PurePosixPath(base_roms).parent)
            dst_cht_dir = f"{parent_share}/cheats/{mapped_sys}"
        else:
            dst_cht_dir = str(pathlib.Path(base_roms).parent / "cheats" / mapped_sys)

        for item_c in to_send:
            if transfer_item(t_cfg, item_c, dst_cht_dir, pacing):
                installed += 1
        if installed and log_fn:
            log_fn(f"[{sys_id.upper()} CHEATS] Installed {installed} .cht file(s) -> {t_key.upper()}:{dst_cht_dir}")
        return installed
    finally:
        shutil.rmtree(tmp_ra, ignore_errors=True)

def convert_and_stage_ezflash_cheat(
    src_cht: pathlib.Path,
    sd_root: pathlib.Path,
    gba_rom_path: pathlib.Path | None = None,
    cheat_lib_dir: pathlib.Path | None = None,
    log_fn=None,
) -> pathlib.Path | None:
    """Converts/normalizes a .cht file to EZ-Flash Omega ASCII/CRLF format and renames it to either:
       1) CHEAT/eng/<0001-2819>.cht when matched by 4-char GBA Game Code in the official index, OR
       2) CHEAT/<ROM_stem>.cht (matching ROM filename per EZ-Flash Omega manual Section 5)."""
    if not src_cht.is_file():
        return None
    raw_txt = src_cht.read_text(encoding="utf-8", errors="ignore")
    # Normalize line endings to CRLF and strip non-ASCII characters that can break EZ-Flash Omega parser
    clean_lines = []
    for ln in raw_txt.splitlines():
        s = ln.rstrip()
        if not s:
            clean_lines.append("")
            continue
        ascii_ln = s.encode("ascii", errors="ignore").decode("ascii")
        clean_lines.append(ascii_ln)
    normalized_cht = "\r\n".join(clean_lines) + "\r\n"

    game_code = read_gba_game_code(gba_rom_path) if gba_rom_path else ""
    if not game_code:
        m_code = re.search(r"\b([A-Z0-9]{4})\b", src_cht.stem.upper())
        if m_code and m_code.group(1) in EZFLASH_GAME_INDEX:
            game_code = m_code.group(1)

    idx_id = lookup_ezflash_index_id(game_code, cheat_lib_dir)
    if idx_id:
        eng_dir = sd_root / "CHEAT" / "eng"
        target_dir = eng_dir if eng_dir.is_dir() else (sd_root / "CHEAT")
        target_dir.mkdir(parents=True, exist_ok=True)
        out_cht = target_dir / f"{idx_id}.cht"
    else:
        target_dir = sd_root / "CHEAT"
        target_dir.mkdir(parents=True, exist_ok=True)
        stem_name = gba_rom_path.stem if gba_rom_path else src_cht.stem
        out_cht = target_dir / f"{stem_name}.cht"

    out_cht.write_bytes(normalized_cht.encode("ascii", errors="ignore"))
    if log_fn:
        log_fn(f"[EZ-FLASH CHEAT] Converted & renamed {src_cht.name} -> {out_cht} (Code={game_code or 'custom'}, ID={idx_id or 'filename-match'})")
    return out_cht


RE_PNACH_NAME = re.compile(r"^(?:([A-Za-z]{4}-\d{5})_)?([0-9A-Fa-f]{7,8})$")
RE_PNACH_PATCH = re.compile(r"^patch\s*=\s*([^,]+),([^,]+),([0-9A-Fa-f]+),([^,]+),([0-9A-Fa-f]+)", re.IGNORECASE)

def convert_and_stage_pcsx2_cheats(
    src_path: pathlib.Path,
    t_cfg: dict,
    naming_style: str = "crc_only",
    include_ws_ni: bool = True,
    log_fn=None,
) -> tuple[int, int]:
    """Normalizes, merges, deduplicates, and renames PCSX2 .pnach cheat files into <CRC>.pnach or <SERIAL>_<CRC>.pnach
    and installs them into the target's cheats/ps2 directory."""
    if not src_path.exists():
        return 0, 0

    candidates = [src_path] if src_path.is_file() else sorted(src_path.rglob("*.pnach"))
    files_by_crc: dict[str, list[tuple[str | None, str, pathlib.Path]]] = {}
    serial_for_crc: dict[str, str] = {}

    for f in candidates:
        if not f.is_file() or f.parent.name == "Merged_PCSX2_Cheats":
            continue
        parent_low = f.parent.name.lower()
        cat = "Widescreen" if "ws" in parent_low else ("No-Interlace" if "ni" in parent_low else "Cheats")
        if not include_ws_ni and cat != "Cheats":
            continue
        m = RE_PNACH_NAME.match(f.stem)
        serial, crc = None, None
        if m:
            serial, crc = m.group(1), m.group(2).upper().zfill(8)
        else:
            raw_head = f.read_text(encoding="utf-8", errors="ignore")[:1024]
            mc = re.search(r"\bCRC\s*[:=]\s*(?:0x)?([0-9A-Fa-f]{8})\b", raw_head, re.IGNORECASE)
            ms = re.search(r"\b([A-Za-z]{4}-\d{5})\b", f.stem + " " + raw_head)
            if mc:
                crc = mc.group(1).upper()
                serial = ms.group(1).upper() if ms else None
        if not crc:
            continue
        if serial:
            serial_for_crc[crc] = serial.upper()
        files_by_crc.setdefault(crc, []).append((serial, cat, f))

    if not files_by_crc:
        return 0, 0

    tmp_stage = pathlib.Path(tempfile.mkdtemp(prefix="rss_pcsx2_cheats_"))
    merged_files: list[pathlib.Path] = []
    deduped_codes = 0
    try:
        for crc, entries in sorted(files_by_crc.items()):
            serial = serial_for_crc.get(crc)
            out_name = f"{serial}_{crc}.pnach" if (naming_style == "serial_crc" and serial) else f"{crc}.pnach"
            gametitle_line = None
            sections: dict[str, list[str]] = {}
            seen_patches: set[tuple[str, str, str, str]] = set()
            seen_comments: dict[str, set[str]] = {}

            for _, cat, path in entries:
                cur_sec = f"[{cat}]"
                pending_comment = None
                lines = []
                for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
                    try:
                        lines = path.read_text(encoding=enc).splitlines()
                        break
                    except Exception:
                        pass
                for raw in lines:
                    ln = raw.strip()
                    if not ln:
                        continue
                    if ln.lower().startswith("gametitle="):
                        if not gametitle_line:
                            gametitle_line = ln
                        continue
                    if ln.startswith("[") and ln.endswith("]"):
                        st = ln[1:-1].strip()
                        cur_sec = f"[{cat} - {st}]" if (cat != "Cheats" and cat.lower() not in st.lower()) else f"[{st}]"
                        pending_comment = None
                        continue
                    if ln.startswith("//") or ln.startswith(";"):
                        pending_comment = ln
                        continue
                    pm = RE_PNACH_PATCH.match(ln)
                    if pm:
                        sig = (
                            pm.group(2).strip().upper(),
                            pm.group(3).strip().upper().zfill(8),
                            pm.group(4).strip().lower(),
                            pm.group(5).strip().upper(),
                        )
                        if sig in seen_patches:
                            deduped_codes += 1
                            continue
                        seen_patches.add(sig)
                        if pending_comment and pending_comment not in seen_comments.setdefault(cur_sec, set()):
                            sections.setdefault(cur_sec, []).append(pending_comment)
                            seen_comments[cur_sec].add(pending_comment)
                        pending_comment = None
                        sections.setdefault(cur_sec, []).append(ln)

            if not sections:
                continue
            out_lines = ([gametitle_line, ""] if gametitle_line else [])
            for sh, sl in sections.items():
                out_lines.append(sh)
                out_lines.extend(sl)
                out_lines.append("")
            out_f = tmp_stage / out_name
            out_f.write_text("\n".join(out_lines).rstrip() + "\n", encoding="utf-8")
            merged_files.append(out_f)

        base_roms = t_cfg.get("base_roms_path", "").strip()
        if t_cfg.get("mode") == "SSH/SCP":
            parent_share = str(pathlib.PurePosixPath(base_roms).parent) if base_roms else "/userdata"
            dst_cheats_dir = f"{parent_share}/cheats/ps2"
            run_ssh_bash(t_cfg, f'mkdir -p "{dst_cheats_dir}"')
            tar_cmd = ["tar", "-cf", "-", "-C", str(tmp_stage), "."]
            ssh_cmd = ["ssh", "-p", t_cfg.get("ssh_port", "22"), "-o", "ConnectTimeout=15", "-o", "BatchMode=yes"]
            if t_cfg.get("ssh_key"):
                ssh_cmd.extend(["-i", t_cfg["ssh_key"]])
            ssh_cmd.extend([f"{t_cfg['ssh_user']}@{t_cfg['ssh_host']}", f'tar -xf - -C "{dst_cheats_dir}"'])
            p_tar = subprocess.Popen(tar_cmd, stdout=subprocess.PIPE)
            p_ssh = subprocess.Popen(ssh_cmd, stdin=p_tar.stdout, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            p_tar.stdout.close()
            p_ssh.communicate()
        else:
            bp = pathlib.Path(base_roms)
            dst_dir = bp.parent / "cheats" / "ps2"
            dst_dir.mkdir(parents=True, exist_ok=True)
            for mf in merged_files:
                shutil.copy2(mf, dst_dir / mf.name)

        if log_fn:
            log_fn(f"[PCSX2 CHEATS] Processed & renamed {len(merged_files)} .pnach file(s) ({deduped_codes} duplicate codes removed)")
        return len(merged_files), deduped_codes
    finally:
        shutil.rmtree(tmp_stage, ignore_errors=True)

def build_tool_cmd(tools: dict, key: str, args: list[str]) -> list[str]:
    bin_path = tools.get(key, "")
    if not bin_path:
        raise FileNotFoundError(f"Converter '{key}' is not configured.")
    if not IS_WIN and TOOL_SPECS[key]["win_only"] and bin_path.lower().endswith(".exe"):
        wine_bin = tools.get("wine", "")
        if not wine_bin:
            raise RuntimeError(f"'{key}' is Windows-only and Wine/CrossOver was not found.")
        return [wine_bin, bin_path, *args]
    return [bin_path, *args]


def parse_nointro_redump_dat(dat_path: pathlib.Path) -> tuple[dict, dict, dict, int]:
    tree = ET.parse(dat_path)
    root = tree.getroot()
    by_sha1, by_md5, by_crc_size, game_count = {}, {}, {}, 0
    for node in root.iter():
        if node.tag not in ("game", "machine"):
            continue
        g_name = (node.attrib.get("name") or "").strip()
        if not g_name:
            continue
        game_count += 1
        for rom in node.findall("rom"):
            r_name = (rom.attrib.get("name") or "").strip()
            sha1 = (rom.attrib.get("sha1") or "").strip().lower()
            md5 = (rom.attrib.get("md5") or "").strip().lower()
            crc = (rom.attrib.get("crc") or "").strip().lower()
            try:
                sz = int(rom.attrib.get("size") or -1)
            except ValueError:
                sz = -1
            if sha1:
                by_sha1[sha1] = (g_name, r_name)
            if md5:
                by_md5[md5] = (g_name, r_name)
            if crc and sz >= 0:
                by_crc_size[(crc, sz)] = (g_name, r_name)
    return by_sha1, by_md5, by_crc_size, game_count


def hash_file_stream(p: pathlib.Path) -> tuple[int, str, str, str]:
    h_md5, h_sha1, crc, size = hashlib.md5(), hashlib.sha1(), 0, 0
    with open(p, "rb") as f:
        while True:
            chunk = f.read(4 * 1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            crc = zlib.crc32(chunk, crc)
            h_md5.update(chunk)
            h_sha1.update(chunk)
    return size, f"{crc & 0xFFFFFFFF:08x}", h_md5.hexdigest().lower(), h_sha1.hexdigest().lower()


def decompress_chd_to_dir(tools: dict, chd_path: pathlib.Path, out_dir: pathlib.Path, log_fn=None) -> list[pathlib.Path]:
    flags = subprocess.CREATE_NO_WINDOW if IS_WIN else 0
    info_res = subprocess.run(build_tool_cmd(tools, "chdman", ["info", "-i", str(chd_path)]), capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=flags)
    info_txt = ((info_res.stdout or "") + "\n" + (info_res.stderr or "")).upper()
    is_dvd = ("DVD" in info_txt) and ("CHT2" not in info_txt) and ("GD-ROM" not in info_txt)
    if is_dvd:
        out_iso = out_dir / f"{chd_path.stem}.iso"
        res = subprocess.run(build_tool_cmd(tools, "chdman", ["extractdvd", "-i", str(chd_path), "-o", str(out_iso), "-f"]), capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=flags)
        if res.returncode == 0 and out_iso.exists():
            return [out_iso]
    else:
        out_cue = out_dir / f"{chd_path.stem}.cue"
        res = subprocess.run(build_tool_cmd(tools, "chdman", ["extractcd", "-i", str(chd_path), "-o", str(out_cue), "-f"]), capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=flags)
        if res.returncode == 0 and out_cue.exists():
            return sorted(p for p in out_dir.iterdir() if p.is_file())
        out_iso = out_dir / f"{chd_path.stem}.iso"
        res2 = subprocess.run(build_tool_cmd(tools, "chdman", ["extractdvd", "-i", str(chd_path), "-o", str(out_iso), "-f"]), capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=flags)
        if res2.returncode == 0 and out_iso.exists():
            return [out_iso]
    return []


def run_dat_audit_and_rename(target_path: pathlib.Path, dat_path: pathlib.Path, tools: dict, keep_decompressed_chd: bool = False, dry_run: bool = False, log_fn=None) -> str:
    by_sha1, by_md5, by_crc_size, game_count = parse_nointro_redump_dat(dat_path)
    if game_count == 0:
        return f"No <game> or <machine> entries found in {dat_path.name}."
    files = [target_path] if target_path.is_file() else sorted(p for p in target_path.rglob("*") if p.is_file())
    supported_exts = {".chd", ".zip", ".7z", ".rar", ".iso", ".bin", ".img", ".nes", ".sfc", ".smc", ".z64", ".n64", ".v64", ".gb", ".gbc", ".gba", ".nds", ".3ds", ".sms", ".gg", ".md", ".gen", ".32x", ".pce", ".ngp", ".ngc", ".ws", ".wsc", ".a26", ".a78", ".lnx", ".jag", ".col", ".int", ".vec"}
    scan_files = [f for f in files if f.suffix.lower() in supported_exts and f.suffix.lower() != ".cue"]
    matched_cnt = renamed_cnt = unmatched_cnt = 0
    report = [
        f"DAT Loaded: {dat_path.name} ({game_count:,} games indexed)",
        f"Mode: {'DRY RUN (Preview Only)' if dry_run else ('Decompress CHD + Rename' if keep_decompressed_chd else 'Verify & Rename In-Place')}",
        "-" * 72,
    ]
    for fpath in scan_files:
        ext = fpath.suffix.lower()
        match_info, extracted_files, tmp_dir = None, [], None
        try:
            if ext == ".chd":
                tmp_dir = pathlib.Path(tempfile.mkdtemp(prefix="rss_dat_chd_"))
                extracted_files = decompress_chd_to_dir(tools, fpath, tmp_dir, log_fn=log_fn)
                if not extracted_files:
                    unmatched_cnt += 1
                    report.append(f"[ERROR] {fpath.name}: failed to decompress CHD via chdman")
                    continue
                for ef in extracted_files:
                    if ef.suffix.lower() == ".cue":
                        continue
                    sz, crc, md5, sha1 = hash_file_stream(ef)
                    match_info = by_sha1.get(sha1) or by_md5.get(md5) or by_crc_size.get((crc, sz))
                    if match_info:
                        break
            elif ext in {".zip", ".7z", ".rar"}:
                tmp_dir = pathlib.Path(tempfile.mkdtemp(prefix="rss_dat_arc_"))
                if extract_with_7z(tools, fpath, tmp_dir, log_fn=log_fn):
                    for ef in sorted(p for p in tmp_dir.rglob("*") if p.is_file()):
                        if ef.suffix.lower() in {".txt", ".nfo", ".url", ".cue"}:
                            continue
                        sz, crc, md5, sha1 = hash_file_stream(ef)
                        match_info = by_sha1.get(sha1) or by_md5.get(md5) or by_crc_size.get((crc, sz))
                        if match_info:
                            break
            else:
                sz, crc, md5, sha1 = hash_file_stream(fpath)
                match_info = by_sha1.get(sha1) or by_md5.get(md5) or by_crc_size.get((crc, sz))

            if not match_info:
                unmatched_cnt += 1
                report.append(f"[NO MATCH] {fpath.name}")
                continue
            matched_cnt += 1
            safe_game = re.sub(r'[<>:"/\\|?*]', "_", match_info[0]).strip()
            if ext == ".chd" and keep_decompressed_chd and not dry_run:
                out_folder = (fpath.parent / safe_game) if len(extracted_files) > 1 else fpath.parent
                out_folder.mkdir(parents=True, exist_ok=True)
                cue_files = [ef for ef in extracted_files if ef.suffix.lower() == ".cue"]
                if cue_files:
                    cue_txt = cue_files[0].read_text(encoding="utf-8", errors="replace")
                    bin_files = sorted(ef for ef in extracted_files if ef.suffix.lower() != ".cue")
                    for idx_b, bf in enumerate(bin_files, 1):
                        new_bname = f"{safe_game}.bin" if len(bin_files) == 1 else f"{safe_game} (Track {idx_b:02d}).bin"
                        cue_txt = cue_txt.replace(f'"{bf.name}"', f'"{new_bname}"')
                        shutil.move(str(bf), str(out_folder / new_bname))
                    (out_folder / f"{safe_game}.cue").write_text(cue_txt, encoding="utf-8")
                else:
                    for ef in extracted_files:
                        shutil.move(str(ef), str(out_folder / f"{safe_game}{ef.suffix.lower()}"))
                renamed_cnt += 1
                report.append(f"[DECOMPRESSED + RENAMED] {fpath.name} -> {safe_game}")
            else:
                target_new = fpath.with_name(f"{safe_game}{ext}")
                if fpath.name == target_new.name:
                    report.append(f"[VERIFIED OK] {fpath.name}")
                elif dry_run:
                    renamed_cnt += 1
                    report.append(f"[WOULD RENAME] {fpath.name} -> {target_new.name}")
                elif target_new.exists():
                    report.append(f"[VERIFIED - TARGET EXISTS] {fpath.name} -> {target_new.name}")
                else:
                    fpath.rename(target_new)
                    renamed_cnt += 1
                    report.append(f"[RENAMED] {fpath.name} -> {target_new.name}")
                    if log_fn:
                        log_fn(f"[DAT RENAME] {fpath.name} -> {target_new.name}")
        finally:
            if tmp_dir and tmp_dir.exists():
                shutil.rmtree(tmp_dir, ignore_errors=True)
    report.append("-" * 72)
    report.append(f"Summary: {len(scan_files)} scanned | {matched_cnt} matched | {renamed_cnt} {'to rename' if dry_run else 'renamed'} | {unmatched_cnt} unmatched")
    return "\n".join(report)


def extract_with_7z(tools: dict, archive: pathlib.Path, out_dir: pathlib.Path, log_fn=None) -> bool:
    flags = subprocess.CREATE_NO_WINDOW if IS_WIN else 0
    cmd = build_tool_cmd(tools, "7z", ["x", str(archive), f"-o{out_dir}", "-y"])
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=flags)
    if res.returncode != 0:
        if log_fn:
            tail = "\n".join((res.stderr or res.stdout or "").splitlines()[-20:])
            log_fn(f"[7Z ERROR] {archive.name} (exit {res.returncode}):\n{tail}")
        return False
    for _ in range(2):
        nested = [p for p in sorted(out_dir.rglob("*")) if p.is_file() and p.suffix.lower() in {".zip", ".7z"}]
        if not nested:
            break
        for n_arc in nested:
            if log_fn:
                log_fn(f"[NESTED ARCHIVE] Unpacking {n_arc.name} inside {archive.name}")
            n_cmd = build_tool_cmd(tools, "7z", ["x", str(n_arc), f"-o{n_arc.parent}", "-y"])
            subprocess.run(n_cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=flags)
            n_arc.unlink(missing_ok=True)
    return True


JUNK_NAME_PATTERNS = re.compile(
    r"(?:vimm'?s?\s*lair|cdromance|romsfun|romspure|coolrom|wowroms|emulatorgames|romhustler|freeroms|portalroms|theisozone|downloaded\s*from|visit\s*us\s*at)",
    re.IGNORECASE,
)
JUNK_EXTS = {".url", ".lnk", ".website", ".ds_store"}
RETRO_PC_SYSTEMS = {"dos", "pc", "windows", "win31", "win9x", "scummvm", "pc98", "x68000", "fmtowns", "ports"}
ALWAYS_UNSAFE_EXTS = {".ps1", ".vbs", ".vbe", ".wsf", ".wsh", ".hta", ".scr", ".msi", ".msp", ".pif", ".cpl", ".reg", ".php"}
NON_PC_EXEC_EXTS = ALWAYS_UNSAFE_EXTS | {".exe", ".bat", ".cmd", ".com", ".dll", ".sys", ".drv", ".js", ".jse"}
KNOWN_MALWARE_NAMES = {
    "setup-instaler.exe",
    "setup-installer.exe",
    "installer-setup.exe",
    "setup-file.exe",
    "runtimebroker.exe",
    "dl.php",
}


def destroy_malware_permanently(p: pathlib.Path) -> None:
    """Overwrite file bytes with random data, flush, rename, and permanently unlink (bypasses Recycle Bin)."""
    try:
        if not p.exists() or not p.is_file():
            return
        try:
            os.chmod(p, 0o666)
        except OSError:
            pass
        size = p.stat().st_size
        if size > 0:
            chunk_size = 1024 * 1024
            with open(p, "r+b", buffering=0) as f:
                remaining = size
                while remaining > 0:
                    to_write = min(chunk_size, remaining)
                    f.write(os.urandom(to_write))
                    remaining -= to_write
                f.flush()
                os.fsync(f.fileno())
        scrambled = p.with_name(f".purged_{os.urandom(8).hex()}.tmp")
        p.rename(scrambled)
        scrambled.unlink(missing_ok=True)
    except OSError:
        try:
            p.unlink(missing_ok=True)
        except OSError:
            pass


def is_pe_executable(p: pathlib.Path) -> bool:
    try:
        if not p.is_file() or p.stat().st_size < 64:
            return False
        with open(p, "rb") as f:
            return f.read(2) == b"MZ"
    except OSError:
        return False


def is_malware_or_unsafe_payload(p: pathlib.Path, sys_id: str) -> tuple[bool, str]:
    low_name = p.name.lower()
    low_ext = p.suffix.lower()
    sys_low = (sys_id or "").lower()

    if low_name in KNOWN_MALWARE_NAMES:
        return True, f"known malware filename ({p.name})"

    if low_ext in {".zip", ".7z", ".rar", ".iso", ".bin", ".cue", ".chd", ".rvz", ".pbp", ".nsp", ".xci", ".wua"} and is_pe_executable(p):
        return True, f"disguised Windows PE executable inside {low_ext} file ({p.name})"

    blocked_exts = ALWAYS_UNSAFE_EXTS if sys_low in RETRO_PC_SYSTEMS else NON_PC_EXEC_EXTS
    if low_ext in blocked_exts:
        return True, f"blocked executable/script payload ({p.name})"

    return False, ""
DOC_EXTS = {".txt", ".nfo", ".pdf", ".htm", ".html", ".rtf", ".doc", ".docx"}
NON_ROM_EXTS = JUNK_EXTS | DOC_EXTS | {
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".ico",
    ".mp4", ".mkv", ".avi", ".webm", ".mp3", ".wav", ".ogg",
    ".py", ".pyw", ".pyc", ".ps1", ".bat", ".cmd", ".exe", ".dll",
    ".ini", ".cfg", ".log", ".db", ".xml", ".dat", ".bak", ".tmp", ".temp", ".part", ".crdownload",
}


def is_packin_junk(p: pathlib.Path) -> bool:
    low = p.name.lower()
    if low in {"thumbs.db", ".ds_store", "desktop.ini"}:
        return True
    if p.suffix.lower() in JUNK_EXTS:
        return True
    if p.suffix.lower() in (DOC_EXTS | {".md"}) and JUNK_NAME_PATTERNS.search(p.stem):
        return True
    return False


def is_text_readme_md(p: pathlib.Path, sys_id: str) -> bool:
    if p.suffix.lower() != ".md" or not p.is_file():
        return False
    sz = p.stat().st_size
    if sz == 0 or sz > 262144:
        return False
    low_stem = p.stem.lower()
    if any(k in low_stem for k in ("readme", "read_me", "read-me", "changelog", "changes", "history", "manual", "guide", "credits", "patch", "notes", "info", "translation", "faq", "walkthrough", "about", "license")):
        return True
    if sys_id not in {"megadrive", "sega32x", "snes"}:
        return True
    sample = p.read_bytes()[:8192]
    if b"\x00" in sample:
        return False
    # Mega Drive / SNES binary ROMs are >= 32 KB and almost always align to 512/1024-byte blocks with high non-ASCII byte density
    printable = sum(1 for b in sample if b in (9, 10, 13) or 32 <= b <= 126 or b >= 160)
    if len(sample) > 0 and (printable / len(sample)) >= 0.92:
        return True
    return False


def normalize_md_rom_extension(rom_path: pathlib.Path, sys_id: str) -> pathlib.Path:
    if rom_path.suffix.lower() != ".md" or not rom_path.is_file():
        return rom_path
    if sys_id in {"megadrive", "sega32x"}:
        new_ext = ".32x" if sys_id == "sega32x" else ".bin"
        target = rom_path.with_suffix(new_ext)
        if not target.exists():
            rom_path.rename(target)
            return target
    elif sys_id == "snes":
        sz = rom_path.stat().st_size
        new_ext = ".smc" if (sz % 1024 == 512) else ".sfc"
        target = rom_path.with_suffix(new_ext)
        if not target.exists():
            rom_path.rename(target)
            return target
    return rom_path


def convert_cart_to_zip(tools: dict, src: pathlib.Path, dst_zip: pathlib.Path, sys_id: str = "") -> bool:
    if src.suffix.lower() == ".zip":
        shutil.copy2(src, dst_zip)
        return True
    norm_src = normalize_md_rom_extension(src, sys_id)
    cmd = build_tool_cmd(tools, "7z", ["a", "-tzip", "-mx=9", str(dst_zip), str(norm_src)])
    return subprocess.run(cmd, capture_output=True).returncode == 0 and dst_zip.exists()



def run_cmd_with_progress(cmd: list[str], cwd: str | None = None, progress_cb=None) -> subprocess.CompletedProcess:
    creationflags = subprocess.CREATE_NO_WINDOW if IS_WIN else 0
    proc = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, bufsize=0, creationflags=creationflags)
    buf = bytearray()
    lines = []
    pct_re = re.compile(r"(\d{1,3}(?:\.\d+)?)\s*%")
    while True:
        ch = proc.stdout.read(1)
        if not ch:
            break
        if ch in (b"\r", b"\n"):
            if buf:
                line = buf.decode("utf-8", errors="replace").strip()
                buf.clear()
                if line:
                    m = pct_re.search(line)
                    if m and progress_cb:
                        try:
                            progress_cb(float(m.group(1)))
                        except ValueError:
                            pass
                    lines.append(line)
                    if len(lines) > 40:
                        lines.pop(0)
        else:
            buf.append(ch[0])
    rc = proc.wait()
    return subprocess.CompletedProcess(cmd, rc, stdout="\n".join(lines), stderr="")

def sanitize_disc_ascii(text: str) -> str:
    text = text.replace("Ã£Æ’Â»", " - ")
    norm = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    norm = re.sub(r"\s{2,}", " ", norm).strip()
    return re.sub(r"\s+\.", ".", norm)

def prepare_disc_for_chdman(src_path: pathlib.Path, log_fn=None) -> pathlib.Path:
    disc_dir = src_path.parent
    rename_map: dict[str, str] = {}

    for entry in sorted(disc_dir.iterdir()):
        if not entry.is_file():
            continue
        clean_name = sanitize_disc_ascii(entry.name)
        if clean_name and clean_name != entry.name:
            target = disc_dir / clean_name
            if not target.exists():
                entry.rename(target)
                rename_map[entry.name] = clean_name

    updated_src = disc_dir / rename_map.get(src_path.name, src_path.name)

    if updated_src.suffix.lower() == ".cue" and updated_src.is_file():
        txt = updated_src.read_text(encoding="utf-8", errors="ignore")
        for old_nm, new_nm in rename_map.items():
            txt = txt.replace(old_nm, new_nm)
        refs = re.findall(r'FILE\s+"([^"]+)"', txt, re.IGNORECASE)
        if refs:
            bins = [f for f in sorted(disc_dir.iterdir()) if f.is_file() and f.suffix.lower() in {".bin", ".img"}]
            if len(refs) == 1 and not (disc_dir / refs[0]).exists() and len(bins) == 1:
                txt = re.sub(r'(FILE\s+")[^"]+(")', rf'\g<1>{bins[0].name}\g<2>', txt, count=1, flags=re.IGNORECASE)
            else:
                norm = lambda s: re.sub(r'[^a-z0-9]+', '_', s.lower()).strip('_')
                bin_map = {norm(b.name): b.name for b in bins}
                def _repl(m):
                    ref_name = m.group(2)
                    if (disc_dir / ref_name).exists():
                        return m.group(0)
                    alt_comma = ref_name.replace(",", "_")
                    if (disc_dir / alt_comma).exists():
                        return f'{m.group(1)}{alt_comma}{m.group(3)}'
                    matched = bin_map.get(norm(ref_name))
                    if matched:
                        return f'{m.group(1)}{matched}{m.group(3)}'
                    return m.group(0)
                txt = re.sub(r'(FILE\s+")([^"]+)(")', _repl, txt, flags=re.IGNORECASE)
        clean_lines = []
        for line in txt.splitlines():
            if line.strip().upper().startswith("FILE "):
                line = sanitize_disc_ascii(line)
            clean_lines.append(line)
        updated_src.write_bytes(("\n".join(clean_lines) + "\n").encode("ascii", errors="ignore"))

    if disc_dir.name.lower() not in SYSTEM_CATALOG and disc_dir.name.lower() not in FOLDER_ALIASES:
        clean_dir_name = sanitize_disc_ascii(disc_dir.name)
        if clean_dir_name and clean_dir_name != disc_dir.name:
            new_disc_dir = disc_dir.parent / clean_dir_name
            if not new_disc_dir.exists():
                disc_dir.rename(new_disc_dir)
                updated_src = new_disc_dir / updated_src.name
                if log_fn:
                    log_fn(f"[SANITIZED] Renamed folder '{disc_dir.name}' -> '{clean_dir_name}'")

    return updated_src

def convert_to_chd(tools: dict, src: pathlib.Path, dst_chd: pathlib.Path, dvd: bool = False, progress_cb=None, log_fn=None) -> bool:
    src = prepare_disc_for_chdman(src, log_fn=log_fn)
    is_dvd = dvd or src.suffix.lower() == ".iso"
    if is_dvd and src.suffix.lower() == ".iso" and src.is_file():
        rem_bytes = src.stat().st_size % 2048
        if rem_bytes != 0:
            pad_len = 2048 - rem_bytes
            if log_fn:
                log_fn(f"[ISO ALIGN] Padding {src.name} by {pad_len} zero byte(s) to 2048-byte sector boundary")
            with open(src, "ab") as iso_f:
                iso_f.write(b"\x00" * pad_len)
    mode = "createdvd" if is_dvd else "createcd"
    cmd = build_tool_cmd(tools, "chdman", [mode, "-i", str(src), "-o", str(dst_chd), "-f"])
    res = run_cmd_with_progress(cmd, cwd=str(src.parent), progress_cb=progress_cb)
    if res.returncode != 0 and mode == "createdvd":
        if log_fn:
            log_fn(f"[CHDMAN RETRY] createdvd failed on {src.name}, retrying with createcd...")
        dst_chd.unlink(missing_ok=True)
        cmd = build_tool_cmd(tools, "chdman", ["createcd", "-i", str(src), "-o", str(dst_chd), "-f"])
        res = run_cmd_with_progress(cmd, cwd=str(src.parent), progress_cb=progress_cb)
    if res.returncode != 0:
        if log_fn:
            log_fn(f"[CHDMAN ERROR] {src.name} (exit {res.returncode}):\n{res.stdout}")
        return False
    ver = build_tool_cmd(tools, "chdman", ["verify", "-i", str(dst_chd)])
    vres = subprocess.run(ver, capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=(subprocess.CREATE_NO_WINDOW if IS_WIN else 0))
    if vres.returncode != 0:
        if log_fn:
            log_fn(f"[CHDMAN VERIFY ERROR] {dst_chd.name} (exit {vres.returncode}):\n{vres.stderr or vres.stdout}")
        dst_chd.unlink(missing_ok=True)
        return False
    return dst_chd.exists() and dst_chd.stat().st_size > 102400



def convert_to_cso(tools: dict, src: pathlib.Path, dst_cso: pathlib.Path, progress_cb=None) -> bool:
    cmd = build_tool_cmd(tools, "maxcso", [str(src), "-o", str(dst_cso)])
    return run_cmd_with_progress(cmd, progress_cb=progress_cb).returncode == 0 and dst_cso.exists() and dst_cso.stat().st_size > 102400

def convert_to_rvz(tools: dict, src: pathlib.Path, dst_rvz: pathlib.Path, progress_cb=None) -> bool:
    cmd = build_tool_cmd(tools, "DolphinTool", ["convert", "-i", str(src), "-o", str(dst_rvz), "-f", "rvz", "-c", "zstd", "-l", "5", "-b", "131072"])
    if run_cmd_with_progress(cmd, progress_cb=progress_cb).returncode != 0:
        return False
    ver = build_tool_cmd(tools, "DolphinTool", ["verify", "-i", str(dst_rvz)])
    if subprocess.run(ver, capture_output=True).returncode != 0:
        dst_rvz.unlink(missing_ok=True)
        return False
    return dst_rvz.exists() and dst_rvz.stat().st_size > 1048576

def convert_xbox_xgd(tools: dict, src: pathlib.Path, out_dir: pathlib.Path, fmt: str) -> pathlib.Path | None:
    flag_map = {".xiso": "--xiso", ".cso": "--cso", ".cci": "--cci", ".god": "--god", ".zar": "--zar"}
    flag = flag_map.get(fmt)
    if not flag:
        return None
    out_target = out_dir if fmt == ".god" else (out_dir / f"{src.stem}{fmt}")
    args = [flag, str(src), str(out_target)] if fmt in {".god", ".zar"} else [flag, "--full-scrub", str(src), str(out_dir)]
    cmd = build_tool_cmd(tools, "XGDTool", args)
    if subprocess.run(cmd, capture_output=True).returncode != 0:
        return None
    if fmt == ".god":
        return out_dir if any(out_dir.iterdir()) else None
    cand = out_dir / f"{src.stem}{fmt}"
    if not cand.exists() and fmt == ".xiso":
        cand = out_dir / f"{src.stem}.iso"
    if not cand.exists() or cand.stat().st_size <= 1048576:
        return None
    ver_cmd = build_tool_cmd(tools, "XGDTool", ["--verify", str(cand)])
    if subprocess.run(ver_cmd, capture_output=True).returncode != 0:
        cand.unlink(missing_ok=True)
        return None
    return cand


def convert_wiiu_wua(tools: dict, folder: pathlib.Path, dst_wua: pathlib.Path) -> bool:
    cmd = build_tool_cmd(tools, "zarchive", [str(folder), str(dst_wua)])
    return subprocess.run(cmd, capture_output=True).returncode == 0 and dst_wua.exists() and dst_wua.stat().st_size > 1048576


def convert_jaguarcd_bigpimg(tools: dict, disc_src: pathlib.Path, dst_bigpimg: pathlib.Path, key_seq: str = "{ESC},{DOWN},{DOWN},{DOWN},{ENTER},{ENTER}") -> bool:
    if not IS_WIN and not tools.get("wine"):
        raise RuntimeError("Jaguar CD BigPEmu automation requires Windows or Wine.")
    cmd = build_tool_cmd(tools, "BigPEmu", ["*", "-devmode"])
    proc = subprocess.Popen(cmd)
    try:
        time.sleep(2.5)
        if IS_WIN:
            ps_keys = (
                "$ws = New-Object -ComObject WScript.Shell; "
                "$ws.AppActivate('BigPEmu'); Start-Sleep -Milliseconds 400; "
                + " ".join(f"$ws.SendKeys('{k.strip()}'); Start-Sleep -Milliseconds 300;" for k in key_seq.split(",") if k.strip()) + " Start-Sleep -Milliseconds 300; "
                f"$ws.SendKeys('{str(disc_src)}'); Start-Sleep -Milliseconds 300; $ws.SendKeys('{{ENTER}}')"
            )
            subprocess.run(["powershell", "-NoProfile", "-Command", ps_keys], capture_output=True)
        last_sz, stable = -1, 0
        for _ in range(90):
            time.sleep(2.0)
            if dst_bigpimg.exists():
                sz = dst_bigpimg.stat().st_size
                if sz > 1048576 and sz == last_sz:
                    stable += 1
                    if stable >= 2:
                        return True
                else:
                    stable = 0
                last_sz = sz
        return False
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


def build_m3u_sets(staged_files: list[pathlib.Path], work_dir: pathlib.Path, style: str) -> list[pathlib.Path]:
    groups: dict[str, list[tuple[int, pathlib.Path]]] = {}
    singles: list[pathlib.Path] = []
    for f in staged_files:
        m = DISC_RE.search(f.stem)
        if m and f.suffix.lower() in M3U_EXTS:
            title = re.sub(r"\s{2,}", " ", DISC_RE.sub("", f.stem)).strip(" -_")
            tok = m.group(1)
            idx = int(tok) if tok.isdigit() else (100 + ord(tok.upper()))
            groups.setdefault(title, []).append((idx, f))
        else:
            singles.append(f)
    final_items = list(singles)
    for title, discs in sorted(groups.items()):
        if len(discs) < 2:
            final_items.append(discs[0][1])
            continue
        discs.sort(key=lambda x: x[0])
        sub_name = f"{title}.m3u" if style == "subfolder" else ".hidden"
        sub_dir = work_dir / sub_name
        sub_dir.mkdir(exist_ok=True)
        lines = []
        for _, df in discs:
            dest_d = sub_dir / df.name
            shutil.move(str(df), str(dest_d))
            lines.append(f"{sub_name}/{dest_d.name}")
        m3u = work_dir / f"{title}.m3u"
        m3u.write_text("\n".join(lines) + "\n", encoding="utf-8")
        final_items.append(m3u)
    return final_items

def run_ssh_bash(t_cfg: dict, script: str) -> subprocess.CompletedProcess:
    b64 = base64.b64encode(script.encode("utf-8")).decode("ascii")
    cmd = ["ssh", "-p", t_cfg.get("ssh_port", "22"), "-o", "ConnectTimeout=15", "-o", "BatchMode=yes"]
    if t_cfg.get("ssh_key"):
        cmd.extend(["-i", t_cfg["ssh_key"]])
    cmd.append(f"{t_cfg['ssh_user']}@{t_cfg['ssh_host']}")
    cmd.append(f"echo {b64} | base64 -d | bash")
    return subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace")


def scan_destination_inventory(t_cfg: dict, remote_sys_dir: str) -> dict[str, tuple[str, int]]:
    inv: dict[str, tuple[str, int]] = {}
    if t_cfg["mode"] == "SSH/SCP":
        res = run_ssh_bash(t_cfg, f'if [ -d "{remote_sys_dir}" ]; then cd "{remote_sys_dir}" && find . -maxdepth 2 -type f -printf "%P\\t%s\\n"; fi')
        for line in (res.stdout or "").splitlines():
            if "\t" in line:
                rel, sz = line.rsplit("\t", 1)
                inv[rel.strip()] = (normalize_title(pathlib.PurePosixPath(rel).stem), int(sz or 0))
    else:
        p_dir = pathlib.Path(remote_sys_dir)
        if p_dir.is_dir():
            for f in p_dir.rglob("*"):
                if f.is_file():
                    rel = f.relative_to(p_dir).as_posix()
                    inv[rel] = (normalize_title(f.stem), f.stat().st_size)
    return inv


def classify_transfers(staged: list[pathlib.Path], inv: dict[str, tuple[str, int]]) -> tuple[list, list, list]:
    brand_new, dupes, upgrades = [], [], []
    for f in staged:
        nk = normalize_title(f.stem)
        f_ver = parse_version_tuple(f.stem)
        if f.name in inv:
            dupes.append((f, f.name))
            continue
        older_matches = []
        same_title_other = []
        for rel, (r_nk, _) in inv.items():
            if r_nk == nk:
                r_ver = parse_version_tuple(pathlib.PurePosixPath(rel).stem)
                if f_ver > (0,) and f_ver > r_ver:
                    older_matches.append(rel)
                else:
                    same_title_other.append(rel)
        if older_matches:
            upgrades.append((f, older_matches))
        elif same_title_other:
            dupes.append((f, same_title_other[0]))
        else:
            brand_new.append(f)
    return brand_new, dupes, upgrades


def verify_remote_mount_rw(t_cfg: dict, dst_dir: str) -> tuple[bool, str]:
    if t_cfg["mode"] != "SSH/SCP" or not dst_dir.startswith("/media/"):
        return True, ""
    parts = pathlib.PurePosixPath(dst_dir).parts
    mount_root = "/".join(parts[:3]) if len(parts) >= 3 else dst_dir
    res = run_ssh_bash(t_cfg, f"mount | grep '{mount_root}'")
    info = (res.stdout or "").strip()
    if "(rw" not in info:
        return False, f"Mount check failed for {mount_root}: not mounted read-write ({info or 'unmounted'})"
    return True, ""


def transfer_item(t_cfg: dict, src: pathlib.Path, dst_dir: str, pacing: dict) -> bool:
    time.sleep(pacing["chunk_delay_s"])
    ok_mnt, _ = verify_remote_mount_rw(t_cfg, dst_dir)
    if not ok_mnt:
        return False
    if t_cfg["mode"] == "SSH/SCP":
        run_ssh_bash(t_cfg, f'mkdir -p "{dst_dir}"')
        cmd = ["scp", "-P", t_cfg.get("ssh_port", "22"), "-o", "ConnectTimeout=15", "-o", "ServerAliveInterval=10", "-p", "-l", str(pacing["bwlimit_kbps"])]
        if t_cfg.get("ssh_key"):
            cmd.extend(["-i", t_cfg["ssh_key"]])
        if src.is_dir():
            cmd.append("-r")
        cmd.extend([str(src), f"{t_cfg['ssh_user']}@{t_cfg['ssh_host']}:{dst_dir}/"])
        if subprocess.run(cmd, capture_output=True).returncode != 0:
            return False
        if src.is_file():
            remote_file = f"{dst_dir.rstrip('/')}/{src.name}"
            sz_res = run_ssh_bash(t_cfg, f'stat -c%s "{remote_file}" 2>/dev/null || echo 0')
            remote_sz = int((sz_res.stdout or "0").strip() or 0)
            return remote_sz == src.stat().st_size
        return True
    out_dir = pathlib.Path(dst_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    dst = out_dir / src.name
    if src.is_dir():
        shutil.copytree(src, dst, dirs_exist_ok=True)
        return dst.is_dir()
    shutil.copy2(src, dst)
    return dst.exists() and dst.stat().st_size == src.stat().st_size


def sync_system_extra_paths(sys_id: str, t_key: str, cfg_mgr: ConfigManager, t_cfg: dict, pacing: dict, log_fn) -> list[str]:
    errs = []
    meta = SYSTEM_CATALOG.get(sys_id, {})
    for ep in meta.get("extra_paths", []):
        src_str = cfg_mgr.cfg["ExtraSources"].get(f"{sys_id}.{ep}", "").strip()
        dst_str = t_cfg.get(f"extra.{sys_id}.{ep}", "").strip()
        if not src_str or not dst_str:
            continue
        src_p = pathlib.Path(src_str)
        if not src_p.is_dir():
            continue
        entries = [x for x in sorted(src_p.iterdir()) if not x.name.startswith(".")]
        if not entries:
            continue
        log_fn(f"[EXTRA SYNC] {t_key.upper()}/{sys_id} [{ep}]: syncing {len(entries)} item(s) -> {dst_str}")
        for entry in entries:
            if transfer_item(t_cfg, entry, dst_str, pacing):
                log_fn(f"  [OK] {sys_id} [{ep}]: {entry.name}")
            else:
                errs.append(f"[{t_key}/{sys_id}:{ep}] Failed transferring {entry.name}")
    return errs


def delete_remote_old_files(t_cfg: dict, dst_dir: str, rel_paths: list[str]):
    if t_cfg["mode"] == "SSH/SCP":
        cmds = "\n".join(f'rm -f "{dst_dir}/{rp}"' for rp in rel_paths)
        run_ssh_bash(t_cfg, cmds)
    else:
        for rp in rel_paths:
            p = pathlib.Path(dst_dir) / rp
            if p.exists():
                move_to_trash(p)


def audit_bios_folder(bios_dir_str: str, roms_dir_str: str, status_json_str: str = "") -> str:
    if not bios_dir_str:
        return "Configure a BIOS directory path first."
    if status_json_str and os.path.isfile(status_json_str):
        data = json.loads(pathlib.Path(status_json_str).read_text(encoding="utf-8-sig"))
        skip = {"images", "videos", "manuals", "imgs", "gamelist.xml", "_info.txt"}
        lines = []
        for sys_id, info in sorted(data.items()):
            s_dir = pathlib.Path(roms_dir_str) / sys_id
            has_roms = s_dir.is_dir() and any(x.name.lower() not in skip and not x.name.startswith(".") for x in s_dir.iterdir())
            bad = [b for b in info.get("biosFiles", []) if b.get("status") != "VALID"]
            if has_roms and bad:
                lines.append(f"[{sys_id}] {info.get('name', sys_id)}")
                for b in bad:
                    lines.append(f"  - {b.get('status')}: {b.get('path')} (MD5: {b.get('md5')})")
        return "\n".join(lines) if lines else "ALL BIOS FILES VALID FOR ALL ACTIVE SYSTEMS!"
    b_path = pathlib.Path(bios_dir_str)
    if not b_path.is_dir():
        return f"BIOS folder not found at: {bios_dir_str}"
    files = [f.name for f in sorted(b_path.iterdir()) if f.is_file()]
    return f"Found {len(files)} BIOS file(s) in {bios_dir_str}.\n(Tip: Load Batocera's bios_status.json for full MD5 active-system verification.)"

def bundle_pc98_dosbox_packages(
    items: list[pathlib.Path],
    stage_dir: pathlib.Path,
    outputs: list[pathlib.Path],
    consumed_sources: list[pathlib.Path],
    log_fn,
) -> set[pathlib.Path]:
    """Bundles loose PC-98 .hdi + dosbox-x.conf + .map files into <Stem>.pc folders for Batocera DOSBox-X."""
    handled: set[pathlib.Path] = set()
    files = [f for f in items if f.is_file()]
    hdis = [f for f in files if f.suffix.lower() == ".hdi"]
    confs = [f for f in files if f.name.lower() == "dosbox-x.conf" or f.suffix.lower() == ".conf"]
    maps = [f for f in files if f.suffix.lower() == ".map"]
    if not hdis or (not confs and not maps):
        return handled

    for hdi in hdis:
        stem_low = hdi.stem.lower()
        base_token = stem_low.split("_")[0]
        matched_confs = [c for c in confs if c.stem.lower() == stem_low or c.name.lower() == "dosbox-x.conf"]
        matched_maps = [
            m for m in maps
            if m.stem.lower() == stem_low or (len(base_token) >= 3 and base_token in m.stem.lower()) or len(hdis) == 1
        ]
        if not matched_confs and not matched_maps:
            continue
        pc_dir = stage_dir / f"{hdi.stem}.pc"
        pc_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(hdi, pc_dir / hdi.name)
        handled.add(hdi)
        consumed_sources.append(hdi)
        for extra in matched_confs + matched_maps:
            if extra in handled:
                continue
            shutil.copy2(extra, pc_dir / extra.name)
            handled.add(extra)
            consumed_sources.append(extra)
        outputs.append(pc_dir)
        log_fn(f"[PC98 BUNDLE] Packaged {pc_dir.name} ({1 + len(matched_confs) + len(matched_maps)} files)")
    return handled

def convert_system_for_target(sys_id: str, fmt: str, src_dir: pathlib.Path, stage_dir: pathlib.Path, tools: dict, log_fn, progress_cb=None, stage_cb=None) -> tuple[list[pathlib.Path], list[pathlib.Path], list[str]]:
    meta = SYSTEM_CATALOG[sys_id]
    outputs, consumed_sources, errors = [], [], []
    if not src_dir.is_dir():
        return outputs, consumed_sources, errors

    items = [p for p in sorted(src_dir.iterdir()) if not p.name.startswith((".", "_"))]
    multidisc_titles: set[str] = set()
    if SYSTEM_CATALOG[sys_id].get("m3u") and meta["kind"] == "cart":
        title_counts: dict[str, int] = {}
        for p_it in items:
            if p_it.is_file() and p_it.suffix.lower() in M3U_EXTS and DISC_RE.search(p_it.stem):
                t_clean = re.sub(r"\s{2,}", " ", DISC_RE.sub("", p_it.stem)).strip(" -_")
                title_counts[t_clean] = title_counts.get(t_clean, 0) + 1
        multidisc_titles = {t for t, c in title_counts.items() if c >= 2}
    pc98_bundled = bundle_pc98_dosbox_packages(items, stage_dir, outputs, consumed_sources, log_fn) if sys_id == "pc98" else set()
    for item in items:
        if item in pc98_bundled:
            continue
        if item.is_dir() and item.name.lower() in {"images", "videos", "manuals", "new", "patch"}:
            continue
        is_disc_dir = False
        if meta["kind"] == "disc":
            if item.is_dir():
                disc_hits = [f for f in item.rglob("*") if f.is_file() and f.suffix.lower() in {".cue", ".gdi", ".iso", ".ccd"}]
                if not disc_hits:
                    continue
                is_disc_dir = True
            elif not (item.is_file() and item.suffix.lower() in {".zip", ".7z", ".rar"}):
                continue
        if item.is_file():
            bad_item, bad_reason = is_malware_or_unsafe_payload(item, sys_id)
            if bad_item:
                destroy_malware_permanently(item)
                log_fn(f"[SECURITY DESTROYED] {sys_id}: permanently wiped {bad_reason}")
                continue
        if item.is_file() and (item.suffix.lower() in {".m3u", ".txt", ".xml", ".png", ".jpg", ".jpeg", ".pdf", ".py", ".pyw", ".pyc", ".pyo", ".ps1", ".bat", ".cmd", ".exe", ".dll", ".ini", ".cfg", ".log", ".db", ".bak", fmt.lower()} or (item.suffix.lower() == ".sh" and sys_id != "ports")):
            continue
        tmp_work = pathlib.Path(tempfile.mkdtemp(prefix=f"rss_{sys_id}_"))
        try:
            work_item = item
            if is_disc_dir:
                staged_sub = tmp_work / item.name
                shutil.copytree(item, staged_sub)
                disc_cands = [f for f in sorted(staged_sub.rglob("*")) if f.is_file() and f.suffix.lower() in {".cue", ".gdi", ".iso", ".ccd"}]
                work_item = disc_cands[0]
            if item.is_file() and is_packin_junk(item):
                move_to_trash(item)
                log_fn(f"[JUNK REMOVED] {sys_id}: deleted pack-in file {item.name}")
                continue
            if item.is_file() and item.suffix.lower() == ".cht":
                cht_bucket = stage_dir / "_cht"
                cht_bucket.mkdir(parents=True, exist_ok=True)
                shutil.copy2(item, cht_bucket / item.name)
                consumed_sources.append(item)
                continue
            if item.is_file() and (item.suffix.lower() in DOC_EXTS or is_text_readme_md(item, sys_id)):
                readme_bucket = stage_dir / "_readmes"
                readme_bucket.mkdir(parents=True, exist_ok=True)
                shutil.copy2(item, readme_bucket / item.name)
                consumed_sources.append(item)
                continue
            if item.is_file() and item.suffix.lower() in {".7z", ".zip", ".rar"}:
                if stage_cb: stage_cb(f"extracting {item.name}", None)
                if not extract_with_7z(tools, item, tmp_work, log_fn=log_fn):
                    errors.append(f"[{sys_id}] Failed extracting {item.name}")
                    continue
                rom_candidates = []
                for ef in sorted(tmp_work.rglob("*")):
                    if not ef.is_file():
                        continue
                    bad_ef, bad_ef_reason = is_malware_or_unsafe_payload(ef, sys_id)
                    if bad_ef:
                        destroy_malware_permanently(ef)
                        log_fn(f"[SECURITY DESTROYED] {sys_id}: permanently wiped {bad_ef_reason} from {item.name}")
                        continue
                    if is_packin_junk(ef):
                        ef.unlink(missing_ok=True)
                        continue
                    if ef.suffix.lower() in DOC_EXTS or is_text_readme_md(ef, sys_id):
                        readme_bucket = stage_dir / "_readmes"
                        readme_bucket.mkdir(parents=True, exist_ok=True)
                        dest_doc = readme_bucket / f"{item.stem}__{ef.name}" if (readme_bucket / ef.name).exists() else (readme_bucket / ef.name)
                        shutil.copy2(ef, dest_doc)
                        ef.unlink(missing_ok=True)
                        continue
                    if ef.suffix.lower() == ".cht":
                        cht_bucket = stage_dir / "_cht"
                        cht_bucket.mkdir(parents=True, exist_ok=True)
                        dest_c = cht_bucket / (f"{item.stem}__{ef.name}" if (cht_bucket / ef.name).exists() else ef.name)
                        shutil.copy2(ef, dest_c)
                        ef.unlink(missing_ok=True)
                        continue
                    if sys_id == "ps2" and ef.suffix.lower() == ".pnach":
                        pnach_bucket = stage_dir / "_pnach"
                        pnach_bucket.mkdir(parents=True, exist_ok=True)
                        dest_pn = pnach_bucket / (f"{item.stem}__{ef.name}" if (pnach_bucket / ef.name).exists() else ef.name)
                        shutil.copy2(ef, dest_pn)
                        ef.unlink(missing_ok=True)
                        continue
                    if ef.suffix.lower() in NON_ROM_EXTS:
                        ef.unlink(missing_ok=True)
                        continue
                    rom_candidates.append(ef)
                if not rom_candidates:
                    if (stage_dir / "_cht").is_dir() and any((stage_dir / "_cht").iterdir()):
                        consumed_sources.append(item)
                        log_fn(f"[{sys_id.upper()} CHEATS] Staged .cht pack from {item.name}")
                        continue
                    if sys_id == "ps2" and (stage_dir / "_pnach").is_dir() and any((stage_dir / "_pnach").iterdir()):
                        consumed_sources.append(item)
                        log_fn(f"[PCSX2 CHEATS] Staged .pnach pack from {item.name}")
                        continue
                    errors.append(f"[{sys_id}] No valid ROM/disc files found in {item.name}")
                    continue
                m3u_cands = [rf for rf in rom_candidates if rf.suffix.lower() in M3U_EXTS and DISC_RE.search(rf.stem)]
                if meta["kind"] == "cart" and SYSTEM_CATALOG[sys_id].get("m3u") and len(m3u_cands) >= 2:
                    if stage_cb: stage_cb(f"unpacking multi-disk {item.stem}", None)
                    for rf in rom_candidates:
                        norm_rf = normalize_md_rom_extension(rf, sys_id)
                        dst_rf = stage_dir / norm_rf.name
                        shutil.copy2(norm_rf, dst_rf)
                        outputs.append(dst_rf)
                    consumed_sources.append(item)
                    log_fn(f"[MULTI-DISK ARCHIVE] Unpacked {len(m3u_cands)} disks from {item.name} for .m3u grouping")
                    continue
                work_item = rom_candidates[0]

            if meta["kind"] == "cart":
                norm_work = normalize_md_rom_extension(work_item, sys_id)
                t_chk = re.sub(r"\s{2,}", " ", DISC_RE.sub("", norm_work.stem)).strip(" -_") if DISC_RE.search(norm_work.stem) else ""
                keep_raw_m3u = bool(t_chk and t_chk in multidisc_titles and norm_work.suffix.lower() in M3U_EXTS)
                eff_fmt = "raw" if keep_raw_m3u else fmt
                if stage_cb: stage_cb(f"{"staging" if keep_raw_m3u else "compressing"} {item.stem}", None)
                dst = stage_dir / (f"{item.stem}.zip" if eff_fmt == ".zip" else norm_work.name)
                ok = convert_cart_to_zip(tools, norm_work, dst, sys_id=sys_id) if eff_fmt == ".zip" else bool(shutil.copy2(norm_work, dst))
                if ok:
                    outputs.append(dst)
                    consumed_sources.append(item)
                else:
                    errors.append(f"[{sys_id}] Failed converting {item.name}")
            elif sys_id == "jaguarcd" and fmt == ".bigpimg":
                pre = [f for f in sorted(tmp_work.rglob("*")) if f.suffix.lower() == ".bigpimg"]
                if pre:
                    for pf in pre:
                        dst = stage_dir / pf.name
                        shutil.copy2(pf, dst)
                        outputs.append(dst)
                    consumed_sources.append(item)
                    continue
                if stage_cb: stage_cb(f"BigPEmu {item.stem}", None)
                cue = next((f for f in tmp_work.rglob("*") if f.suffix.lower() in {".cue", ".cdi"}), work_item)
                dst = stage_dir / f"{item.stem}.bigpimg"
                if convert_jaguarcd_bigpimg(tools, cue, dst, tools.get("_bigpemu_keys", "{ESC},{DOWN},{DOWN},{DOWN},{ENTER},{ENTER}")):
                    outputs.append(dst)
                    consumed_sources.append(item)
                else:
                    errors.append(f"[{sys_id}] BigPEmu conversion failed for {item.name}")
            elif sys_id in {"gamecube", "wii"} and fmt == ".rvz":
                pre = [f for f in sorted(tmp_work.rglob("*")) if f.suffix.lower() == ".rvz"]
                if pre:
                    if stage_cb: stage_cb(f"verifying RVZ {item.stem}", None)
                    all_ok = True
                    for pf in pre:
                        ver = build_tool_cmd(tools, "DolphinTool", ["verify", "-i", str(pf)])
                        if subprocess.run(ver, capture_output=True, creationflags=(subprocess.CREATE_NO_WINDOW if IS_WIN else 0)).returncode != 0:
                            all_ok = False
                            break
                        dst = stage_dir / pf.name
                        shutil.copy2(pf, dst)
                        outputs.append(dst)
                    if all_ok:
                        consumed_sources.append(item)
                    else:
                        errors.append(f"[{sys_id}] pre-packaged RVZ failed verify in {item.name}")
                    continue
                wbfs_files = [f for f in sorted(tmp_work.rglob("*")) if f.suffix.lower() == ".wbfs"]
                if wbfs_files:
                    for wf in wbfs_files:
                        dst = stage_dir / wf.name
                        shutil.copy2(wf, dst)
                        outputs.append(dst)
                    consumed_sources.append(item)
                    continue
                discs = [f for f in sorted(tmp_work.rglob("*")) if f.suffix.lower() in {".iso", ".gcm", ".gcz", ".ciso"}] or [work_item]
                all_ok = True
                for disc in discs:
                    stem = item.stem if len(discs) == 1 else disc.stem
                    if stage_cb: stage_cb(f"RVZ {stem}", 0.0)
                    dst = stage_dir / f"{stem}.rvz"
                    if convert_to_rvz(tools, disc, dst, progress_cb=progress_cb):
                        outputs.append(dst)
                    else:
                        all_ok = False
                        errors.append(f"[{sys_id}] DolphinTool RVZ failed for {disc.name}")
                        break
                if all_ok:
                    consumed_sources.append(item)
            elif sys_id in {"xbox", "xbox360"} and fmt in {".xiso", ".cso", ".cci", ".god", ".zar"}:
                pre = [f for f in sorted(tmp_work.rglob("*")) if f.suffix.lower() == fmt.lower()]
                if pre and fmt != ".god":
                    for pf in pre:
                        dst = stage_dir / pf.name
                        shutil.copy2(pf, dst)
                        outputs.append(dst)
                    consumed_sources.append(item)
                    continue
                if stage_cb: stage_cb(f"XGDTool {item.stem}", None)
                iso_src = next((f for f in sorted(tmp_work.rglob("*")) if f.suffix.lower() == ".iso"), work_item)
                res_out = convert_xbox_xgd(tools, iso_src, stage_dir, fmt)
                if res_out:
                    outputs.append(res_out)
                    consumed_sources.append(item)
                else:
                    errors.append(f"[{sys_id}] XGDTool {fmt} failed for {item.name}")
            elif sys_id == "wiiu" and fmt == ".wua":
                pre = [f for f in sorted(tmp_work.rglob("*")) if f.suffix.lower() == ".wua"]
                if pre:
                    for pf in pre:
                        dst = stage_dir / pf.name
                        shutil.copy2(pf, dst)
                        outputs.append(dst)
                    consumed_sources.append(item)
                    continue
                if stage_cb: stage_cb(f"WUA {item.stem}", None)
                dst = stage_dir / f"{item.stem}.wua"
                if convert_wiiu_wua(tools, work_item.parent if work_item.is_file() else work_item, dst):
                    outputs.append(dst)
                    consumed_sources.append(item)
                else:
                    errors.append(f"[{sys_id}] zarchive .wua failed for {item.name}")
            elif sys_id == "psp" and item.is_file() and item.suffix.lower() in {".7z", ".zip", ".rar"} and not any(
                f.suffix.lower() in {".iso", ".cso", ".chd", ".pbp"} for f in tmp_work.rglob("*") if f.is_file()
            ):
                tex_ini = next((f for f in sorted(tmp_work.rglob("*")) if f.is_file() and f.name.lower() == "textures.ini"), None)
                id_dirs = [d for d in sorted(tmp_work.rglob("*")) if d.is_dir() and re.match(r"^[A-Z]{4}\d{5}", d.name.upper())]
                extra_tex = tools.get("_extra_psp.textures", "").strip()
                extra_dlc = tools.get("_extra_psp.saves_dlc", "").strip()
                if tex_ini and extra_tex:
                    tex_root = tex_ini.parent
                    gid = tex_root.name.upper() if re.match(r"^[A-Z]{4}\d{5}$", tex_root.name.upper()) else None
                    if not gid:
                        txt = tex_ini.read_text(encoding="utf-8", errors="ignore")
                        m_id = re.search(r"\b([A-Z]{4}\d{5})\b", txt)
                        gid = m_id.group(1) if m_id else None
                    if gid:
                        shutil.copytree(tex_root, pathlib.Path(extra_tex) / gid, dirs_exist_ok=True)
                        consumed_sources.append(item)
                        log_fn(f"[PSP ASSET] Staged texture pack {gid} from {item.name} -> {extra_tex}")
                        continue
                if id_dirs and extra_dlc:
                    for id_d in id_dirs:
                        ufiles = [f.name.upper() for f in id_d.rglob("*") if f.is_file()]
                        sub = "GAME" if any(fn.endswith((".EDAT", ".PBP")) for fn in ufiles) else "SAVEDATA"
                        shutil.copytree(id_d, pathlib.Path(extra_dlc) / "PSP" / sub / id_d.name.upper(), dirs_exist_ok=True)
                    consumed_sources.append(item)
                    log_fn(f"[PSP ASSET] Staged {len(id_dirs)} DLC/Save folder(s) from {item.name} -> {extra_dlc}")
                    continue
                errors.append(f"[psp] {item.name}: archive has no disc image (configure ExtraSources psp.textures / psp.saves_dlc for asset packs)")
                continue
            elif sys_id == "psp" and fmt == ".cso":
                pre = [f for f in sorted(tmp_work.rglob("*")) if f.suffix.lower() == ".cso"]
                if pre:
                    for pf in pre:
                        dst = stage_dir / pf.name
                        shutil.copy2(pf, dst)
                        outputs.append(dst)
                    consumed_sources.append(item)
                    continue
                if stage_cb: stage_cb(f"CSO {item.stem}", 0.0)
                iso_src = next((f for f in sorted(tmp_work.rglob("*")) if f.suffix.lower() == ".iso"), work_item)
                dst = stage_dir / f"{item.stem}.cso"
                if convert_to_cso(tools, iso_src, dst, progress_cb=progress_cb):
                    outputs.append(dst)
                    consumed_sources.append(item)
                else:
                    errors.append(f"[{sys_id}] maxcso failed for {item.name}")
            elif fmt == ".chd":
                pre_chds = [f for f in sorted(tmp_work.rglob("*")) if f.suffix.lower() == ".chd"]
                if pre_chds:
                    if stage_cb: stage_cb(f"verifying CHD {item.stem}", None)
                    all_ok = True
                    for pc in pre_chds:
                        ver = build_tool_cmd(tools, "chdman", ["verify", "-i", str(pc)])
                        if subprocess.run(ver, capture_output=True, creationflags=(subprocess.CREATE_NO_WINDOW if IS_WIN else 0)).returncode != 0:
                            all_ok = False
                            break
                        dst_pc = stage_dir / pc.name
                        shutil.copy2(pc, dst_pc)
                        outputs.append(dst_pc)
                    if all_ok:
                        consumed_sources.append(item)
                    else:
                        errors.append(f"[{sys_id}] pre-packaged CHD failed verify in {item.name}")
                    continue
                descriptors = [f for f in sorted(tmp_work.rglob("*")) if f.suffix.lower() in {".cue", ".gdi", ".iso", ".ccd"}]
                if not descriptors:
                    bin_files = [f for f in sorted(tmp_work.rglob("*")) if f.suffix.lower() in {".bin", ".img"}]
                    if bin_files:
                        for bf in bin_files:
                            auto_cue = bf.with_suffix(".cue")
                            auto_cue.write_text(f'FILE "{bf.name}" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n', encoding="utf-8")
                            descriptors.append(auto_cue)
                    else:
                        descriptors = [work_item]
                all_ok = True
                for desc in descriptors:
                    stem = item.stem if len(descriptors) == 1 else desc.stem
                    if stage_cb: stage_cb(f"CHD {stem}", 0.0)
                    dst = stage_dir / f"{stem}.chd"
                    if convert_to_chd(tools, desc, dst, dvd=(sys_id in {"ps2", "psp"}), progress_cb=progress_cb, log_fn=log_fn):
                        outputs.append(dst)
                    else:
                        all_ok = False
                        errors.append(f"[{sys_id}] chdman failed for {desc.name}")
                        break
                if all_ok:
                    consumed_sources.append(item)
            else:
                dst = stage_dir / work_item.name
                shutil.copy2(work_item, dst)
                outputs.append(dst)
                consumed_sources.append(item)
        except Exception as exc:
            errors.append(f"[{sys_id}] {item.name}: {exc}")
        finally:
            shutil.rmtree(tmp_work, ignore_errors=True)

    return outputs, consumed_sources, errors

def run_parallel_conversions(tasks: list[tuple[str, str, str]], cfg_mgr: ConfigManager, stage_root: pathlib.Path, log_fn, status_cb=None) -> tuple[dict, set[pathlib.Path], list[str]]:
    max_workers = max(1, min(3, int(cfg_mgr.cfg["General"].get("concurrency", "2") or 2)))
    max_discs = 1 if max_workers <= 2 else 2
    tools = dict(cfg_mgr.cfg["Tools"]); tools["_bigpemu_keys"] = cfg_mgr.cfg["General"].get("bigpemu_keys", "{ESC},{DOWN},{DOWN},{DOWN},{ENTER},{ENTER}"); tools.update({f"_extra_{k}": v for k, v in cfg_mgr.cfg["ExtraSources"].items()})

    pending = list(tasks)
    active = []
    results: dict[tuple[str, str], list[pathlib.Path]] = {}
    all_consumed: set[pathlib.Path] = set()
    all_errors: list[str] = []
    total_jobs = max(1, len(tasks))
    completed_jobs = 0
    sub_pcts: dict[str, float] = {}
    sub_stages: dict[str, str] = {}
    lock = threading.Lock()

    def emit_status():
        if not status_cb:
            return
        with lock:
            frac = sum(v / 100.0 for v in sub_pcts.values())
            overall = ((completed_jobs + frac) / total_jobs) * 100.0
            labels = []
            for _, tk_k, sid in active:
                k = f"{tk_k}:{sid}"
                st = sub_stages.get(k, "queued")
                if k in sub_pcts:
                    labels.append(f"{sid} [{st} {sub_pcts[k]:.1f}%]")
                else:
                    labels.append(f"{sid} [{st}]")
            txt = f"Active ({completed_jobs}/{total_jobs} completed):\n" + "\n".join(f"  Ã¢â‚¬Â¢ {lbl}" for lbl in labels) if labels else f"Converted {completed_jobs}/{total_jobs}"
        status_cb(overall, txt)

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        while pending or active:
            done_now = [a for a in active if a[0].done()]
            for fut, t_key, sys_id in done_now:
                active.remove((fut, t_key, sys_id))
                with lock:
                    sub_pcts.pop(f"{t_key}:{sys_id}", None)
                    sub_stages.pop(f"{t_key}:{sys_id}", None)
                    completed_jobs += 1
                outs, consumed, errs = fut.result()
                results[(t_key, sys_id)] = outs
                all_consumed.update(consumed)
                all_errors.extend(errs)
                log_fn(f"[CONVERT DONE] {t_key.upper()} -> {sys_id}: {len(outs)} ready, {len(errs)} error(s)")
                emit_status()

            while len(active) < max_workers and pending:
                active_discs = sum(1 for _, _, s in active if SYSTEM_CATALOG[s]["kind"] == "disc")
                pick_idx = None
                for idx, (t_key, sys_id, fmt) in enumerate(pending):
                    if SYSTEM_CATALOG[sys_id]["kind"] == "disc" and active_discs >= max_discs:
                        continue
                    pick_idx = idx
                    break
                if pick_idx is None:
                    break
                t_key, sys_id, fmt = pending.pop(pick_idx)
                src_dir = pathlib.Path(cfg_mgr.cfg["Sources"].get(sys_id, ""))
                st_dir = stage_root / t_key / sys_id
                st_dir.mkdir(parents=True, exist_ok=True)
                log_fn(f"[CONVERT START] {t_key.upper()} -> {sys_id} ({fmt})")
                jk = f"{t_key}:{sys_id}"
                sub_stages[jk] = "starting"
                def make_cbs(k):
                    def _pct_cb(val):
                        with lock:
                            sub_pcts[k] = max(0.0, min(100.0, val))
                        emit_status()
                    def _stg_cb(stg, val=None):
                        with lock:
                            sub_stages[k] = stg
                            if val is not None:
                                sub_pcts[k] = max(0.0, min(100.0, val))
                        emit_status()
                    return _pct_cb, _stg_cb
                pcb, scb = make_cbs(jk)
                fut = pool.submit(convert_system_for_target, sys_id, fmt, src_dir, st_dir, tools, log_fn, pcb, scb)
                active.append((fut, t_key, sys_id))
                emit_status()

            time.sleep(0.25)

    return results, all_consumed, all_errors

GITHUB_REPO = "studmanjack/RomSyncStudio"
BUILD_COMMIT = ""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox

LANG_CHOICES = [["en", "English"], ["es", "Espa\u00f1ol"], ["fr", "Fran\u00e7ais"], ["de", "Deutsch"], ["pt", "Portugu\u00eas (pt-BR)"], ["ja", "\u65e5\u672c\u8a9e"], ["uk", "\u0423\u043a\u0440\u0430\u0457\u043d\u0441\u044c\u043a\u0430"], ["zh", "\u7b80\u4f53\u4e2d\u6587"]]
UI_STRINGS = {
  "en": {
    "tab_run": "Run & Sync",
    "tab_sources": "1. Sources & Systems",
    "tab_dests": "2. Destinations & Formats",
    "tab_tools": "3. Converters",
    "tab_bios": "BIOS & Library Sync",
    "tab_about": "About",
    "grp_targets": "Target Destinations & Parallel Workers",
    "lbl_workers": "Parallel Conversions:",
    "lbl_docs": "Readmes & Docs:",
    "chk_r3c_mode": "R3C Companion Mode",
    "grp_systems": "Systems to Process in This Run",
    "btn_start": "Start Processing & Sync",
    "rem_pbp": "Reminder: PlayStation 1 .pbp EBOOTs belong in 'psx', not 'psp' when emulating.",
    "tip_disc": "Tip: Store CD/DVD systems in their root ROM directory rather than a NEW subfolder to avoid slow multi-GB moves.",
    "btn_save_src": "Save Sources & Systems",
    "btn_auto_src": "Auto-Detect from Base Folder",
    "btn_ref_layout": "Load Reference Layout",
    "btn_browse": "Browse",
    "btn_auto": "Auto",
    "lbl_preset": "Preset:",
    "lbl_mode": "Mode:",
    "lbl_medium": "Medium:",
    "lbl_base_roms": "Base ROMs Path:",
    "lbl_bios_path": "BIOS Path:",
    "lbl_ssh": "SSH Host / User / Port / Key:",
    "btn_save_dest": "Save Destination Settings",
    "btn_auto_dest": "Auto-Detect Target",
    "note_pbp": "Note: PS1 .pbp EBOOTs must go in 'psx', not 'psp' when emulating.",
    "lbl_folder": "Folder:",
    "note_wine": "Linux/macOS Note: Windows-only tools (BigPEmu, XGDTool .exe) run via Wine/CrossOver if configured, or are disabled.",
    "lbl_bp_keys": "BigPEmu Menu Keys (comma-separated):",
    "btn_save_tools": "Save Converter Paths",
    "btn_rescan_tools": "Rescan Tools",
    "grp_bios": "BIOS Verification",
    "lbl_dest": "Destination:",
    "lbl_bios_json": "Optional bios_status.json:",
    "btn_bios_audit": "Run BIOS Audit",
    "grp_lib_sync": "Full Library Sync (Compare All Base Source ROM Folders -> Destination)",
    "lbl_target_dest": "Target Destination:",
    "chk_del_old": "Remove older superseded versions at destination",
    "btn_lib_scan": "Scan & Sync Missing ROMs",
    "grp_ez": "EZ-Flash Omega Cheat Converter & Renamer (.cht -> SD Card CHEAT/)",
    "lbl_src_cht": "Source .cht File:",
    "lbl_match_gba": "Matching .gba ROM:",
    "lbl_ez_sd": "EZ-Flash SD Root:",
    "btn_ez_conv": "Convert & Install Cheat",
    "grp_ps2_cht": "PCSX2 Cheat Merger, Renamer & Installer (.pnach -> cheats/ps2/)",
    "lbl_cht_src": "Cheat Folder/File:",
    "btn_folder": "Folder",
    "btn_file": "File",
    "lbl_tgt_fmt": "Target & Format:",
    "chk_ws": "Include Widescreen/No-Interlace",
    "btn_ps2_inst": "Rename, Merge & Install",
    "grp_dat": "No-Intro / Redump DAT Audit, CHD Decompress & Auto-Rename",
    "lbl_dat_xml": "DAT XML File:",
    "btn_browse_dat": "Browse DAT",
    "lbl_rom_chd": "ROM/CHD Folder/File:",
    "chk_keep_decomp": "Keep Decompressed CHD (.cue/.bin or .iso)",
    "chk_dry_run": "Dry Run (Preview Only)",
    "btn_dat_run": "Verify & Rename via DAT",
    "grp_updates": "Application Updates (GitHub Releases)",
    "chk_auto_upd": "Automatically check for updates on startup",
    "btn_chk_upd": "Check for Updates Now",
    "btn_export_py": "Export Source Code (.py)",
    "grp_lang": "Interface Language",
    "lbl_lang": "Language:",
    "msg_lang_title": "Language Updated",
    "msg_lang_body": "Language preference saved. Restart RomSyncStudio now to apply the new language?",
    "btn_user_guide": "Open User Guide"
  },
  "es": {
    "tab_run": "Ejecutar y Sincronizar",
    "tab_sources": "1. Or\u00edgenes y Sistemas",
    "tab_dests": "2. Destinos y Formatos",
    "tab_tools": "3. Conversores",
    "tab_bios": "BIOS y Sincronizaci\u00f3n",
    "tab_about": "Acerca de",
    "grp_targets": "Destinos y Trabajadores en Paralelo",
    "lbl_workers": "Conversiones en paralelo:",
    "lbl_docs": "L\u00e9ame y Docs:",
    "chk_r3c_mode": "Modo Compa\u00f1ero R3C",
    "grp_systems": "Sistemas a procesar en esta ejecuci\u00f3n",
    "btn_start": "Iniciar Procesamiento y Sincronizaci\u00f3n",
    "rem_pbp": "Recordatorio: Los EBOOT .pbp de PS1 van en 'psx', no en 'psp'.",
    "tip_disc": "Consejo: Guarda los sistemas CD/DVD en su carpeta ra\u00edz en lugar de NEW para evitar movimientos lentos de varios GB.",
    "btn_save_src": "Guardar Or\u00edgenes y Sistemas",
    "btn_auto_src": "Autodetectar desde Carpeta Base",
    "btn_ref_layout": "Cargar Dise\u00f1o de Referencia",
    "btn_browse": "Examinar",
    "btn_auto": "Auto",
    "lbl_preset": "Preajuste:",
    "lbl_mode": "Modo:",
    "lbl_medium": "Medio:",
    "lbl_base_roms": "Ruta Base de ROMs:",
    "lbl_bios_path": "Ruta de BIOS:",
    "lbl_ssh": "Host SSH / Usuario / Puerto / Clave:",
    "btn_save_dest": "Guardar Ajustes de Destino",
    "btn_auto_dest": "Autodetectar Destino",
    "note_pbp": "Nota: Los EBOOT .pbp de PS1 deben ir en 'psx', no en 'psp'.",
    "lbl_folder": "Carpeta:",
    "note_wine": "Nota Linux/macOS: Las herramientas de Windows (BigPEmu, XGDTool .exe) usan Wine/CrossOver si est\u00e1n configuradas.",
    "lbl_bp_keys": "Teclas de men\u00fa BigPEmu (separadas por comas):",
    "btn_save_tools": "Guardar Rutas de Conversores",
    "btn_rescan_tools": "Volver a buscar herramientas",
    "grp_bios": "Verificaci\u00f3n de BIOS",
    "lbl_dest": "Destino:",
    "lbl_bios_json": "bios_status.json opcional:",
    "btn_bios_audit": "Ejecutar Auditor\u00eda BIOS",
    "grp_lib_sync": "Sincronizaci\u00f3n Completa (Carpetas Base -> Destino)",
    "lbl_target_dest": "Destino objetivo:",
    "chk_del_old": "Eliminar versiones antiguas reemplazadas en el destino",
    "btn_lib_scan": "Escanear y Sincronizar ROMs Faltantes",
    "grp_ez": "Conversor y Renombrador de Trucos EZ-Flash Omega (.cht -> CHEAT/)",
    "lbl_src_cht": "Archivo .cht origen:",
    "lbl_match_gba": "ROM .gba coincidente:",
    "lbl_ez_sd": "Ra\u00edz SD EZ-Flash:",
    "btn_ez_conv": "Convertir e Instalar Truco",
    "grp_ps2_cht": "Combinador y Renombrador de Trucos PCSX2 (.pnach -> cheats/ps2/)",
    "lbl_cht_src": "Carpeta/Archivo trucos:",
    "btn_folder": "Carpeta",
    "btn_file": "Archivo",
    "lbl_tgt_fmt": "Destino y Formato:",
    "chk_ws": "Incluir Panor\u00e1mico/Sin Entrelazado",
    "btn_ps2_inst": "Renombrar, Combinar e Instalar",
    "grp_dat": "Auditor\u00eda DAT No-Intro / Redump, Descomprimir CHD y Renombrar",
    "lbl_dat_xml": "Archivo DAT XML:",
    "btn_browse_dat": "Examinar DAT",
    "lbl_rom_chd": "Carpeta/Archivo ROM/CHD:",
    "chk_keep_decomp": "Conservar CHD descomprimido (.cue/.bin o .iso)",
    "chk_dry_run": "Simulacro (Solo vista previa)",
    "btn_dat_run": "Verificar y Renombrar v\u00eda DAT",
    "grp_updates": "Actualizaciones de la Aplicaci\u00f3n (GitHub Releases)",
    "chk_auto_upd": "Buscar actualizaciones autom\u00e1ticamente al iniciar",
    "btn_chk_upd": "Buscar actualizaciones ahora",
    "btn_export_py": "Exportar c\u00f3digo fuente (.py)",
    "grp_lang": "Idioma de la interfaz",
    "lbl_lang": "Idioma:",
    "msg_lang_title": "Idioma actualizado",
    "msg_lang_body": "Preferencia de idioma guardada. \u00bfReiniciar RomSyncStudio ahora para aplicar el nuevo idioma?",
    "btn_user_guide": "Abrir Gu\u00eda de Usuario"
  },
  "fr": {
    "tab_run": "Ex\u00e9cuter & Sync",
    "tab_sources": "1. Sources & Syst\u00e8mes",
    "tab_dests": "2. Destinations & Formats",
    "tab_tools": "3. Convertisseurs",
    "tab_bios": "BIOS & Sync Biblioth\u00e8que",
    "tab_about": "\u00c0 propos",
    "grp_targets": "Destinations Cibles & Processus Parall\u00e8les",
    "lbl_workers": "Conversions parall\u00e8les :",
    "lbl_docs": "Lisez-moi & Docs :",
    "chk_r3c_mode": "Mode Compagnon R3C",
    "grp_systems": "Syst\u00e8mes \u00e0 traiter lors de cette ex\u00e9cution",
    "btn_start": "Lancer le traitement et la synchro",
    "rem_pbp": "Rappel : Les EBOOT PS1 .pbp vont dans 'psx', pas dans 'psp'.",
    "tip_disc": "Astuce : Placez les syst\u00e8mes CD/DVD dans leur dossier racine plut\u00f4t que NEW pour \u00e9viter de lents transferts de plusieurs Go.",
    "btn_save_src": "Enregistrer Sources & Syst\u00e8mes",
    "btn_auto_src": "D\u00e9tection auto depuis dossier base",
    "btn_ref_layout": "Charger structure de r\u00e9f\u00e9rence",
    "btn_browse": "Parcourir",
    "btn_auto": "Auto",
    "lbl_preset": "Pr\u00e9r\u00e9glage :",
    "lbl_mode": "Mode :",
    "lbl_medium": "Support :",
    "lbl_base_roms": "Chemin ROMs de base :",
    "lbl_bios_path": "Chemin BIOS :",
    "lbl_ssh": "H\u00f4te SSH / Utilisateur / Port / Cl\u00e9 :",
    "btn_save_dest": "Enregistrer les destinations",
    "btn_auto_dest": "D\u00e9tection auto cible",
    "note_pbp": "Note : Les EBOOT PS1 .pbp doivent aller dans 'psx', pas dans 'psp'.",
    "lbl_folder": "Dossier :",
    "note_wine": "Note Linux/macOS : Les outils Windows (BigPEmu, XGDTool .exe) utilisent Wine/CrossOver si configur\u00e9s.",
    "lbl_bp_keys": "Touches menu BigPEmu (s\u00e9par\u00e9es par virgules) :",
    "btn_save_tools": "Enregistrer les chemins",
    "btn_rescan_tools": "Rechercher les outils",
    "grp_bios": "V\u00e9rification des BIOS",
    "lbl_dest": "Destination :",
    "lbl_bios_json": "bios_status.json optionnel :",
    "btn_bios_audit": "Lancer l'audit BIOS",
    "grp_lib_sync": "Synchro Biblioth\u00e8que Compl\u00e8te (Dossiers Base -> Destination)",
    "lbl_target_dest": "Destination cible :",
    "chk_del_old": "Supprimer les anciennes versions remplac\u00e9es sur la cible",
    "btn_lib_scan": "Analyser & Sync ROMs manquantes",
    "grp_ez": "Convertisseur de Codes EZ-Flash Omega (.cht -> CHEAT/)",
    "lbl_src_cht": "Fichier .cht source :",
    "lbl_match_gba": "ROM .gba associ\u00e9e :",
    "lbl_ez_sd": "Racine SD EZ-Flash :",
    "btn_ez_conv": "Convertir & Installer",
    "grp_ps2_cht": "Fusion & Renommage Codes PCSX2 (.pnach -> cheats/ps2/)",
    "lbl_cht_src": "Dossier/Fichier codes :",
    "btn_folder": "Dossier",
    "btn_file": "Fichier",
    "lbl_tgt_fmt": "Cible & Format :",
    "chk_ws": "Inclure \u00c9cran Large/D\u00e9sentrelacement",
    "btn_ps2_inst": "Renommer, Fusionner & Installer",
    "grp_dat": "Audit DAT No-Intro / Redump, D\u00e9compression CHD & Renommage",
    "lbl_dat_xml": "Fichier DAT XML :",
    "btn_browse_dat": "Parcourir DAT",
    "lbl_rom_chd": "Dossier/Fichier ROM/CHD :",
    "chk_keep_decomp": "Conserver le CHD d\u00e9compress\u00e9 (.cue/.bin ou .iso)",
    "chk_dry_run": "Simulation (Aper\u00e7u uniquement)",
    "btn_dat_run": "V\u00e9rifier & Renommer via DAT",
    "grp_updates": "Mises \u00e0 jour de l'application (GitHub Releases)",
    "chk_auto_upd": "V\u00e9rifier automatiquement les mises \u00e0 jour au d\u00e9marrage",
    "btn_chk_upd": "V\u00e9rifier maintenant",
    "btn_export_py": "Exporter le code source (.py)",
    "grp_lang": "Langue de l'interface",
    "lbl_lang": "Langue :",
    "msg_lang_title": "Langue mise \u00e0 jour",
    "msg_lang_body": "Langue enregistr\u00e9e. Red\u00e9marrer RomSyncStudio maintenant pour appliquer la nouvelle langue ?",
    "btn_user_guide": "Ouvrir le Guide d'Utilisation"
  },
  "de": {
    "tab_run": "Start & Sync",
    "tab_sources": "1. Quellen & Systeme",
    "tab_dests": "2. Ziele & Formate",
    "tab_tools": "3. Konverter",
    "tab_bios": "BIOS & Bibliothek-Sync",
    "tab_about": "\u00dcber",
    "grp_targets": "Zielger\u00e4te & Parallele Worker",
    "lbl_workers": "Parallele Konvertierungen:",
    "lbl_docs": "Readmes & Docs:",
    "chk_r3c_mode": "R3C-Begleitmodus",
    "grp_systems": "Systeme f\u00fcr diesen Durchlauf",
    "btn_start": "Verarbeitung & Sync starten",
    "rem_pbp": "Hinweis: PS1 .pbp-EBOOTs geh\u00f6ren in 'psx', nicht in 'psp'.",
    "tip_disc": "Tipp: CD/DVD-Systeme im Stammordner statt in NEW speichern, um langsame Multi-GB-Verschiebungen zu vermeiden.",
    "btn_save_src": "Quellen & Systeme speichern",
    "btn_auto_src": "Aus Basisordner erkennen",
    "btn_ref_layout": "Referenzlayout laden",
    "btn_browse": "Durchsuchen",
    "btn_auto": "Auto",
    "lbl_preset": "Vorlage:",
    "lbl_mode": "Modus:",
    "lbl_medium": "Medium:",
    "lbl_base_roms": "Basis-ROM-Pfad:",
    "lbl_bios_path": "BIOS-Pfad:",
    "lbl_ssh": "SSH-Host / Benutzer / Port / Schl\u00fcssel:",
    "btn_save_dest": "Zieleinstellungen speichern",
    "btn_auto_dest": "Ziel automatisch erkennen",
    "note_pbp": "Hinweis: PS1 .pbp-EBOOTs m\u00fcssen in 'psx', nicht in 'psp'.",
    "lbl_folder": "Ordner:",
    "note_wine": "Linux/macOS-Hinweis: Windows-Tools (BigPEmu, XGDTool .exe) laufen \u00fcber Wine/CrossOver, falls eingerichtet.",
    "lbl_bp_keys": "BigPEmu-Men\u00fctasten (kommagetrennt):",
    "btn_save_tools": "Konverterpfade speichern",
    "btn_rescan_tools": "Tools neu scannen",
    "grp_bios": "BIOS-\u00dcberpr\u00fcfung",
    "lbl_dest": "Ziel:",
    "lbl_bios_json": "Optionale bios_status.json:",
    "btn_bios_audit": "BIOS-Pr\u00fcfung starten",
    "grp_lib_sync": "Vollst\u00e4ndiger Bibliotheks-Sync (Basisordner -> Ziel)",
    "lbl_target_dest": "Zielger\u00e4t:",
    "chk_del_old": "\u00c4ltere ersetzte Versionen auf dem Ziel entfernen",
    "btn_lib_scan": "Fehlende ROMs scannen & syncen",
    "grp_ez": "EZ-Flash Omega Cheat-Konverter (.cht -> SD CHEAT/)",
    "lbl_src_cht": "Quell-.cht-Datei:",
    "lbl_match_gba": "Passende .gba-ROM:",
    "lbl_ez_sd": "EZ-Flash SD-Stamm:",
    "btn_ez_conv": "Konvertieren & Installieren",
    "grp_ps2_cht": "PCSX2 Cheat-Merger & Installer (.pnach -> cheats/ps2/)",
    "lbl_cht_src": "Cheat-Ordner/Datei:",
    "btn_folder": "Ordner",
    "btn_file": "Datei",
    "lbl_tgt_fmt": "Ziel & Format:",
    "chk_ws": "Widescreen/No-Interlace einschlie\u00dfen",
    "btn_ps2_inst": "Umbenennen, Zusammenf\u00fchren & Installieren",
    "grp_dat": "No-Intro / Redump DAT-Audit, CHD-Entpacken & Umbenennen",
    "lbl_dat_xml": "DAT-XML-Datei:",
    "btn_browse_dat": "DAT w\u00e4hlen",
    "lbl_rom_chd": "ROM/CHD-Ordner/Datei:",
    "chk_keep_decomp": "Entpackte CHD behalten (.cue/.bin oder .iso)",
    "chk_dry_run": "Testlauf (Nur Vorschau)",
    "btn_dat_run": "\u00dcber DAT pr\u00fcfen & umbenennen",
    "grp_updates": "Programm-Updates (GitHub Releases)",
    "chk_auto_upd": "Beim Start automatisch nach Updates suchen",
    "btn_chk_upd": "Jetzt nach Updates suchen",
    "btn_export_py": "Quellcode exportieren (.py)",
    "grp_lang": "Oberfl\u00e4chensprache",
    "lbl_lang": "Sprache:",
    "msg_lang_title": "Sprache aktualisiert",
    "msg_lang_body": "Spracheinstellung gespeichert. RomSyncStudio jetzt neu starten, um die Sprache anzuwenden?",
    "btn_user_guide": "Benutzerhandbuch \u00f6ffnen"
  },
  "pt": {
    "tab_run": "Executar e Sincronizar",
    "tab_sources": "1. Origens e Sistemas",
    "tab_dests": "2. Destinos e Formatos",
    "tab_tools": "3. Conversores",
    "tab_bios": "BIOS e Sincroniza\u00e7\u00e3o",
    "tab_about": "Sobre",
    "grp_targets": "Destinos e Tarefas Paralelas",
    "lbl_workers": "Convers\u00f5es paralelas:",
    "lbl_docs": "Leiame e Docs:",
    "chk_r3c_mode": "Modo Complementar R3C",
    "grp_systems": "Sistemas para processar nesta execu\u00e7\u00e3o",
    "btn_start": "Iniciar Processamento e Sincroniza\u00e7\u00e3o",
    "rem_pbp": "Lembrete: EBOOTs .pbp de PS1 pertencem a 'psx', n\u00e3o 'psp'.",
    "tip_disc": "Dica: Armazene sistemas CD/DVD na pasta raiz em vez de NEW para evitar movimenta\u00e7\u00f5es lentas de v\u00e1rios GB.",
    "btn_save_src": "Salvar Origens e Sistemas",
    "btn_auto_src": "Detectar da Pasta Base",
    "btn_ref_layout": "Carregar Layout de Refer\u00eancia",
    "btn_browse": "Procurar",
    "btn_auto": "Auto",
    "lbl_preset": "Predefini\u00e7\u00e3o:",
    "lbl_mode": "Modo:",
    "lbl_medium": "M\u00eddia:",
    "lbl_base_roms": "Caminho Base de ROMs:",
    "lbl_bios_path": "Caminho da BIOS:",
    "lbl_ssh": "Host SSH / Usu\u00e1rio / Porta / Chave:",
    "btn_save_dest": "Salvar Configura\u00e7\u00f5es de Destino",
    "btn_auto_dest": "Detectar Destino",
    "note_pbp": "Nota: EBOOTs .pbp de PS1 devem ir para 'psx', n\u00e3o 'psp'.",
    "lbl_folder": "Pasta:",
    "note_wine": "Nota Linux/macOS: Ferramentas Windows (BigPEmu, XGDTool .exe) usam Wine/CrossOver se configuradas.",
    "lbl_bp_keys": "Teclas de menu BigPEmu (separadas por v\u00edrgula):",
    "btn_save_tools": "Salvar Caminhos dos Conversores",
    "btn_rescan_tools": "Reescanear Ferramentas",
    "grp_bios": "Verifica\u00e7\u00e3o de BIOS",
    "lbl_dest": "Destino:",
    "lbl_bios_json": "bios_status.json opcional:",
    "btn_bios_audit": "Executar Auditoria de BIOS",
    "grp_lib_sync": "Sincroniza\u00e7\u00e3o Completa (Pastas Base -> Destino)",
    "lbl_target_dest": "Destino alvo:",
    "chk_del_old": "Remover vers\u00f5es antigas substitu\u00eddas no destino",
    "btn_lib_scan": "Escanear e Sincronizar ROMs Faltantes",
    "grp_ez": "Conversor de Cheats EZ-Flash Omega (.cht -> SD CHEAT/)",
    "lbl_src_cht": "Arquivo .cht de origem:",
    "lbl_match_gba": "ROM .gba correspondente:",
    "lbl_ez_sd": "Raiz SD EZ-Flash:",
    "btn_ez_conv": "Converter e Instalar Cheat",
    "grp_ps2_cht": "Mesclador e Renomeador de Cheats PCSX2 (.pnach -> cheats/ps2/)",
    "lbl_cht_src": "Pasta/Arquivo de cheats:",
    "btn_folder": "Pasta",
    "btn_file": "Arquivo",
    "lbl_tgt_fmt": "Destino e Formato:",
    "chk_ws": "Incluir Widescreen/No-Interlace",
    "btn_ps2_inst": "Renomear, Mesclar e Instalar",
    "grp_dat": "Auditoria DAT No-Intro / Redump, Descompactar CHD e Renomear",
    "lbl_dat_xml": "Arquivo DAT XML:",
    "btn_browse_dat": "Procurar DAT",
    "lbl_rom_chd": "Pasta/Arquivo ROM/CHD:",
    "chk_keep_decomp": "Manter CHD descompactado (.cue/.bin ou .iso)",
    "chk_dry_run": "Simula\u00e7\u00e3o (Apenas pr\u00e9via)",
    "btn_dat_run": "Verificar e Renomear via DAT",
    "grp_updates": "Atualiza\u00e7\u00f5es do Aplicativo (GitHub Releases)",
    "chk_auto_upd": "Verificar atualiza\u00e7\u00f5es automaticamente ao iniciar",
    "btn_chk_upd": "Verificar atualiza\u00e7\u00f5es agora",
    "btn_export_py": "Exportar c\u00f3digo-fonte (.py)",
    "grp_lang": "Idioma da interface",
    "lbl_lang": "Idioma:",
    "msg_lang_title": "Idioma atualizado",
    "msg_lang_body": "Prefer\u00eancia de idioma salva. Reiniciar o RomSyncStudio agora para aplicar o novo idioma?",
    "btn_user_guide": "Abrir Guia do Usu\u00e1rio"
  },
  "ja": {
    "tab_run": "\u5b9f\u884c\u3068\u540c\u671f",
    "tab_sources": "1. \u30bd\u30fc\u30b9\u3068\u30b7\u30b9\u30c6\u30e0",
    "tab_dests": "2. \u51fa\u529b\u5148\u3068\u5f62\u5f0f",
    "tab_tools": "3. \u5909\u63db\u30c4\u30fc\u30eb",
    "tab_bios": "BIOS\u3068\u30e9\u30a4\u30d6\u30e9\u30ea\u540c\u671f",
    "tab_about": "\u60c5\u5831",
    "grp_targets": "\u51fa\u529b\u5148\u3068\u4e26\u5217\u30ef\u30fc\u30ab\u30fc\u6570",
    "lbl_workers": "\u4e26\u5217\u5909\u63db\u6570:",
    "lbl_docs": "Readme\u3068\u30c9\u30ad\u30e5\u30e1\u30f3\u30c8:",
    "chk_r3c_mode": "R3C\u9023\u643a\u30e2\u30fc\u30c9",
    "grp_systems": "\u4eca\u56de\u51e6\u7406\u3059\u308b\u30b7\u30b9\u30c6\u30e0",
    "btn_start": "\u5909\u63db\u3068\u540c\u671f\u3092\u958b\u59cb",
    "rem_pbp": "\u6ce8\u610f: PS1\u306e.pbp EBOOT\u306f'psp'\u3067\u306f\u306a\u304f'psx'\u30d5\u30a9\u30eb\u30c0\u306b\u914d\u7f6e\u3057\u3066\u304f\u3060\u3055\u3044\u3002",
    "tip_disc": "\u30d2\u30f3\u30c8: CD/DVD\u30b7\u30b9\u30c6\u30e0\u306fNEW\u30b5\u30d6\u30d5\u30a9\u30eb\u30c0\u3067\u306f\u306a\u304f\u30eb\u30fc\u30c8ROM\u30d5\u30a9\u30eb\u30c0\u306b\u7f6e\u304f\u3068\u5927\u5bb9\u91cf\u79fb\u52d5\u3092\u9632\u3052\u307e\u3059\u3002",
    "btn_save_src": "\u30bd\u30fc\u30b9\u3068\u30b7\u30b9\u30c6\u30e0\u3092\u4fdd\u5b58",
    "btn_auto_src": "\u30d9\u30fc\u30b9\u30d5\u30a9\u30eb\u30c0\u304b\u3089\u81ea\u52d5\u691c\u51fa",
    "btn_ref_layout": "\u53c2\u7167\u30ec\u30a4\u30a2\u30a6\u30c8\u3092\u8aad\u8fbc",
    "btn_browse": "\u53c2\u7167",
    "btn_auto": "\u81ea\u52d5",
    "lbl_preset": "\u30d7\u30ea\u30bb\u30c3\u30c8:",
    "lbl_mode": "\u30e2\u30fc\u30c9:",
    "lbl_medium": "\u30e1\u30c7\u30a3\u30a2:",
    "lbl_base_roms": "\u30d9\u30fc\u30b9ROM\u30d1\u30b9:",
    "lbl_bios_path": "BIOS\u30d1\u30b9:",
    "lbl_ssh": "SSH\u30db\u30b9\u30c8 / \u30e6\u30fc\u30b6\u30fc / \u30dd\u30fc\u30c8 / \u9375:",
    "btn_save_dest": "\u51fa\u529b\u5148\u8a2d\u5b9a\u3092\u4fdd\u5b58",
    "btn_auto_dest": "\u51fa\u529b\u5148\u3092\u81ea\u52d5\u691c\u51fa",
    "note_pbp": "\u6ce8\u8a18: PS1\u306e.pbp EBOOT\u306f'psp'\u3067\u306f\u306a\u304f'psx'\u306b\u5165\u308c\u3066\u304f\u3060\u3055\u3044\u3002",
    "lbl_folder": "\u30d5\u30a9\u30eb\u30c0:",
    "note_wine": "Linux/macOS\u6ce8\u8a18: Windows\u5c02\u7528\u30c4\u30fc\u30eb(BigPEmu, XGDTool .exe)\u306fWine/CrossOver\u8a2d\u5b9a\u6642\u306b\u52d5\u4f5c\u3057\u307e\u3059\u3002",
    "lbl_bp_keys": "BigPEmu\u30e1\u30cb\u30e5\u30fc\u30ad\u30fc (\u30ab\u30f3\u30de\u533a\u5207\u308a):",
    "btn_save_tools": "\u30c4\u30fc\u30eb\u30d1\u30b9\u3092\u4fdd\u5b58",
    "btn_rescan_tools": "\u30c4\u30fc\u30eb\u3092\u518d\u30b9\u30ad\u30e3\u30f3",
    "grp_bios": "BIOS\u691c\u8a3c",
    "lbl_dest": "\u51fa\u529b\u5148:",
    "lbl_bios_json": "\u4efb\u610f\u306ebios_status.json:",
    "btn_bios_audit": "BIOS\u76e3\u67fb\u3092\u5b9f\u884c",
    "grp_lib_sync": "\u30d5\u30eb\u30e9\u30a4\u30d6\u30e9\u30ea\u540c\u671f (\u30d9\u30fc\u30b9ROM\u30d5\u30a9\u30eb\u30c0 -> \u51fa\u529b\u5148)",
    "lbl_target_dest": "\u540c\u671f\u5148:",
    "chk_del_old": "\u51fa\u529b\u5148\u306e\u53e4\u3044\u30d0\u30fc\u30b8\u30e7\u30f3\u3092\u524a\u9664\u3059\u308b",
    "btn_lib_scan": "\u4e0d\u8db3ROM\u3092\u30b9\u30ad\u30e3\u30f3\u3057\u3066\u540c\u671f",
    "grp_ez": "EZ-Flash Omega \u30c1\u30fc\u30c8\u5909\u63db\u30fb\u30ea\u30cd\u30fc\u30e0 (.cht -> SD CHEAT/)",
    "lbl_src_cht": "\u5909\u63db\u5143 .cht \u30d5\u30a1\u30a4\u30eb:",
    "lbl_match_gba": "\u5bfe\u5fdc\u3059\u308b .gba ROM:",
    "lbl_ez_sd": "EZ-Flash SD \u30eb\u30fc\u30c8:",
    "btn_ez_conv": "\u30c1\u30fc\u30c8\u3092\u5909\u63db\u3057\u3066\u5c0e\u5165",
    "grp_ps2_cht": "PCSX2 \u30c1\u30fc\u30c8\u7d71\u5408\u30fb\u30ea\u30cd\u30fc\u30e0\u30fb\u5c0e\u5165 (.pnach -> cheats/ps2/)",
    "lbl_cht_src": "\u30c1\u30fc\u30c8\u30d5\u30a9\u30eb\u30c0/\u30d5\u30a1\u30a4\u30eb:",
    "btn_folder": "\u30d5\u30a9\u30eb\u30c0",
    "btn_file": "\u30d5\u30a1\u30a4\u30eb",
    "lbl_tgt_fmt": "\u51fa\u529b\u5148\u3068\u5f62\u5f0f:",
    "chk_ws": "\u30ef\u30a4\u30c9\u30b9\u30af\u30ea\u30fc\u30f3/\u30d7\u30ed\u30b0\u30ec\u30c3\u30b7\u30d6\u3092\u542b\u3080",
    "btn_ps2_inst": "\u30ea\u30cd\u30fc\u30e0\u30fb\u7d71\u5408\u3057\u3066\u5c0e\u5165",
    "grp_dat": "No-Intro / Redump DAT\u76e3\u67fb\u30fbCHD\u5c55\u958b\u30fb\u81ea\u52d5\u30ea\u30cd\u30fc\u30e0",
    "lbl_dat_xml": "DAT XML\u30d5\u30a1\u30a4\u30eb:",
    "btn_browse_dat": "DAT\u3092\u53c2\u7167",
    "lbl_rom_chd": "ROM/CHD \u30d5\u30a9\u30eb\u30c0/\u30d5\u30a1\u30a4\u30eb:",
    "chk_keep_decomp": "\u5c55\u958b\u3057\u305fCHD (.cue/.bin \u307e\u305f\u306f .iso) \u3092\u4fdd\u6301",
    "chk_dry_run": "\u30c9\u30e9\u30a4\u30e9\u30f3 (\u30d7\u30ec\u30d3\u30e5\u30fc\u306e\u307f)",
    "btn_dat_run": "DAT\u3067\u691c\u8a3c\u3057\u3066\u30ea\u30cd\u30fc\u30e0",
    "grp_updates": "\u30a2\u30d7\u30ea\u30b1\u30fc\u30b7\u30e7\u30f3\u66f4\u65b0 (GitHub Releases)",
    "chk_auto_upd": "\u8d77\u52d5\u6642\u306b\u81ea\u52d5\u7684\u306b\u66f4\u65b0\u3092\u78ba\u8a8d\u3059\u308b",
    "btn_chk_upd": "\u4eca\u3059\u3050\u66f4\u65b0\u3092\u78ba\u8a8d",
    "btn_export_py": "\u30bd\u30fc\u30b9\u30b3\u30fc\u30c9\u3092\u51fa\u529b (.py)",
    "grp_lang": "\u8868\u793a\u8a00\u8a9e (Language)",
    "lbl_lang": "\u8a00\u8a9e:",
    "msg_lang_title": "\u8a00\u8a9e\u3092\u66f4\u65b0\u3057\u307e\u3057\u305f",
    "msg_lang_body": "\u8a00\u8a9e\u8a2d\u5b9a\u3092\u4fdd\u5b58\u3057\u307e\u3057\u305f\u3002\u65b0\u3057\u3044\u8a00\u8a9e\u3092\u9069\u7528\u3059\u308b\u305f\u3081\u306bRomSyncStudio\u3092\u518d\u8d77\u52d5\u3057\u307e\u3059\u304b\uff1f",
    "btn_user_guide": "\u30e6\u30fc\u30b6\u30fc\u30ac\u30a4\u30c9\u3092\u958b\u304f"
  },
  "uk": {
    "tab_run": "\u0417\u0430\u043f\u0443\u0441\u043a \u0456 \u0441\u0438\u043d\u0445\u0440\u043e\u043d\u0456\u0437\u0430\u0446\u0456\u044f",
    "tab_sources": "1. \u0414\u0436\u0435\u0440\u0435\u043b\u0430 \u0442\u0430 \u0441\u0438\u0441\u0442\u0435\u043c\u0438",
    "tab_dests": "2. \u0426\u0456\u043b\u0456 \u0442\u0430 \u0444\u043e\u0440\u043c\u0430\u0442\u0438",
    "tab_tools": "3. \u041a\u043e\u043d\u0432\u0435\u0440\u0442\u0435\u0440\u0438",
    "tab_bios": "BIOS \u0456 \u0441\u0438\u043d\u0445\u0440\u043e\u043d\u0456\u0437\u0430\u0446\u0456\u044f",
    "tab_about": "\u041f\u0440\u043e \u043f\u0440\u043e\u0433\u0440\u0430\u043c\u0443",
    "grp_targets": "\u0426\u0456\u043b\u044c\u043e\u0432\u0456 \u043f\u0440\u0438\u0441\u0442\u0440\u043e\u0457 \u0442\u0430 \u043f\u0430\u0440\u0430\u043b\u0435\u043b\u044c\u043d\u0456 \u043f\u043e\u0442\u043e\u043a\u0438",
    "lbl_workers": "\u041f\u0430\u0440\u0430\u043b\u0435\u043b\u044c\u043d\u0456 \u043a\u043e\u043d\u0432\u0435\u0440\u0442\u0430\u0446\u0456\u0457:",
    "lbl_docs": "Readme \u0442\u0430 \u0434\u043e\u043a\u0443\u043c\u0435\u043d\u0442\u0438:",
    "chk_r3c_mode": "\u0420\u0435\u0436\u0438\u043c \u0441\u0443\u043f\u0443\u0442\u043d\u0438\u043a\u0430 R3C",
    "grp_systems": "\u0421\u0438\u0441\u0442\u0435\u043c\u0438 \u0434\u043b\u044f \u043e\u0431\u0440\u043e\u0431\u043a\u0438 \u0432 \u0446\u044c\u043e\u043c\u0443 \u0437\u0430\u043f\u0443\u0441\u043a\u0443",
    "btn_start": "\u041f\u043e\u0447\u0430\u0442\u0438 \u043e\u0431\u0440\u043e\u0431\u043a\u0443 \u0442\u0430 \u0441\u0438\u043d\u0445\u0440\u043e\u043d\u0456\u0437\u0430\u0446\u0456\u044e",
    "rem_pbp": "\u041d\u0430\u0433\u0430\u0434\u0443\u0432\u0430\u043d\u043d\u044f: EBOOT .pbp \u0434\u043b\u044f PS1 \u043f\u043e\u0442\u0440\u0456\u0431\u043d\u043e \u0440\u043e\u0437\u043c\u0456\u0449\u0443\u0432\u0430\u0442\u0438 \u0432 'psx', \u0430 \u043d\u0435 \u0432 'psp'.",
    "tip_disc": "\u041f\u043e\u0440\u0430\u0434\u0430: \u0417\u0431\u0435\u0440\u0456\u0433\u0430\u0439\u0442\u0435 CD/DVD-\u0441\u0438\u0441\u0442\u0435\u043c\u0438 \u0432 \u043a\u043e\u0440\u0435\u043d\u0435\u0432\u0456\u0439 \u043f\u0430\u043f\u0446\u0456, \u0430 \u043d\u0435 \u0432 NEW.",
    "btn_save_src": "\u0417\u0431\u0435\u0440\u0435\u0433\u0442\u0438 \u0434\u0436\u0435\u0440\u0435\u043b\u0430 \u0442\u0430 \u0441\u0438\u0441\u0442\u0435\u043c\u0438",
    "btn_auto_src": "\u0410\u0432\u0442\u043e\u0432\u0438\u0437\u043d\u0430\u0447\u0435\u043d\u043d\u044f \u0437 \u0431\u0430\u0437\u043e\u0432\u043e\u0457 \u043f\u0430\u043f\u043a\u0438",
    "btn_ref_layout": "\u0417\u0430\u0432\u0430\u043d\u0442\u0430\u0436\u0438\u0442\u0438 \u0435\u0442\u0430\u043b\u043e\u043d\u043d\u0438\u0439 \u043c\u0430\u043a\u0435\u0442",
    "btn_browse": "\u041e\u0433\u043b\u044f\u0434",
    "btn_auto": "\u0410\u0432\u0442\u043e",
    "lbl_preset": "\u041f\u0440\u0435\u0441\u0435\u0442:",
    "lbl_mode": "\u0420\u0435\u0436\u0438\u043c:",
    "lbl_medium": "\u041d\u043e\u0441\u0456\u0439:",
    "lbl_base_roms": "\u0411\u0430\u0437\u043e\u0432\u0438\u0439 \u0448\u043b\u044f\u0445 ROM:",
    "lbl_bios_path": "\u0428\u043b\u044f\u0445 BIOS:",
    "lbl_ssh": "SSH \u0445\u043e\u0441\u0442 / \u043a\u043e\u0440\u0438\u0441\u0442\u0443\u0432\u0430\u0447 / \u043f\u043e\u0440\u0442 / \u043a\u043b\u044e\u0447:",
    "btn_save_dest": "\u0417\u0431\u0435\u0440\u0435\u0433\u0442\u0438 \u043d\u0430\u043b\u0430\u0448\u0442\u0443\u0432\u0430\u043d\u043d\u044f \u0446\u0456\u043b\u0456",
    "btn_auto_dest": "\u0410\u0432\u0442\u043e\u0432\u0438\u0437\u043d\u0430\u0447\u0435\u043d\u043d\u044f \u0446\u0456\u043b\u0456",
    "note_pbp": "\u041f\u0440\u0438\u043c\u0456\u0442\u043a\u0430: EBOOT .pbp \u0434\u043b\u044f PS1 \u043f\u043e\u0432\u0438\u043d\u043d\u0456 \u0431\u0443\u0442\u0438 \u0432 'psx', \u0430 \u043d\u0435 \u0432 'psp'.",
    "lbl_folder": "\u041f\u0430\u043f\u043a\u0430:",
    "note_wine": "\u041f\u0440\u0438\u043c\u0456\u0442\u043a\u0430 Linux/macOS: \u0406\u043d\u0441\u0442\u0440\u0443\u043c\u0435\u043d\u0442\u0438 Windows \u043f\u0440\u0430\u0446\u044e\u044e\u0442\u044c \u0447\u0435\u0440\u0435\u0437 Wine/CrossOver.",
    "lbl_bp_keys": "\u041a\u043b\u0430\u0432\u0456\u0448\u0456 \u043c\u0435\u043d\u044e BigPEmu (\u0447\u0435\u0440\u0435\u0437 \u043a\u043e\u043c\u0443):",
    "btn_save_tools": "\u0417\u0431\u0435\u0440\u0435\u0433\u0442\u0438 \u0448\u043b\u044f\u0445\u0438 \u043a\u043e\u043d\u0432\u0435\u0440\u0442\u0435\u0440\u0456\u0432",
    "btn_rescan_tools": "\u041f\u0435\u0440\u0435\u0441\u043a\u0430\u043d\u0443\u0432\u0430\u0442\u0438 \u0456\u043d\u0441\u0442\u0440\u0443\u043c\u0435\u043d\u0442\u0438",
    "grp_bios": "\u041f\u0435\u0440\u0435\u0432\u0456\u0440\u043a\u0430 BIOS",
    "lbl_dest": "\u0426\u0456\u043b\u044c:",
    "lbl_bios_json": "\u041d\u0435\u043e\u0431\u043e\u0432'\u044f\u0437\u043a\u043e\u0432\u0438\u0439 bios_status.json:",
    "btn_bios_audit": "\u0417\u0430\u043f\u0443\u0441\u0442\u0438\u0442\u0438 \u043f\u0435\u0440\u0435\u0432\u0456\u0440\u043a\u0443 BIOS",
    "grp_lib_sync": "\u041f\u043e\u0432\u043d\u0430 \u0441\u0438\u043d\u0445\u0440\u043e\u043d\u0456\u0437\u0430\u0446\u0456\u044f \u0431\u0456\u0431\u043b\u0456\u043e\u0442\u0435\u043a\u0438 (\u0411\u0430\u0437\u043e\u0432\u0456 \u043f\u0430\u043f\u043a\u0438 -> \u0426\u0456\u043b\u044c)",
    "lbl_target_dest": "\u0426\u0456\u043b\u044c\u043e\u0432\u0438\u0439 \u043f\u0440\u0438\u0441\u0442\u0440\u0456\u0439:",
    "chk_del_old": "\u0412\u0438\u0434\u0430\u043b\u044f\u0442\u0438 \u0441\u0442\u0430\u0440\u0456 \u0437\u0430\u043c\u0456\u043d\u0435\u043d\u0456 \u0432\u0435\u0440\u0441\u0456\u0457 \u043d\u0430 \u0446\u0456\u043b\u0456",
    "btn_lib_scan": "\u0421\u043a\u0430\u043d\u0443\u0432\u0430\u0442\u0438 \u0442\u0430 \u0441\u0438\u043d\u0445\u0440\u043e\u043d\u0456\u0437\u0443\u0432\u0430\u0442\u0438 \u0432\u0456\u0434\u0441\u0443\u0442\u043d\u0456 ROM",
    "grp_ez": "\u041a\u043e\u043d\u0432\u0435\u0440\u0442\u0435\u0440 \u0447\u0438\u0442\u0456\u0432 EZ-Flash Omega (.cht -> SD CHEAT/)",
    "lbl_src_cht": "\u0412\u0438\u0445\u0456\u0434\u043d\u0438\u0439 \u0444\u0430\u0439\u043b .cht:",
    "lbl_match_gba": "\u0412\u0456\u0434\u043f\u043e\u0432\u0456\u0434\u043d\u0438\u0439 ROM .gba:",
    "lbl_ez_sd": "\u041a\u043e\u0440\u0456\u043d\u044c SD EZ-Flash:",
    "btn_ez_conv": "\u041a\u043e\u043d\u0432\u0435\u0440\u0442\u0443\u0432\u0430\u0442\u0438 \u0442\u0430 \u0432\u0441\u0442\u0430\u043d\u043e\u0432\u0438\u0442\u0438 \u0447\u0438\u0442",
    "grp_ps2_cht": "\u041e\u0431'\u0454\u0434\u043d\u0430\u043d\u043d\u044f \u0447\u0438\u0442\u0456\u0432 PCSX2 (.pnach -> cheats/ps2/)",
    "lbl_cht_src": "\u041f\u0430\u043f\u043a\u0430/\u0444\u0430\u0439\u043b \u0447\u0438\u0442\u0456\u0432:",
    "btn_folder": "\u041f\u0430\u043f\u043a\u0430",
    "btn_file": "\u0424\u0430\u0439\u043b",
    "lbl_tgt_fmt": "\u0426\u0456\u043b\u044c \u0442\u0430 \u0444\u043e\u0440\u043c\u0430\u0442:",
    "chk_ws": "\u0412\u043a\u043b\u044e\u0447\u0438\u0442\u0438 \u0448\u0438\u0440\u043e\u043a\u0438\u0439 \u0435\u043a\u0440\u0430\u043d/\u0431\u0435\u0437 \u0447\u0435\u0440\u0435\u0437\u0440\u044f\u0434\u043a\u043e\u0432\u043e\u0441\u0442\u0456",
    "btn_ps2_inst": "\u041f\u0435\u0440\u0435\u0439\u043c\u0435\u043d\u0443\u0432\u0430\u0442\u0438, \u043e\u0431'\u0454\u0434\u043d\u0430\u0442\u0438 \u0442\u0430 \u0432\u0441\u0442\u0430\u043d\u043e\u0432\u0438\u0442\u0438",
    "grp_dat": "\u0410\u0443\u0434\u0438\u0442 DAT No-Intro / Redump, CHD \u0456 \u043f\u0435\u0440\u0435\u0439\u043c\u0435\u043d\u0443\u0432\u0430\u043d\u043d\u044f",
    "lbl_dat_xml": "\u0424\u0430\u0439\u043b DAT XML:",
    "btn_browse_dat": "\u041e\u0433\u043b\u044f\u0434 DAT",
    "lbl_rom_chd": "\u041f\u0430\u043f\u043a\u0430/\u0444\u0430\u0439\u043b ROM/CHD:",
    "chk_keep_decomp": "\u0417\u0431\u0435\u0440\u0435\u0433\u0442\u0438 \u0440\u043e\u0437\u043f\u0430\u043a\u043e\u0432\u0430\u043d\u0438\u0439 CHD (.cue/.bin \u0430\u0431\u043e .iso)",
    "chk_dry_run": "\u041f\u0440\u043e\u0431\u043d\u0438\u0439 \u0437\u0430\u043f\u0443\u0441\u043a (\u043b\u0438\u0448\u0435 \u043f\u043e\u043f\u0435\u0440\u0435\u0434\u043d\u0456\u0439 \u043f\u0435\u0440\u0435\u0433\u043b\u044f\u0434)",
    "btn_dat_run": "\u041f\u0435\u0440\u0435\u0432\u0456\u0440\u0438\u0442\u0438 \u0442\u0430 \u043f\u0435\u0440\u0435\u0439\u043c\u0435\u043d\u0443\u0432\u0430\u0442\u0438 \u0437\u0430 DAT",
    "grp_updates": "\u041e\u043d\u043e\u0432\u043b\u0435\u043d\u043d\u044f \u043f\u0440\u043e\u0433\u0440\u0430\u043c\u0438 (GitHub Releases)",
    "chk_auto_upd": "\u0410\u0432\u0442\u043e\u043c\u0430\u0442\u0438\u0447\u043d\u043e \u043f\u0435\u0440\u0435\u0432\u0456\u0440\u044f\u0442\u0438 \u043e\u043d\u043e\u0432\u043b\u0435\u043d\u043d\u044f \u043f\u0440\u0438 \u0437\u0430\u043f\u0443\u0441\u043a\u0443",
    "btn_chk_upd": "\u041f\u0435\u0440\u0435\u0432\u0456\u0440\u0438\u0442\u0438 \u043e\u043d\u043e\u0432\u043b\u0435\u043d\u043d\u044f \u0437\u0430\u0440\u0430\u0437",
    "btn_export_py": "\u0415\u043a\u0441\u043f\u043e\u0440\u0442\u0443\u0432\u0430\u0442\u0438 \u0432\u0438\u0445\u0456\u0434\u043d\u0438\u0439 \u043a\u043e\u0434 (.py)",
    "grp_lang": "\u041c\u043e\u0432\u0430 \u0456\u043d\u0442\u0435\u0440\u0444\u0435\u0439\u0441\u0443",
    "lbl_lang": "\u041c\u043e\u0432\u0430:",
    "msg_lang_title": "\u041c\u043e\u0432\u0443 \u043e\u043d\u043e\u0432\u043b\u0435\u043d\u043e",
    "msg_lang_body": "\u041d\u0430\u043b\u0430\u0448\u0442\u0443\u0432\u0430\u043d\u043d\u044f \u043c\u043e\u0432\u0438 \u0437\u0431\u0435\u0440\u0435\u0436\u0435\u043d\u043e. \u041f\u0435\u0440\u0435\u0437\u0430\u043f\u0443\u0441\u0442\u0438\u0442\u0438 RomSyncStudio \u0437\u0430\u0440\u0430\u0437?",
    "btn_user_guide": "\u0412\u0456\u0434\u043a\u0440\u0438\u0442\u0438 \u043f\u043e\u0441\u0456\u0431\u043d\u0438\u043a \u043a\u043e\u0440\u0438\u0441\u0442\u0443\u0432\u0430\u0447\u0430"
  },
  "zh": {
    "tab_run": "\u8fd0\u884c\u4e0e\u540c\u6b65",
    "tab_sources": "1. \u6e90\u6587\u4ef6\u4e0e\u7cfb\u7edf",
    "tab_dests": "2. \u76ee\u6807\u4e0e\u683c\u5f0f",
    "tab_tools": "3. \u8f6c\u6362\u5de5\u5177",
    "tab_bios": "BIOS \u4e0e\u6e38\u620f\u5e93\u540c\u6b65",
    "tab_about": "\u5173\u4e8e",
    "grp_targets": "\u76ee\u6807\u8bbe\u5907\u4e0e\u5e76\u884c\u4efb\u52a1\u6570",
    "lbl_workers": "\u5e76\u884c\u8f6c\u6362\u6570:",
    "lbl_docs": "\u8bf4\u660e\u4e0e\u6587\u6863:",
    "chk_r3c_mode": "R3C \u534f\u540c\u6a21\u5f0f",
    "grp_systems": "\u672c\u6b21\u5904\u7406\u7684\u7cfb\u7edf",
    "btn_start": "\u5f00\u59cb\u5904\u7406\u5e76\u540c\u6b65",
    "rem_pbp": "\u63d0\u793a\uff1aPS1 \u7684 .pbp EBOOT \u6587\u4ef6\u5e94\u653e\u5165 'psx'\uff0c\u800c\u975e 'psp'\u3002",
    "tip_disc": "\u5efa\u8bae\uff1a\u5c06 CD/DVD \u7cfb\u7edf\u5b58\u653e\u5728\u6839 ROM \u76ee\u5f55\u800c\u975e NEW \u5b50\u6587\u4ef6\u5939\uff0c\u4ee5\u907f\u514d\u7f13\u6162\u79fb\u52a8\u3002",
    "btn_save_src": "\u4fdd\u5b58\u6e90\u6587\u4ef6\u4e0e\u7cfb\u7edf",
    "btn_auto_src": "\u4ece\u57fa\u7840\u6587\u4ef6\u5939\u81ea\u52a8\u68c0\u6d4b",
    "btn_ref_layout": "\u52a0\u8f7d\u53c2\u8003\u5e03\u5c40",
    "btn_browse": "\u6d4f\u89c8",
    "btn_auto": "\u81ea\u52a8",
    "lbl_preset": "\u9884\u8bbe:",
    "lbl_mode": "\u6a21\u5f0f:",
    "lbl_medium": "\u4ecb\u8d28:",
    "lbl_base_roms": "\u57fa\u7840 ROM \u8def\u5f84:",
    "lbl_bios_path": "BIOS \u8def\u5f84:",
    "lbl_ssh": "SSH \u4e3b\u673a / \u7528\u6237 / \u7aef\u53e3 / \u5bc6\u94a5:",
    "btn_save_dest": "\u4fdd\u5b58\u76ee\u6807\u8bbe\u7f6e",
    "btn_auto_dest": "\u81ea\u52a8\u68c0\u6d4b\u76ee\u6807",
    "note_pbp": "\u6ce8\u610f\uff1aPS1 \u7684 .pbp EBOOT \u5fc5\u987b\u653e\u5165 'psx' \u800c\u4e0d\u662f 'psp'\u3002",
    "lbl_folder": "\u6587\u4ef6\u5939:",
    "note_wine": "Linux/macOS \u8bf4\u660e\uff1aWindows \u5de5\u5177\u5728\u914d\u7f6e Wine/CrossOver \u540e\u53ef\u8fd0\u884c\u3002",
    "lbl_bp_keys": "BigPEmu \u83dc\u5355\u6309\u952e\uff08\u9017\u53f7\u5206\u9694\uff09:",
    "btn_save_tools": "\u4fdd\u5b58\u8f6c\u6362\u5668\u8def\u5f84",
    "btn_rescan_tools": "\u91cd\u65b0\u626b\u63cf\u5de5\u5177",
    "grp_bios": "BIOS \u9a8c\u8bc1",
    "lbl_dest": "\u76ee\u6807:",
    "lbl_bios_json": "\u53ef\u9009 bios_status.json:",
    "btn_bios_audit": "\u8fd0\u884c BIOS \u68c0\u67e5",
    "grp_lib_sync": "\u5b8c\u6574\u6e38\u620f\u5e93\u540c\u6b65\uff08\u57fa\u7840 ROM \u6587\u4ef6\u5939 -> \u76ee\u6807\uff09",
    "lbl_target_dest": "\u76ee\u6807\u4f4d\u7f6e:",
    "chk_del_old": "\u5220\u9664\u76ee\u6807\u4f4d\u7f6e\u5df2\u88ab\u66ff\u4ee3\u7684\u65e7\u7248\u672c",
    "btn_lib_scan": "\u626b\u63cf\u5e76\u540c\u6b65\u7f3a\u5931\u7684 ROM",
    "grp_ez": "EZ-Flash Omega \u91d1\u624b\u6307\u8f6c\u6362 (.cht -> SD CHEAT/)",
    "lbl_src_cht": "\u6e90 .cht \u6587\u4ef6:",
    "lbl_match_gba": "\u5339\u914d\u7684 .gba ROM:",
    "lbl_ez_sd": "EZ-Flash SD \u6839\u76ee\u5f55:",
    "btn_ez_conv": "\u8f6c\u6362\u5e76\u5b89\u88c5\u91d1\u624b\u6307",
    "grp_ps2_cht": "PCSX2 \u91d1\u624b\u6307\u5408\u5e76\u4e0e\u5b89\u88c5 (.pnach -> cheats/ps2/)",
    "lbl_cht_src": "\u91d1\u624b\u6307\u6587\u4ef6\u5939/\u6587\u4ef6:",
    "btn_folder": "\u6587\u4ef6\u5939",
    "btn_file": "\u6587\u4ef6",
    "lbl_tgt_fmt": "\u76ee\u6807\u4e0e\u683c\u5f0f:",
    "chk_ws": "\u5305\u542b\u5bbd\u5c4f/\u53bb\u9694\u884c\u8865\u4e01",
    "btn_ps2_inst": "\u91cd\u547d\u540d\u3001\u5408\u5e76\u5e76\u5b89\u88c5",
    "grp_dat": "No-Intro / Redump DAT \u6821\u9a8c\u3001CHD \u89e3\u538b\u4e0e\u91cd\u547d\u540d",
    "lbl_dat_xml": "DAT XML \u6587\u4ef6:",
    "btn_browse_dat": "\u6d4f\u89c8 DAT",
    "lbl_rom_chd": "ROM/CHD \u6587\u4ef6\u5939/\u6587\u4ef6:",
    "chk_keep_decomp": "\u4fdd\u7559\u89e3\u538b\u540e\u7684 CHD (.cue/.bin \u6216 .iso)",
    "chk_dry_run": "\u6a21\u62df\u8fd0\u884c\uff08\u4ec5\u9884\u89c8\uff09",
    "btn_dat_run": "\u901a\u8fc7 DAT \u9a8c\u8bc1\u5e76\u91cd\u547d\u540d",
    "grp_updates": "\u5e94\u7528\u66f4\u65b0 (GitHub Releases)",
    "chk_auto_upd": "\u542f\u52a8\u65f6\u81ea\u52a8\u68c0\u67e5\u66f4\u65b0",
    "btn_chk_upd": "\u7acb\u5373\u68c0\u67e5\u66f4\u65b0",
    "btn_export_py": "\u5bfc\u51fa\u6e90\u4ee3\u7801 (.py)",
    "grp_lang": "\u754c\u9762\u8bed\u8a00 (Language)",
    "lbl_lang": "\u8bed\u8a00:",
    "msg_lang_title": "\u8bed\u8a00\u5df2\u66f4\u65b0",
    "msg_lang_body": "\u8bed\u8a00\u8bbe\u7f6e\u5df2\u4fdd\u5b58\u3002\u662f\u5426\u7acb\u5373\u91cd\u542f RomSyncStudio \u4ee5\u5e94\u7528\u65b0\u8bed\u8a00\uff1f",
    "btn_user_guide": "\u6253\u5f00\u7528\u6237\u6307\u5357"
  }
}

class RomSyncStudioApp(tk.Tk):
    def __init__(self, config_override: str | None = None, r3c_mode: bool = False):
        super().__init__()
        self.cfg_mgr = ConfigManager(pathlib.Path(config_override)) if config_override else ConfigManager()
        if r3c_mode or self.cfg_mgr.cfg["General"].get("r3c_mode", "").strip().lower() in ("1", "true", "yes"):
            apply_r3c_mode(self.cfg_mgr)
        is_r3c = self.cfg_mgr.cfg["General"].get("r3c_mode", "").strip().lower() in ("1", "true", "yes")
        self.title("RomSyncStudio - Portable Multi-Target ROM Processor" + (" [R3C Mode]" if is_r3c else ""))
        self.geometry("980x700")
        self.log_lines = []
        self._active_log_fh = None
        self._log_lock = threading.Lock()
        self._build_ui()
        self.after(300, self._check_missing_tools_startup)
        self.after(1500, self._check_updates_startup)

    def _check_missing_tools_startup(self):
        core = ["7z", "chdman", "DolphinTool", "maxcso", "XGDTool", "zarchive"]
        missing = [t for t in core if not self.cfg_mgr.cfg["Tools"].get(t, "").strip()]
        if missing:
            msg = "Missing converters: " + ", ".join(missing) + ". Check tab '3. Converters' or extract tools/."
            send_error_toast("RomSyncStudio - Missing Converters", msg)
            self.log(f"[STARTUP] {msg}")

    def _set_progress(self, pct: float, status_text: str):
        def _apply():
            val = max(0.0, min(100.0, float(pct)))
            self.progress_bar["value"] = val
            self.progress_pct_var.set(f"{int(round(val))}%")
            self.status_var.set(status_text)
        self.after(0, _apply)

    def log(self, msg: str):
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"[{stamp}] {msg}"
        with self._log_lock:
            self.log_lines.append(line)
            if self._active_log_fh:
                try:
                    self._active_log_fh.write(line + "\n")
                    self._active_log_fh.flush()
                except Exception:
                    pass
        self.after(0, lambda: (self.log_box.insert("end", line + "\n"), self.log_box.see("end")))

    def _t(self, key: str) -> str:
        lang = self.cfg_mgr.cfg["General"].get("Language", "en").strip().lower()
        return UI_STRINGS.get(lang, UI_STRINGS["en"]).get(key, UI_STRINGS["en"].get(key, key))

    def _on_language_change(self, event=None):
        chosen_label = event.widget.get() if event is not None else self.lang_combo_v.get()
        lang_code = next((c for c, lbl in LANG_CHOICES if lbl == chosen_label), "en")
        if hasattr(self, "lang_combo_v"):
            self.lang_combo_v.set(chosen_label)
        if hasattr(self, "top_lang_v"):
            self.top_lang_v.set(chosen_label)
        self.cfg_mgr.cfg["General"]["Language"] = lang_code
        self.cfg_mgr.save()
        cur_idx = 0
        if hasattr(self, "nb"):
            try:
                cur_idx = self.nb.index(self.nb.select())
            except Exception:
                cur_idx = 0
            self.nb.destroy()
        if hasattr(self, "top_lang_bar"):
            self.top_lang_bar.destroy()
        self._build_ui()
        try:
            self.nb.select(cur_idx)
        except Exception:
            pass

    def _build_ui(self):
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=8, pady=8)
        self.nb = nb

        self.top_lang_bar = ttk.Frame(self)
        ttk.Label(self.top_lang_bar, text="A/Ã¦â€“â€¡").pack(side="left", padx=(0, 4))
        cur_lang = self.cfg_mgr.cfg["General"].get("Language", "en").strip().lower()
        cur_lang_lbl = next((lbl for c, lbl in LANG_CHOICES if c == cur_lang), "English")
        self.top_lang_v = tk.StringVar(value=cur_lang_lbl)
        top_cb = ttk.Combobox(self.top_lang_bar, textvariable=self.top_lang_v, values=[lbl for _, lbl in LANG_CHOICES], state="readonly", width=13)
        top_cb.pack(side="left")
        top_cb.bind("<<ComboboxSelected>>", self._on_language_change)
        self.top_lang_bar.place(relx=1.0, x=-10, y=5, anchor="ne")

        self.tab_run = ttk.Frame(nb)
        self.tab_sources = ttk.Frame(nb)
        self.tab_dests = ttk.Frame(nb)
        self.tab_tools = ttk.Frame(nb)
        self.tab_bios = ttk.Frame(nb)
        self.tab_about = ttk.Frame(nb)

        nb.add(self.tab_run, text=self._t("tab_run"))
        nb.add(self.tab_sources, text=self._t("tab_sources"))
        nb.add(self.tab_dests, text=self._t("tab_dests"))
        nb.add(self.tab_tools, text=self._t("tab_tools"))
        nb.add(self.tab_bios, text=self._t("tab_bios"))
        nb.add(self.tab_about, text=self._t("tab_about"))

        self._build_run_tab()
        self._build_sources_tab()
        self._build_dests_tab()
        self._build_tools_tab()
        self._build_bios_tab()
        self._build_about_tab()

    def _build_run_tab(self):
        top = ttk.LabelFrame(self.tab_run, text=self._t("grp_targets"), padding=8)
        top.pack(fill="x", padx=8, pady=6)

        self.target_vars = {}
        active_t = set(self.cfg_mgr.cfg["General"].get("active_targets", "batocera").split(","))
        for idx, (tk_key, label) in enumerate([("batocera", "Batocera"), ("pi", "Raspberry Pi"), ("bazzite", "Bazzite"), ("ezflashomega", "EZ-Flash Omega")]):
            v = tk.BooleanVar(value=(tk_key in active_t))
            self.target_vars[tk_key] = v
            ttk.Checkbutton(top, text=label, variable=v).grid(row=0, column=idx, padx=10, sticky="w")

        ttk.Label(top, text=self._t("lbl_workers")).grid(row=1, column=0, pady=6, sticky="w")
        self.conc_var = tk.StringVar(value=self.cfg_mgr.cfg["General"].get("concurrency", "2"))
        for idx, val in enumerate(["1", "2", "3"], start=1):
            ttk.Radiobutton(top, text=f"{val} at a time", variable=self.conc_var, value=val).grid(row=1, column=idx, sticky="w")

        ttk.Label(top, text=self._t("lbl_docs")).grid(row=2, column=0, pady=4, sticky="w")
        self.readme_act_var = tk.StringVar(value=self.cfg_mgr.cfg["General"].get("readme_action", "ask"))
        readme_opts = [
            "ask (Prompt when readmes found)",
            "both (Save to Source & Dest readme/)",
            "source (Save to Source readme/ only)",
            "dest (Save to Dest readme/ only)",
            "delete (Auto-delete all readmes)",
        ]
        cur_ra = self.cfg_mgr.cfg["General"].get("readme_action", "ask")
        matched_ra = next((o for o in readme_opts if o.startswith(cur_ra)), readme_opts[0])
        self.readme_act_var.set(matched_ra)
        ttk.Combobox(top, textvariable=self.readme_act_var, values=readme_opts, state="readonly", width=36).grid(row=2, column=1, columnspan=2, sticky="w", padx=4)
        self.r3c_mode_var = tk.BooleanVar(value=(self.cfg_mgr.cfg["General"].get("r3c_mode", "").strip().lower() in ("1", "true", "yes")))
        ttk.Checkbutton(top, text=self._t("chk_r3c_mode"), variable=self.r3c_mode_var, command=self._on_r3c_mode_toggle).grid(row=2, column=3, columnspan=2, sticky="w", padx=8)

        note = "Note: Running more conversions at once finishes faster, though lower-RAM PCs may slow down or run out of memory on large disc images. Max 1 disc system runs on '2', and max 2 disc systems on '3' (paired with non-blocking cartridge slots)."
        note_lbl = ttk.Label(top, text=note, wraplength=880, foreground="#555")
        note_lbl.grid(row=3, column=0, columnspan=5, sticky="w", pady=(2, 4))
        top.bind("<Configure>", lambda e: note_lbl.configure(wraplength=max(320, e.width - 24)))

        sys_box = ttk.LabelFrame(self.tab_run, text=self._t("grp_systems"), padding=4)
        sys_box.pack(fill="both", expand=True, padx=8, pady=4)
        sys_scroll = self._make_scrollable(sys_box)
        self.run_sys_vars = {}
        popular_ids = ["nes", "snes", "n64", "n64dd", "gb", "gbc", "gba", "nds", "3ds", "mastersystem", "megadrive", "gamegear", "pcengine", "ngp", "ngpc", "wswan", "wswanc", "jaguar", "megacd", "pcenginecd", "saturn", "dreamcast", "psx", "ps2", "psp", "psvita", "ps3", "gamecube", "wii", "wiiu", "xbox", "xbox360"]
        enabled_set = {s for s in SYSTEM_CATALOG if self.cfg_mgr.cfg["SystemsEnabled"].getboolean(s, True)}

        pop_enabled = [s for s in popular_ids if s in enabled_set]
        if pop_enabled:
            pop_body = self._make_collapsible_category(sys_scroll, f"Popular Consoles & Handhelds ({len(pop_enabled)})", expanded=True)
            for c_i in range(3):
                pop_body.columnconfigure(c_i, weight=1)
            for i, sys_id in enumerate(pop_enabled):
                v = tk.BooleanVar(value=bool(self.cfg_mgr.cfg["Sources"].get(sys_id, "").strip()))
                self.run_sys_vars[sys_id] = v
                ttk.Checkbutton(pop_body, text=f"{sys_id} ({SYSTEM_CATALOG[sys_id]['name']})", variable=v).grid(row=i // 3, column=i % 3, sticky="w", padx=6, pady=2)

        for cat in WIKI_CATEGORIES:
            rem = [s for s, m in SYSTEM_CATALOG.items() if m["cat"] == cat and s in enabled_set and s not in pop_enabled]
            if not rem:
                continue
            c_body = self._make_collapsible_category(sys_scroll, f"{cat} - Additional ({len(rem)})", expanded=False)
            for c_i in range(3):
                c_body.columnconfigure(c_i, weight=1)
            for i, sys_id in enumerate(rem):
                v = tk.BooleanVar(value=bool(self.cfg_mgr.cfg["Sources"].get(sys_id, "").strip()))
                self.run_sys_vars[sys_id] = v
                ttk.Checkbutton(c_body, text=f"{sys_id} ({SYSTEM_CATALOG[sys_id]['name']})", variable=v).grid(row=i // 3, column=i % 3, sticky="w", padx=6, pady=2)

        btn_row = ttk.Frame(self.tab_run)
        btn_row.pack(fill="x", padx=8, pady=6)
        self.start_btn = ttk.Button(btn_row, text=self._t("btn_start"), command=self.start_pipeline)
        self.start_btn.pack(side="left")
        ttk.Label(btn_row, text=self._t("rem_pbp"), foreground="#884400").pack(side="right")

        prog_box = ttk.Frame(self.tab_run)
        prog_box.pack(fill="x", padx=8, pady=(0, 4))
        self.status_var = tk.StringVar(value="Idle Ã¢â‚¬â€ ready to process.")
        self.status_lbl = ttk.Label(prog_box, textvariable=self.status_var, font=("Segoe UI", 9, "bold"), justify="left", anchor="w")
        self.status_lbl.pack(fill="x", anchor="w", pady=(0, 3))
        bar_row = ttk.Frame(prog_box)
        bar_row.pack(fill="x")
        self.progress_bar = ttk.Progressbar(bar_row, mode="determinate", maximum=100)
        self.progress_bar.pack(side="left", fill="x", expand=True)
        self.progress_pct_var = tk.StringVar(value="0%")
        ttk.Label(bar_row, textvariable=self.progress_pct_var, font=("Segoe UI", 9, "bold"), width=5, anchor="e").pack(side="right", padx=(8, 0))

        self.log_box = tk.Text(self.tab_run, height=10, wrap="word")
        self.log_box.pack(fill="both", expand=True, padx=8, pady=(0, 8))

    def _make_collapsible_category(self, parent, title: str, expanded: bool = True):
        outer = ttk.Frame(parent)
        outer.pack(fill="x", expand=True, pady=(4, 2), padx=4)
        state = {"open": expanded}
        hdr = ttk.Frame(outer)
        hdr.pack(fill="x")
        body = ttk.Frame(outer, padding=(12, 2, 4, 4))
        if expanded:
            body.pack(fill="x", expand=True)
        btn_txt = tk.StringVar(value=f"{'Ã¢â€“Â¼' if expanded else 'Ã¢â€“Â¶'} {title}")
        def toggle():
            state["open"] = not state["open"]
            btn_txt.set(f"{'Ã¢â€“Â¼' if state['open'] else 'Ã¢â€“Â¶'} {title}")
            if state["open"]:
                body.pack(fill="x", expand=True)
            else:
                body.pack_forget()
        ttk.Button(hdr, textvariable=btn_txt, command=toggle).pack(side="left", fill="x")
        return body

    def _bind_responsive_scroll(self, canvas, inner):
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure("win", width=e.width))
    def _make_scrollable(self, parent):
        canvas = tk.Canvas(parent, borderwidth=0)
        vsb = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        inner = ttk.Frame(canvas)
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw", tags=("win",)); self._bind_responsive_scroll(canvas, inner)
        canvas.configure(yscrollcommand=vsb.set)
        canvas.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        return inner

    def _build_sources_tab(self):
        top = ttk.Frame(self.tab_sources, padding=6)
        top.pack(fill="x")
        tip_lbl = ttk.Label(top, text=self._t("tip_disc"), foreground="#005588", wraplength=820)
        tip_lbl.pack(fill="x", anchor="w", pady=(0, 4))
        top.bind("<Configure>", lambda e: tip_lbl.configure(wraplength=max(320, e.width - 20)))
        btns = ttk.Frame(top)
        btns.pack(fill="x")
        ttk.Button(btns, text=self._t("btn_save_src"), command=self._save_sources).pack(side="left", padx=(0, 6))
        ttk.Button(btns, text=self._t("btn_auto_src"), command=self._autodetect_sources).pack(side="left", padx=(0, 6))
        ttk.Button(btns, text=self._t("btn_ref_layout"), command=self._load_ref_preset).pack(side="left")

        inner = self._make_scrollable(self.tab_sources)
        self.src_enabled_vars, self.src_path_vars, self.extra_src_vars = {}, {}, {}
        for cat in WIKI_CATEGORIES:
            cat_items = [(s, m) for s, m in SYSTEM_CATALOG.items() if m["cat"] == cat]
            if not cat_items:
                continue
            body = self._make_collapsible_category(inner, f"{cat} ({len(cat_items)})", expanded=(cat in {"Home console", "Portable game console"}))
            body.columnconfigure(1, weight=1)
            row = 0
            for sys_id, meta in cat_items:
                ev = tk.BooleanVar(value=self.cfg_mgr.cfg["SystemsEnabled"].getboolean(sys_id, True))
                pv = tk.StringVar(value=self.cfg_mgr.cfg["Sources"].get(sys_id, ""))
                self.src_enabled_vars[sys_id], self.src_path_vars[sys_id] = ev, pv
                ttk.Checkbutton(body, text=f"{sys_id} ({meta['name']})", variable=ev, width=34).grid(row=row, column=0, sticky="w", padx=4, pady=2)
                ttk.Entry(body, textvariable=pv).grid(row=row, column=1, sticky="ew", padx=4)
                ttk.Button(body, text=self._t("btn_browse"), command=lambda s=sys_id, v=pv: self._browse_source_folder(s, v)).grid(row=row, column=2, padx=2)
                ttk.Button(body, text=self._t("btn_auto"), width=5, command=lambda s=sys_id: self._autodetect_single_source(s)).grid(row=row, column=3, padx=2)
                row += 1
                for ep in meta.get("extra_paths", []):
                    epv = tk.StringVar(value=self.cfg_mgr.cfg["ExtraSources"].get(f"{sys_id}.{ep}", ""))
                    self.extra_src_vars[f"{sys_id}.{ep}"] = epv
                    ttk.Label(body, text=f"   -> {sys_id} [{ep}] source:").grid(row=row, column=0, sticky="e", padx=4)
                    ttk.Entry(body, textvariable=epv).grid(row=row, column=1, sticky="ew", padx=4)
                    ttk.Button(body, text=self._t("btn_browse"), command=lambda v=epv: v.set(filedialog.askdirectory() or v.get())).grid(row=row, column=2, padx=2)
                    row += 1

    def _build_dests_tab(self):
        sub_nb = ttk.Notebook(self.tab_dests)
        sub_nb.pack(fill="both", expand=True, padx=4, pady=4)
        self.dest_ui = {}
        for t_key, label in [("batocera", "Batocera"), ("pi", "Raspberry Pi"), ("bazzite", "Bazzite"), ("ezflashomega", "EZ-Flash Omega")]:
            frame = ttk.Frame(sub_nb)
            sub_nb.add(frame, text=label)
            sec = f"Target_{t_key}"
            hdr = ttk.Frame(frame, padding=6)
            hdr.pack(fill="x")
            preset_v = tk.StringVar(value=self.cfg_mgr.cfg[sec].get("preset", ""))
            mode_v = tk.StringVar(value=self.cfg_mgr.cfg[sec].get("mode", "Local/SMB"))
            base_v = tk.StringVar(value=self.cfg_mgr.cfg[sec].get("base_roms_path", ""))
            bios_v = tk.StringVar(value=self.cfg_mgr.cfg[sec].get("bios_path", ""))
            med_v = tk.StringVar(value=self.cfg_mgr.cfg[sec].get("medium", "Auto"))
            host_v = tk.StringVar(value=self.cfg_mgr.cfg[sec].get("ssh_host", ""))
            user_v = tk.StringVar(value=self.cfg_mgr.cfg[sec].get("ssh_user", ""))
            port_v = tk.StringVar(value=self.cfg_mgr.cfg[sec].get("ssh_port", "22"))
            key_v = tk.StringVar(value=self.cfg_mgr.cfg[sec].get("ssh_key", ""))

            ttk.Label(hdr, text=self._t("lbl_preset")).grid(row=0, column=0, sticky="w")
            ttk.Combobox(hdr, textvariable=preset_v, values=list(TARGET_PRESETS[t_key].keys()), state="readonly", width=26).grid(row=0, column=1, padx=4, sticky="w")
            ttk.Label(hdr, text=self._t("lbl_mode")).grid(row=0, column=2, sticky="w")
            ttk.Combobox(hdr, textvariable=mode_v, values=["Local/SMB", "SSH/SCP"], state="readonly", width=12).grid(row=0, column=3, padx=4, sticky="w")
            ttk.Label(hdr, text=self._t("lbl_medium")).grid(row=0, column=4, sticky="w")
            ttk.Combobox(hdr, textvariable=med_v, values=["Auto", *MEDIUM_PACING.keys()], state="readonly", width=20).grid(row=0, column=5, padx=4, sticky="w")

            ttk.Label(hdr, text=self._t("lbl_base_roms")).grid(row=1, column=0, sticky="w", pady=3)
            ttk.Entry(hdr, textvariable=base_v, width=36).grid(row=1, column=1, columnspan=2, sticky="we", padx=4)
            ttk.Button(hdr, text=self._t("btn_browse"), command=lambda v=base_v: v.set(filedialog.askdirectory() or v.get())).grid(row=1, column=3, padx=2, sticky="w")
            ttk.Label(hdr, text=self._t("lbl_bios_path")).grid(row=1, column=4, sticky="w")
            ttk.Entry(hdr, textvariable=bios_v, width=26).grid(row=1, column=5, padx=4)

            ttk.Label(hdr, text=self._t("lbl_ssh")).grid(row=2, column=0, sticky="w")
            ttk.Entry(hdr, textvariable=host_v, width=20).grid(row=2, column=1, padx=2, sticky="w")
            ttk.Entry(hdr, textvariable=user_v, width=12).grid(row=2, column=2, padx=2, sticky="w")
            ttk.Entry(hdr, textvariable=port_v, width=6).grid(row=2, column=3, padx=2, sticky="w")
            ttk.Entry(hdr, textvariable=key_v, width=24).grid(row=2, column=4, columnspan=2, padx=2, sticky="we")
            d_btns = ttk.Frame(hdr)
            d_btns.grid(row=3, column=0, columnspan=3, pady=4, sticky="w")
            ttk.Button(d_btns, text=self._t("btn_save_dest"), command=self._save_dests).pack(side="left", padx=(0, 6))
            ttk.Button(d_btns, text=self._t("btn_auto_dest"), command=lambda tk_k=t_key: self._autodetect_dest(tk_k)).pack(side="left")
            ttk.Label(hdr, text=self._t("note_pbp"), foreground="#884400").grid(row=3, column=2, columnspan=4, sticky="e")

            inner = self._make_scrollable(frame)
            fmt_vars, dir_vars, extra_dst_vars = {}, {}, {}
            for cat in WIKI_CATEGORIES:
                cat_items = [(s, m) for s, m in SYSTEM_CATALOG.items() if m["cat"] == cat]
                if not cat_items:
                    continue
                body = self._make_collapsible_category(inner, f"{cat} ({len(cat_items)})", expanded=(cat in {"Home console", "Portable game console"}))
                body.columnconfigure(6, weight=1)
                r = 0
                for sys_id, meta in cat_items:
                    fv = tk.StringVar(value=self.cfg_mgr.cfg[sec].get(f"fmt.{sys_id}", meta["default_fmt"]))
                    dv = tk.StringVar(value=self.cfg_mgr.cfg[sec].get(f"dir.{sys_id}", ""))
                    fmt_vars[sys_id] = fv
                    dir_vars[sys_id] = dv
                    ttk.Label(body, text=f"{sys_id} ({meta['name']})", width=28).grid(row=r, column=0, sticky="w", padx=4, pady=1)
                    for ci, opt in enumerate(meta["formats"], start=1):
                        ttk.Radiobutton(body, text=opt, variable=fv, value=opt).grid(row=r, column=ci, sticky="w", padx=3)
                    ttk.Label(body, text=self._t("lbl_folder"), foreground="#555").grid(row=r, column=5, sticky="e", padx=(8, 2))
                    ttk.Entry(body, textvariable=dv).grid(row=r, column=6, sticky="ew", padx=2)
                    ttk.Button(body, text=self._t("btn_browse"), command=lambda v=dv, s=sys_id: v.set(filedialog.askdirectory(title=f"Select Destination Folder for {s}") or v.get())).grid(row=r, column=7, padx=2)
                    ttk.Button(body, text=self._t("btn_auto"), width=5, command=lambda tk_k=t_key, s=sys_id: self._autodetect_single_dest(tk_k, s)).grid(row=r, column=8, padx=2)
                    r += 1
                    for ep in meta.get("extra_paths", []):
                        edv = tk.StringVar(value=self.cfg_mgr.cfg[sec].get(f"extra.{sys_id}.{ep}", ""))
                        extra_dst_vars[f"{sys_id}.{ep}"] = edv
                        ttk.Label(body, text=f"   -> {sys_id} [{ep}] dest:").grid(row=r, column=0, sticky="e", padx=4)
                        ttk.Entry(body, textvariable=edv).grid(row=r, column=1, columnspan=6, sticky="ew", padx=2)
                        ttk.Button(body, text=self._t("btn_browse"), command=lambda v=edv, s=sys_id, e=ep: v.set(filedialog.askdirectory(title=f"Select Destination for {s} [{e}]") or v.get())).grid(row=r, column=7, padx=2)
                        r += 1
            self.dest_ui[t_key] = {"preset": preset_v, "mode": mode_v, "base": base_v, "bios": bios_v, "medium": med_v, "host": host_v, "user": user_v, "port": port_v, "key": key_v, "fmts": fmt_vars, "dirs": dir_vars, "extras": extra_dst_vars}

    def _build_tools_tab(self):
        box = ttk.Frame(self.tab_tools, padding=10)
        box.pack(fill="both", expand=True)
        if not IS_WIN:
            ttk.Label(box, text=self._t("note_wine"), foreground="#884400").grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 8))
        self.tool_vars = {}
        for idx, (t_key, spec) in enumerate(TOOL_SPECS.items(), start=1):
            tv = tk.StringVar(value=self.cfg_mgr.cfg["Tools"].get(t_key, ""))
            self.tool_vars[t_key] = tv
            win_blocked = (not IS_WIN) and spec["win_only"] and not self.cfg_mgr.cfg["Tools"].get("wine", "")
            lbl = f"{t_key} {'(Windows-only - needs Wine on Linux/macOS)' if spec['win_only'] and not IS_WIN else ''}:"
            ttk.Label(box, text=lbl).grid(row=idx, column=0, sticky="w", pady=3)
            ent = ttk.Entry(box, textvariable=tv, width=56, state="disabled" if win_blocked else "normal")
            ent.grid(row=idx, column=1, padx=6)
            btn = ttk.Button(box, text=self._t("btn_browse"), state="disabled" if win_blocked else "normal", command=lambda v=tv: v.set(filedialog.askopenfilename() or v.get()))
            btn.grid(row=idx, column=2)
        r_bp = len(TOOL_SPECS) + 1
        ttk.Label(box, text=self._t("lbl_bp_keys")).grid(row=r_bp, column=0, sticky="w", pady=4)
        self.bp_keys_var = tk.StringVar(value=self.cfg_mgr.cfg["General"].get("bigpemu_keys", "{ESC},{DOWN},{DOWN},{DOWN},{ENTER},{ENTER}"))
        ttk.Entry(box, textvariable=self.bp_keys_var, width=56).grid(row=r_bp, column=1, padx=6)
        btn_bar = ttk.Frame(box)
        btn_bar.grid(row=r_bp + 1, column=0, columnspan=2, pady=10, sticky="w")
        ttk.Button(btn_bar, text=self._t("btn_save_tools"), command=self._save_tools).pack(side="left", padx=(0, 8))
        ttk.Button(btn_bar, text=self._t("btn_rescan_tools"), command=self._rescan_tools).pack(side="left")

    def _build_bios_tab(self):
        box = ttk.Frame(self.tab_bios, padding=10)
        box.pack(fill="both", expand=True)

        bios_lf = ttk.LabelFrame(box, text=self._t("grp_bios"), padding=8)
        bios_lf.pack(fill="both", expand=True, pady=(0, 8))
        self.bios_target_v = tk.StringVar(value="batocera")
        self.bios_json_v = tk.StringVar(value="")
        row1 = ttk.Frame(bios_lf)
        row1.pack(fill="x", pady=4)
        ttk.Label(row1, text=self._t("lbl_dest")).pack(side="left")
        ttk.Combobox(row1, textvariable=self.bios_target_v, values=["batocera", "pi", "bazzite"], state="readonly", width=14).pack(side="left", padx=6)
        ttk.Label(row1, text=self._t("lbl_bios_json")).pack(side="left", padx=(10, 4))
        ttk.Entry(row1, textvariable=self.bios_json_v, width=38).pack(side="left")
        ttk.Button(row1, text=self._t("btn_browse"), command=lambda: self.bios_json_v.set(filedialog.askopenfilename() or self.bios_json_v.get())).pack(side="left", padx=4)
        ttk.Button(row1, text=self._t("btn_bios_audit"), command=self._run_bios_audit).pack(side="left", padx=6)
        self.bios_out = tk.Text(bios_lf, height=9, wrap="word")
        self.bios_out.pack(fill="both", expand=True, pady=(4, 0))

        sync_lf = ttk.LabelFrame(box, text=self._t("grp_lib_sync"), padding=8)
        sync_lf.pack(fill="both", expand=True)
        s_row = ttk.Frame(sync_lf)
        s_row.pack(fill="x", pady=4)
        ttk.Label(s_row, text=self._t("lbl_target_dest")).pack(side="left")
        self.lib_target_v = tk.StringVar(value="batocera")
        ttk.Combobox(s_row, textvariable=self.lib_target_v, values=["batocera", "pi", "bazzite"], state="readonly", width=14).pack(side="left", padx=6)
        self.lib_del_old_v = tk.BooleanVar(value=True)
        ttk.Checkbutton(s_row, text=self._t("chk_del_old"), variable=self.lib_del_old_v).pack(side="left", padx=10)
        self.btn_lib_scan = ttk.Button(s_row, text=self._t("btn_lib_scan"), command=self._start_library_sync)
        self.btn_lib_scan.pack(side="right", padx=4)
        self.lib_out = tk.Text(sync_lf, height=8, wrap="word")
        self.lib_out.pack(fill="both", expand=True, pady=(4, 0))

        ez_lf = ttk.LabelFrame(box, text=self._t("grp_ez"), padding=8)
        ez_lf.pack(fill="x", pady=(8, 0))
        self.ez_cht_v = tk.StringVar(value="")
        self.ez_rom_v = tk.StringVar(value="")
        self.ez_sd_v = tk.StringVar(value=self.cfg_mgr.cfg["Target_ezflashomega"].get("base_roms_path", ""))
        r_ez1 = ttk.Frame(ez_lf); r_ez1.pack(fill="x", pady=2)
        ttk.Label(r_ez1, text=self._t("lbl_src_cht"), width=18).pack(side="left")
        ttk.Entry(r_ez1, textvariable=self.ez_cht_v).pack(side="left", fill="x", expand=True, padx=4)
        ttk.Button(r_ez1, text=self._t("btn_browse"), command=lambda: self.ez_cht_v.set(filedialog.askopenfilename(filetypes=[("Cheat Files", "*.cht *.clt *.txt"), ("All Files", "*.*")]) or self.ez_cht_v.get())).pack(side="left")

        r_ez2 = ttk.Frame(ez_lf); r_ez2.pack(fill="x", pady=2)
        ttk.Label(r_ez2, text=self._t("lbl_match_gba"), width=18).pack(side="left")
        ttk.Entry(r_ez2, textvariable=self.ez_rom_v).pack(side="left", fill="x", expand=True, padx=4)
        ttk.Button(r_ez2, text=self._t("btn_browse"), command=lambda: self.ez_rom_v.set(filedialog.askopenfilename(filetypes=[("GBA ROM", "*.gba"), ("All Files", "*.*")]) or self.ez_rom_v.get())).pack(side="left")

        r_ez3 = ttk.Frame(ez_lf); r_ez3.pack(fill="x", pady=2)
        ttk.Label(r_ez3, text=self._t("lbl_ez_sd"), width=18).pack(side="left")
        ttk.Entry(r_ez3, textvariable=self.ez_sd_v).pack(side="left", fill="x", expand=True, padx=4)
        ttk.Button(r_ez3, text=self._t("btn_browse"), command=lambda: self.ez_sd_v.set(filedialog.askdirectory() or self.ez_sd_v.get())).pack(side="left", padx=(0, 6))
        ttk.Button(r_ez3, text=self._t("btn_ez_conv"), command=self._run_ezflash_cheat_convert).pack(side="left")

        ps2_lf = ttk.LabelFrame(box, text=self._t("grp_ps2_cht"), padding=8)
        ps2_lf.pack(fill="x", pady=(8, 0))
        self.ps2_cheat_src_v = tk.StringVar(value=r"D:\CHEATS" if pathlib.Path(r"D:\CHEATS").is_dir() else "")
        self.ps2_cheat_dst_v = tk.StringVar(value="batocera")
        self.ps2_cheat_fmt_v = tk.StringVar(value="crc_only")
        self.ps2_cheat_ws_v = tk.BooleanVar(value=True)

        r_ps2_1 = ttk.Frame(ps2_lf); r_ps2_1.pack(fill="x", pady=2)
        ttk.Label(r_ps2_1, text=self._t("lbl_cht_src"), width=18).pack(side="left")
        ttk.Entry(r_ps2_1, textvariable=self.ps2_cheat_src_v).pack(side="left", fill="x", expand=True, padx=4)
        ttk.Button(r_ps2_1, text=self._t("btn_folder"), command=lambda: self.ps2_cheat_src_v.set(filedialog.askdirectory(title="Select PCSX2 Cheats Folder") or self.ps2_cheat_src_v.get())).pack(side="left", padx=(0, 2))
        ttk.Button(r_ps2_1, text=self._t("btn_file"), command=lambda: self.ps2_cheat_src_v.set(filedialog.askopenfilename(title="Select .pnach File", filetypes=[("PCSX2 Cheat", "*.pnach *.txt"), ("All Files", "*.*")]) or self.ps2_cheat_src_v.get())).pack(side="left")

        r_ps2_2 = ttk.Frame(ps2_lf); r_ps2_2.pack(fill="x", pady=2)
        ttk.Label(r_ps2_2, text=self._t("lbl_tgt_fmt"), width=18).pack(side="left")
        ttk.Combobox(r_ps2_2, textvariable=self.ps2_cheat_dst_v, values=["batocera", "pi", "bazzite"], state="readonly", width=12).pack(side="left", padx=4)
        ttk.Radiobutton(r_ps2_2, text="<CRC>.pnach (Standard)", variable=self.ps2_cheat_fmt_v, value="crc_only").pack(side="left", padx=6)
        ttk.Radiobutton(r_ps2_2, text="<SERIAL>_<CRC>.pnach", variable=self.ps2_cheat_fmt_v, value="serial_crc").pack(side="left", padx=6)
        ttk.Checkbutton(r_ps2_2, text=self._t("chk_ws"), variable=self.ps2_cheat_ws_v).pack(side="left", padx=6)
        ttk.Button(r_ps2_2, text=self._t("btn_ps2_inst"), command=self._run_pcsx2_cheat_install).pack(side="right")

        dat_lf = ttk.LabelFrame(box, text=self._t("grp_dat"), padding=8)
        dat_lf.pack(fill="x", pady=(8, 0))
        self.dat_file_v = tk.StringVar(value="")
        self.dat_target_v = tk.StringVar(value="")
        self.dat_decomp_chd_v = tk.BooleanVar(value=False)
        self.dat_dry_run_v = tk.BooleanVar(value=True)

        r_dat1 = ttk.Frame(dat_lf); r_dat1.pack(fill="x", pady=2)
        ttk.Label(r_dat1, text=self._t("lbl_dat_xml"), width=18).pack(side="left")
        ttk.Entry(r_dat1, textvariable=self.dat_file_v).pack(side="left", fill="x", expand=True, padx=4)
        ttk.Button(r_dat1, text=self._t("btn_browse_dat"), command=lambda: self.dat_file_v.set(filedialog.askopenfilename(title="Select No-Intro / Redump .dat File", filetypes=[("DAT / XML Files", "*.dat *.xml"), ("All Files", "*.*")]) or self.dat_file_v.get())).pack(side="left")

        r_dat2 = ttk.Frame(dat_lf); r_dat2.pack(fill="x", pady=2)
        ttk.Label(r_dat2, text=self._t("lbl_rom_chd"), width=18).pack(side="left")
        ttk.Entry(r_dat2, textvariable=self.dat_target_v).pack(side="left", fill="x", expand=True, padx=4)
        ttk.Button(r_dat2, text=self._t("btn_folder"), command=lambda: self.dat_target_v.set(filedialog.askdirectory(title="Select Folder to Verify & Rename") or self.dat_target_v.get())).pack(side="left", padx=(0, 2))
        ttk.Button(r_dat2, text=self._t("btn_file"), command=lambda: self.dat_target_v.set(filedialog.askopenfilename(title="Select CHD / Archive / ROM File") or self.dat_target_v.get())).pack(side="left")

        r_dat3 = ttk.Frame(dat_lf); r_dat3.pack(fill="x", pady=2)
        ttk.Checkbutton(r_dat3, text=self._t("chk_keep_decomp"), variable=self.dat_decomp_chd_v).pack(side="left", padx=(0, 10))
        ttk.Checkbutton(r_dat3, text=self._t("chk_dry_run"), variable=self.dat_dry_run_v).pack(side="left")
        ttk.Button(r_dat3, text=self._t("btn_dat_run"), command=self._run_dat_verify_rename).pack(side="right")

    def _build_about_tab(self):
        box = ttk.Frame(self.tab_about, padding=16)
        box.pack(fill="both", expand=True)
        ver_tag = f" (Build: {BUILD_COMMIT[:7]})" if BUILD_COMMIT else " (Source Mode)"
        info = (
            f"RomSyncStudio{ver_tag} - Portable Cross-Platform ROM Converter & Multi-Target Sync\n"
            "Supports Windows, Linux, and macOS (x86_64 & ARM64).\n"
            "Targets: Batocera, Raspberry Pi, Bazzite, and EZ-Flash Omega / Definitive Edition.\n\n"
            "Third-Party Converter Credits:\n"
            "  * 7-Zip (7z) - Igor Pavlov (GNU LGPL-2.1+)\n"
            "  * chdman - MAMEdev Team (GPL-2.0 / BSD-3-Clause)\n"
            "  * DolphinTool - Dolphin Emulator Project (GPL-2.0+)\n"
            "  * maxcso - Unknown W. Brackets (ISC License)\n"
            "  * zarchive - Exzap (MIT License)\n"
            "  * XGDTool - Ashnar2602 | extract-xiso - XboxDev | BigPEmu - Rich Whitehouse"
        )
        ttk.Label(box, text=info, justify="left").pack(anchor="w", pady=(0, 12))

        lang_frame = ttk.LabelFrame(box, text=self._t("grp_lang"), padding=10)
        lang_frame.pack(fill="x", pady=(0, 12))
        ttk.Label(lang_frame, text=self._t("lbl_lang")).pack(side="left", padx=(0, 8))
        cur_lang = self.cfg_mgr.cfg["General"].get("Language", "en").strip().lower()
        cur_lang_lbl = next((lbl for c, lbl in LANG_CHOICES if c == cur_lang), "English")
        self.lang_combo_v = tk.StringVar(value=cur_lang_lbl)
        lang_cb = ttk.Combobox(lang_frame, textvariable=self.lang_combo_v, values=[lbl for _, lbl in LANG_CHOICES], state="readonly", width=22)
        lang_cb.pack(side="left")
        lang_cb.bind("<<ComboboxSelected>>", self._on_language_change)

        upd_frame = ttk.LabelFrame(box, text=self._t("grp_updates"), padding=10)
        upd_frame.pack(fill="x", pady=(0, 12))
        auto_val = self.cfg_mgr.cfg["General"].get("AutoCheckUpdates", "True").strip().lower() in ("1", "true", "yes", "on")
        self.auto_update_v = tk.BooleanVar(value=auto_val)
        ttk.Checkbutton(upd_frame, text=self._t("chk_auto_upd"), variable=self.auto_update_v, command=self._toggle_auto_update).pack(anchor="w", pady=(0, 8))

        btn_row = ttk.Frame(upd_frame)
        btn_row.pack(fill="x")
        cur_v = BUILD_COMMIT[:7] if BUILD_COMMIT else (self.cfg_mgr.cfg["General"].get("InstalledCommit", "")[:7] or "local source")
        self.update_status_v = tk.StringVar(value=f"Current version: {cur_v}")
        ttk.Button(btn_row, text=self._t("btn_chk_upd"), command=lambda: self._check_updates_async(manual=True)).pack(side="left", padx=(0, 10))
        ttk.Label(btn_row, textvariable=self.update_status_v).pack(side="left")

        about_btns = ttk.Frame(box)
        about_btns.pack(anchor="w")
        ttk.Button(about_btns, text=self._t("btn_user_guide"), command=self._open_user_guide).pack(side="left", padx=(0, 8))
        ttk.Button(about_btns, text=self._t("btn_export_py"), command=self._export_source).pack(side="left")

    def _open_user_guide(self):
        import webbrowser
        lang = self.cfg_mgr.cfg["General"].get("Language", "en").strip().lower()
        base = pathlib.Path(getattr(sys, "_MEIPASS", pathlib.Path(__file__).resolve().parent))
        cand = base / "docs" / f"USER_GUIDE_{lang}.html"
        if cand.exists():
            webbrowser.open(cand.as_uri())
        elif lang != "en" and not getattr(sys, "frozen", False):
            webbrowser.open(f"https://github.com/{GITHUB_REPO}/blob/main/docs/USER_GUIDE_{lang}.html")
        elif (base / "USER_GUIDE.html").exists():
            webbrowser.open((base / "USER_GUIDE.html").as_uri())
        else:
            webbrowser.open(f"https://github.com/{GITHUB_REPO}#readme")

    def _export_source(self):
        dest = filedialog.asksaveasfilename(defaultextension=".py", initialfile="RomSyncStudio_export.py", filetypes=[("Python Script", "*.py")])
        if not dest:
            return
        src_file = pathlib.Path(__file__).resolve()
        if src_file.exists() and src_file.suffix.lower() == ".py":
            shutil.copy2(src_file, dest)
            messagebox.showinfo("Export Complete", f"Source code exported to:\n{dest}")
        else:
            messagebox.showwarning("Packaged Binary", "Run from the .py script directly to copy source, or keep RomSyncStudio.py alongside the executable.")

    def _toggle_auto_update(self):
        self.cfg_mgr.cfg["General"]["AutoCheckUpdates"] = "True" if self.auto_update_v.get() else "False"
        self.cfg_mgr.save()

    def _get_platform_asset_name(self) -> str:
        sys_name = platform.system().lower()
        arch = platform.machine().lower()
        is_arm = ("arm" in arch) or ("aarch64" in arch)
        if sys_name.startswith("win"):
            return "RomSyncStudio-Windows-x64.exe"
        elif sys_name == "darwin":
            return "RomSyncStudio-macOS-ARM64" if is_arm else "RomSyncStudio-macOS-Intel"
        return "RomSyncStudio-Linux-ARM64" if is_arm else "RomSyncStudio-Linux-x64"

    def _check_updates_startup(self):
        if self.cfg_mgr.cfg["General"].get("AutoCheckUpdates", "True").strip().lower() in ("1", "true", "yes", "on"):
            self._check_updates_async(manual=False)

    def _check_updates_async(self, manual: bool = False):
        if manual:
            self.update_status_v.set("Checking GitHub for updates...")
        threading.Thread(target=self._check_updates_worker, args=(manual,), daemon=True).start()

    def _check_updates_worker(self, manual: bool = False):
        import urllib.request, json
        try:
            req = urllib.request.Request(f"https://api.github.com/repos/{GITHUB_REPO}/commits/main", headers={"User-Agent": "RomSyncStudio-Updater"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                cdata = json.loads(resp.read().decode("utf-8", errors="replace"))
            remote_sha = str(cdata.get("sha", "")).strip()
            remote_msg = str(cdata.get("commit", {}).get("message", "")).splitlines()[0] if cdata.get("commit") else ""
            if not remote_sha:
                raise RuntimeError("Empty commit SHA returned from GitHub.")

            local_sha = (BUILD_COMMIT or self.cfg_mgr.cfg["General"].get("InstalledCommit", "")).strip()
            if not local_sha and not getattr(sys, "frozen", False):
                self.cfg_mgr.cfg["General"]["InstalledCommit"] = remote_sha
                self.cfg_mgr.save()
                if manual:
                    self.after(0, lambda: self.update_status_v.set(f"Up to date ({remote_sha[:7]})"))
                    self.after(0, lambda: messagebox.showinfo("Up to Date", f"RomSyncStudio is up to date ({remote_sha[:7]})."))
                return

            if local_sha and remote_sha.startswith(local_sha[:12]):
                if manual:
                    self.after(0, lambda: self.update_status_v.set(f"Up to date ({remote_sha[:7]})"))
                    self.after(0, lambda: messagebox.showinfo("Up to Date", f"RomSyncStudio is already on the latest version ({remote_sha[:7]})."))
                return

            is_frozen = bool(getattr(sys, "frozen", False))
            asset_name = self._get_platform_asset_name()
            download_url = ""
            if is_frozen:
                rreq = urllib.request.Request(f"https://api.github.com/repos/{GITHUB_REPO}/releases/tags/latest", headers={"User-Agent": "RomSyncStudio-Updater"})
                with urllib.request.urlopen(rreq, timeout=8) as rresp:
                    rdata = json.loads(rresp.read().decode("utf-8", errors="replace"))
                rel_sha = str(rdata.get("target_commitish", "")).strip()
                if not rel_sha or rel_sha.startswith(remote_sha[:12]):
                    for asset in rdata.get("assets", []):
                        if asset.get("name") == asset_name:
                            download_url = asset.get("browser_download_url", "")
                            break
                if not download_url:
                    if manual:
                        self.after(0, lambda: self.update_status_v.set("New build compiling on GitHub Actions..."))
                        self.after(0, lambda: messagebox.showinfo("Build In Progress", f"Commit {remote_sha[:7]} is live, and {asset_name} is still building. Try again in 2 minutes."))
                    return
            else:
                download_url = f"https://raw.githubusercontent.com/{GITHUB_REPO}/main/RomSyncStudio.py"

            self.after(0, lambda: self.update_status_v.set(f"Update available: {remote_sha[:7]}"))
            self.after(0, lambda: self._prompt_install_update(remote_sha, remote_msg, download_url, is_frozen))
        except Exception as e:
            self.log(f"[UPDATER] Check failed: {e}")
            if manual:
                self.after(0, lambda: self.update_status_v.set("Update check failed."))
                self.after(0, lambda: messagebox.showerror("Update Check Failed", f"Could not check GitHub for updates:\n{e}"))

    def _prompt_install_update(self, remote_sha: str, remote_msg: str, download_url: str, is_frozen: bool):
        cur_label = (BUILD_COMMIT or self.cfg_mgr.cfg["General"].get("InstalledCommit", "unknown"))[:7]
        if not messagebox.askyesno("Update Available", f"A new version of RomSyncStudio is available!\n\nCurrent: {cur_label}\nLatest:  {remote_sha[:7]} - {remote_msg}\n\nDownload and install automatically now? (RomSyncStudio will restart)"):
            return
        self.update_status_v.set(f"Downloading update {remote_sha[:7]}...")
        self.status_var.set(f"Downloading RomSyncStudio update ({remote_sha[:7]})...")
        threading.Thread(target=self._download_and_apply_update, args=(remote_sha, download_url, is_frozen), daemon=True).start()

    def _download_and_apply_update(self, remote_sha: str, download_url: str, is_frozen: bool):
        import urllib.request
        try:
            req = urllib.request.Request(download_url, headers={"User-Agent": "RomSyncStudio-Updater"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                payload = resp.read()
            if len(payload) < (1_000_000 if is_frozen else 20_000):
                raise RuntimeError(f"Downloaded payload too small ({len(payload)} bytes).")

            self.cfg_mgr.cfg["General"]["InstalledCommit"] = remote_sha
            self.cfg_mgr.save()

            if is_frozen:
                target_exe = pathlib.Path(sys.executable).resolve()
                new_exe = target_exe.with_name(target_exe.name + ".new")
                bak_exe = target_exe.with_name(target_exe.stem + ".bak" + target_exe.suffix)
                new_exe.write_bytes(payload)
                if os.name == "nt":
                    pid = os.getpid()
                    ps_cmd = f"while (Get-Process -Id {pid} -ErrorAction SilentlyContinue) {{ Start-Sleep -Milliseconds 300 }}; if (Test-Path '{bak_exe}') {{ Remove-Item -Force '{bak_exe}' -ErrorAction SilentlyContinue }}; Move-Item -Force '{target_exe}' '{bak_exe}'; Move-Item -Force '{new_exe}' '{target_exe}'; Start-Process -FilePath '{target_exe}'"
                    subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps_cmd], creationflags=getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NO_WINDOW", 0))
                    self.after(0, self.destroy)
                else:
                    os.chmod(new_exe, 0o755)
                    if bak_exe.exists():
                        bak_exe.unlink()
                    shutil.copy2(target_exe, bak_exe)
                    os.replace(new_exe, target_exe)
                    os.execv(str(target_exe), [str(target_exe)] + sys.argv[1:])
            else:
                target_py = pathlib.Path(__file__).resolve()
                shutil.copy2(target_py, target_py.with_name(target_py.stem + ".bak.py"))
                target_py.write_bytes(payload)
                os.execv(sys.executable, [sys.executable, str(target_py)] + sys.argv[1:])
        except Exception as e:
            self.log(f"[UPDATER] Install failed: {e}")
            self.after(0, lambda: self.update_status_v.set("Update failed."))
            self.after(0, lambda: messagebox.showerror("Update Failed", f"Could not apply update:\n{e}"))

    def _browse_source_folder(self, sys_id: str, var: tk.StringVar):
        chosen = filedialog.askdirectory(title=f"Select Source Folder for {sys_id}")
        if not chosen:
            return
        meta = SYSTEM_CATALOG[sys_id]
        p_obj = pathlib.Path(chosen)
        if meta["kind"] == "cart" and p_obj.name.lower() != "new":
            existing_new = next((d for d in p_obj.iterdir() if d.is_dir() and d.name.lower() == "new"), None) if p_obj.exists() else None
            if existing_new is not None:
                chosen = str(existing_new)
            elif messagebox.askyesno(
                "Create NEW Subfolder?",
                f"Create and use a 'NEW' subfolder inside:\n{chosen}\n\n"
                f"Ã¢â‚¬Â¢ Yes = Creates '{p_obj / 'NEW'}' and sets it as the source\n"
                f"Ã¢â‚¬Â¢ No = Uses '{chosen}' directly",
            ):
                new_dir = p_obj / "NEW"
                new_dir.mkdir(parents=True, exist_ok=True)
                chosen = str(new_dir)
        var.set(chosen)

    def _autodetect_single_source(self, sys_id: str):
        meta = SYSTEM_CATALOG[sys_id]
        base_candidates = []
        cur = self.src_path_vars[sys_id].get().strip()
        if cur:
            cp = pathlib.Path(cur)
            sys_root = cp.parent if cp.name.lower() == "new" else cp
            if sys_root.parent.is_dir():
                base_candidates.append(sys_root.parent)
        for v in self.src_path_vars.values():
            val = v.get().strip()
            if val:
                vp = pathlib.Path(val)
                s_dir = vp.parent if vp.name.lower() == "new" else vp
                if s_dir.parent.is_dir() and s_dir.parent not in base_candidates:
                    base_candidates.append(s_dir.parent)
        for fallback in (pathlib.Path(r"D:\ROMS"), pathlib.Path.home() / "Downloads" / "roms", pathlib.Path.home() / "ROMs"):
            if fallback.is_dir() and fallback not in base_candidates:
                base_candidates.append(fallback)
        names = [sys_id] + [k for k, v in FOLDER_ALIASES.items() if v == sys_id and k != sys_id] + [f"atari{sys_id}"]
        found_sub = None
        for bp in base_candidates:
            for nm in names:
                cand = next((d for d in bp.iterdir() if d.is_dir() and d.name.lower() == nm.lower()), None)
                if cand is not None:
                    found_sub = cand
                    break
            if found_sub is not None:
                break
        if found_sub is None:
            picked = filedialog.askdirectory(title=f"Select Base ROMs Folder to Auto-Detect '{sys_id}'")
            if not picked:
                return
            bp = pathlib.Path(picked)
            for nm in names:
                cand = next((d for d in bp.iterdir() if d.is_dir() and d.name.lower() == nm.lower()), None)
                if cand is not None:
                    found_sub = cand
                    break
        if found_sub is None:
            messagebox.showwarning("Not Found", f"Could not find a source folder for '{sys_id}'.")
            return
        new_sub = next((d for d in found_sub.iterdir() if d.is_dir() and d.name.lower() == "new"), None)
        chosen = new_sub if (meta["kind"] == "cart" and new_sub is not None) else found_sub
        self.src_path_vars[sys_id].set(str(chosen))
        for ep in meta.get("extra_paths", []):
            ep_sub = next((d for d in found_sub.iterdir() if d.is_dir() and ep.split("_")[0] in d.name.lower()), None)
            if ep_sub:
                self.extra_src_vars[f"{sys_id}.{ep}"].set(str(ep_sub))
        messagebox.showinfo("Source Auto-Detected", f"Set '{sys_id}' source to:\n{chosen}")

    def _autodetect_single_dest(self, t_key: str, sys_id: str):
        ui = self.dest_ui[t_key]
        base_str = ui["base"].get().strip()
        if not base_str:
            messagebox.showwarning("Missing Base Path", f"Set Base ROMs Path for {t_key.upper()} first.")
            return
        preset_meta = TARGET_PRESETS[t_key].get(ui["preset"].get(), {"aliases": {}})
        mapped_sys = preset_meta["aliases"].get(sys_id, sys_id)
        if preset_meta.get("folder_case") == "upper":
            mapped_sys = mapped_sys.upper()
        sep = "\\" if ("\\" in base_str and "/" not in base_str) else "/"
        cand_path = f"{base_str.rstrip('/\\')}{sep}{mapped_sys}"
        exists = False
        if ui["mode"].get() == "SSH/SCP":
            t_cfg = {"mode": "SSH/SCP", "ssh_host": ui["host"].get().strip(), "ssh_user": ui["user"].get().strip(), "ssh_port": ui["port"].get().strip() or "22", "ssh_key": ui["key"].get().strip()}
            res = run_ssh_bash(t_cfg, f'[ -d "{cand_path}" ] && echo "YES"')
            exists = "YES" in (res.stdout or "")
        else:
            exists = pathlib.Path(cand_path).is_dir()
        ui["dirs"][sys_id].set(cand_path)
        status = "Verified existing folder" if exists else "Path populated (will be created on first sync)"
        messagebox.showinfo("Destination Auto-Detected", f"{status}:\n{cand_path}")

    def _autodetect_sources(self):
        base = filedialog.askdirectory(title="Select Base Source ROMs Folder")
        if not base:
            return
        create_new = messagebox.askyesno(
            "Create NEW Subfolders?",
            "Create 'NEW' subfolders inside cartridge and home computer system folders that do not already have one?\n\n"
            "Ã¢â‚¬Â¢ Yes = Creates <system>\\NEW where missing (skips folders that already have NEW; leaves disc systems in root)\n"
            "Ã¢â‚¬Â¢ No = Uses existing folders only",
        )
        base_p = pathlib.Path(base)
        matched = 0
        for sub in sorted(base_p.iterdir()):
            if not sub.is_dir():
                continue
            low = sub.name.lower()
            sys_id = low if low in SYSTEM_CATALOG else FOLDER_ALIASES.get(low)
            if not sys_id:
                continue
            meta = SYSTEM_CATALOG[sys_id]
            new_sub = next((d for d in sub.iterdir() if d.is_dir() and d.name.lower() == "new"), None)
            if meta["kind"] == "cart":
                if new_sub is None and create_new:
                    new_sub = sub / "NEW"
                    new_sub.mkdir(parents=True, exist_ok=True)
                chosen = new_sub if new_sub is not None else sub
            else:
                chosen = sub
            self.src_path_vars[sys_id].set(str(chosen))
            matched += 1
            for ep in meta.get("extra_paths", []):
                ep_sub = next((d for d in sub.iterdir() if d.is_dir() and ep.split("_")[0] in d.name.lower()), None)
                if ep_sub:
                    self.extra_src_vars[f"{sys_id}.{ep}"].set(str(ep_sub))
        messagebox.showinfo("Source Auto-Detect", f"Detected {matched} system folder(s) inside:\n{base}\n\nClick 'Save Sources & Systems' to keep changes.")

    def _autodetect_dest(self, t_key: str):
        ui = self.dest_ui[t_key]
        base_str = ui["base"].get().strip()
        if not base_str and ui["mode"].get() == "Local/SMB":
            picked = filedialog.askdirectory(title=f"Select Base Destination ROMs Folder ({t_key.upper()})")
            if not picked:
                return
            base_str = picked
            ui["base"].set(base_str)
        if not base_str:
            messagebox.showwarning("Missing Path", "Enter or browse to the Base ROMs Path first.")
            return
        found_dirs = set()
        if ui["mode"].get() == "SSH/SCP":
            t_cfg = {"mode": "SSH/SCP", "ssh_host": ui["host"].get().strip(), "ssh_user": ui["user"].get().strip(), "ssh_port": ui["port"].get().strip() or "22", "ssh_key": ui["key"].get().strip()}
            res = run_ssh_bash(t_cfg, f'ls -1 "{base_str}" 2>/dev/null')
            found_dirs = {line.strip().lower() for line in (res.stdout or "").splitlines() if line.strip()}
            parent_dir = str(pathlib.PurePosixPath(base_str).parent)
            bios_chk = run_ssh_bash(t_cfg, f'[ -d "{parent_dir}/bios" ] && echo "YES"')
            if "YES" in (bios_chk.stdout or "") and not ui["bios"].get().strip():
                ui["bios"].set(f"{parent_dir}/bios")
        else:
            bp = pathlib.Path(base_str)
            if not bp.is_dir():
                messagebox.showwarning("Not Found", f"Folder does not exist:\n{base_str}")
                return
            found_dirs = {d.name.lower() for d in bp.iterdir() if d.is_dir()}
            sib_bios = bp.parent / "bios"
            if sib_bios.is_dir() and not ui["bios"].get().strip():
                ui["bios"].set(str(sib_bios))
        if t_key == "pi" and ("genesis" in found_dirs or "tg16" in found_dirs):
            ui["preset"].set("Raspberry Pi - RetroPie")
        elif t_key == "bazzite" and ("gc" in found_dirs or "genesis" in found_dirs):
            ui["preset"].set("Bazzite - EmuDeck")
        matched_sys = sum(1 for d in found_dirs if d in SYSTEM_CATALOG or d in FOLDER_ALIASES)
        messagebox.showinfo("Destination Auto-Detect", f"Verified destination and found {matched_sys} matching system folder(s).\nPreset: {ui['preset'].get()}\n\nClick 'Save Destination Settings' to keep changes.")

    def _load_ref_preset(self):
        self.cfg_mgr.apply_reference_layout()
        for s, v in self.src_path_vars.items():
            v.set(self.cfg_mgr.cfg["Sources"].get(s, ""))
        messagebox.showinfo("Preset Loaded", "Reference layout applied and configuration backed up.")

    def _save_sources(self):
        changed_paths = False
        for s in SYSTEM_CATALOG:
            self.cfg_mgr.cfg["SystemsEnabled"][s] = "true" if self.src_enabled_vars[s].get() else "false"
            new_p = self.src_path_vars[s].get().strip()
            if new_p != self.cfg_mgr.cfg["Sources"].get(s, ""):
                changed_paths = True
            self.cfg_mgr.cfg["Sources"][s] = new_p
        for k, v in self.extra_src_vars.items():
            if v.get().strip() != self.cfg_mgr.cfg["ExtraSources"].get(k, ""):
                changed_paths = True
            self.cfg_mgr.cfg["ExtraSources"][k] = v.get().strip()
        self.cfg_mgr.save(backup_reason="rom_path_updated" if changed_paths else None)
        messagebox.showinfo("Saved", "Sources and enabled systems saved.")

    def _save_dests(self):
        for t_key, ui in self.dest_ui.items():
            sec = f"Target_{t_key}"
            self.cfg_mgr.cfg[sec]["preset"] = ui["preset"].get()
            self.cfg_mgr.cfg[sec]["mode"] = ui["mode"].get()
            self.cfg_mgr.cfg[sec]["base_roms_path"] = ui["base"].get().strip()
            self.cfg_mgr.cfg[sec]["bios_path"] = ui["bios"].get().strip()
            self.cfg_mgr.cfg[sec]["medium"] = ui["medium"].get()
            self.cfg_mgr.cfg[sec]["ssh_host"] = ui["host"].get().strip()
            self.cfg_mgr.cfg[sec]["ssh_user"] = ui["user"].get().strip()
            self.cfg_mgr.cfg[sec]["ssh_port"] = ui["port"].get().strip() or "22"
            self.cfg_mgr.cfg[sec]["ssh_key"] = ui["key"].get().strip()
            for s, fv in ui["fmts"].items():
                self.cfg_mgr.cfg[sec][f"fmt.{s}"] = fv.get()
            for s, dv in ui["dirs"].items():
                self.cfg_mgr.cfg[sec][f"dir.{s}"] = dv.get().strip()
            for k, edv in ui["extras"].items():
                self.cfg_mgr.cfg[sec][f"extra.{k}"] = edv.get().strip()
        self.cfg_mgr.save(backup_reason="destinations_updated")
        messagebox.showinfo("Saved", "Destination settings and format selections saved.")

    def _rescan_tools(self):
        found_count = 0
        for k, v in self.tool_vars.items():
            detected = detect_tool_path(k)
            if detected:
                v.set(detected)
                found_count += 1
        messagebox.showinfo("Rescan Complete", f"Detected {found_count} of {len(self.tool_vars)} converter(s).\nClick 'Save Converter Paths' to keep changes.")

    def _save_tools(self):
        for k, v in self.tool_vars.items():
            self.cfg_mgr.cfg["Tools"][k] = v.get().strip()
        self.cfg_mgr.cfg["General"]["bigpemu_keys"] = self.bp_keys_var.get().strip()
        self.cfg_mgr.save()
        messagebox.showinfo("Saved", "Converter paths saved.")

    def _lib_log(self, msg: str):
        self.after(0, lambda: (self.lib_out.insert("end", msg + "\n"), self.lib_out.see("end")))

    def _start_library_sync(self):
        t_key = self.lib_target_v.get()
        t_cfg = dict(self.cfg_mgr.cfg[f"Target_{t_key}"])
        if not t_cfg.get("base_roms_path", "").strip():
            messagebox.showwarning("Missing Destination", f"Configure Base ROMs Path for {t_key.upper()} in tab '2. Destinations & Formats' first.")
            return
        self.lib_out.delete("1.0", "end")
        self.btn_lib_scan.config(state="disabled")
        threading.Thread(target=self._run_library_sync_worker, args=(t_key, t_cfg, self.lib_del_old_v.get()), daemon=True).start()

    def _run_library_sync_worker(self, t_key: str, t_cfg: dict, del_old: bool):
        skip_dirs = {"new", "images", "videos", "manuals", "imgs", "patch", "patches"}
        skip_exts = {".txt", ".xml", ".png", ".jpg", ".jpeg", ".pdf", ".nfo", ".dat", ".bak", ".py", ".pyw", ".ps1", ".bat", ".cmd", ".exe", ".dll", ".ini", ".cfg", ".log", ".db"}
        raw_arch_exts = {".7z", ".rar"}
        try:
            preset_meta = TARGET_PRESETS[t_key].get(t_cfg.get("preset", ""), {"aliases": {}, "m3u_style": "hidden_folder"})
            plan = []
            total_new = 0
            total_upg = 0

            for sys_id, meta in SYSTEM_CATALOG.items():
                if not self.cfg_mgr.cfg["SystemsEnabled"].getboolean(sys_id, True):
                    continue
                src_str = self.cfg_mgr.cfg["Sources"].get(sys_id, "").strip()
                if not src_str:
                    continue
                src_p = pathlib.Path(src_str)
                base_sys_dir = src_p.parent if src_p.name.lower() == "new" else src_p
                if not base_sys_dir.is_dir():
                    continue

                candidates = []
                for item in sorted(base_sys_dir.iterdir()):
                    if item.name.startswith((".", "_")):
                        continue
                    if item.is_dir():
                        if item.name.lower() in skip_dirs:
                            continue
                        if item.suffix.lower() in {".m3u", ".ps3", ".pc"} or sys_id in {"wiiu", "ps3"}:
                            candidates.append(item)
                        continue
                    ext = item.suffix.lower()
                    if ext in skip_exts:
                        continue
                    if meta["kind"] == "disc" and ext in raw_arch_exts:
                        continue
                    candidates.append(item)

                if not candidates:
                    continue

                self._lib_log(f"[SCAN] {sys_id}: checking {len(candidates)} local item(s) against {t_key.upper()}...")
                mapped_sys = preset_meta["aliases"].get(sys_id, sys_id)
                dst_sys_dir = t_cfg.get(f"dir.{sys_id}", "").strip() or f"{t_cfg['base_roms_path'].rstrip('/\\')}/{mapped_sys}"
                inv = scan_destination_inventory(t_cfg, dst_sys_dir)
                brand_new, _dupes, upgrades = classify_transfers(candidates, inv)
                if brand_new or upgrades:
                    plan.append((sys_id, mapped_sys, dst_sys_dir, brand_new, upgrades))
                    total_new += len(brand_new)
                    total_upg += len(upgrades)
                    self._lib_log(f"  -> {sys_id}: {len(brand_new)} missing, {len(upgrades)} newer version(s)")

            if not plan:
                self._lib_log("\nAll enabled local base libraries are already in sync with " + t_key.upper() + "!")
                return

            summary_lines = [f"Found {total_new} missing ROM(s) and {total_upg} newer version(s) to sync to {t_key.upper()}:\n"]
            for sys_id, mapped_sys, _, bnew, upgs in plan:
                summary_lines.append(f"[{sys_id} -> {mapped_sys}] +{len(bnew)} new, ^{len(upgs)} upgrade(s)")
                for f in bnew[:5]:
                    summary_lines.append(f"   + {f.name}")
                if len(bnew) > 5:
                    summary_lines.append(f"   ... and {len(bnew) - 5} more")
                for f, olds in upgs[:5]:
                    summary_lines.append(f"   ^ {f.name} (replaces {', '.join(olds)})")

            ev = threading.Event()
            ans = {"ok": False}
            def confirm_sync():
                ans["ok"] = messagebox.askyesno(
                    f"Sync {total_new + total_upg} ROM(s) to {t_key.upper()}?",
                    "\n".join(summary_lines[:28]) + ("\n..." if len(summary_lines) > 28 else "") + "\n\nProceed with transfer?",
                )
                ev.set()
            self.after(0, confirm_sync)
            ev.wait()

            if not ans["ok"]:
                self._lib_log("\nLibrary sync cancelled by user.")
                return

            med = detect_storage_medium(t_cfg.get("base_roms_path", ""), t_cfg.get("mode", "Local/SMB")) if t_cfg.get("medium") == "Auto" else t_cfg.get("medium", "External HDD")
            pacing = MEDIUM_PACING[med]
            self._lib_log(f"\n[TRANSFER START] Target={t_key.upper()} | Medium={med}")
            copied = 0
            errors = 0

            for sys_id, mapped_sys, dst_sys_dir, bnew, upgs in plan:
                extra_dirs = set()
                for f in list(bnew) + [u[0] for u in upgs]:
                    if f.suffix.lower() == ".m3u" and f.is_file():
                        for line in f.read_text(encoding="utf-8", errors="ignore").splitlines():
                            rel = line.strip().replace("\\", "/")
                            if "/" in rel:
                                sub_folder = f.parent / rel.split("/")[0]
                                if sub_folder.is_dir():
                                    extra_dirs.add(sub_folder)

                for d in sorted(extra_dirs):
                    self._lib_log(f"[SYNC DIR] {mapped_sys}/{d.name}")
                    if not transfer_item(t_cfg, d, dst_sys_dir, pacing):
                        errors += 1
                        self._lib_log(f"[ERROR] Failed copying companion folder {d.name}")

                queue = list(bnew) + [f for f, _ in upgs]
                for item in queue:
                    if transfer_item(t_cfg, item, dst_sys_dir, pacing):
                        copied += 1
                        self._lib_log(f"[OK] {mapped_sys}: {item.name}")
                    else:
                        errors += 1
                        self._lib_log(f"[ERROR] Failed transferring {mapped_sys}/{item.name}")

                if del_old and upgs:
                    old_rels = [r for _, rlist in upgs for r in rlist]
                    delete_remote_old_files(t_cfg, dst_sys_dir, old_rels)
                    self._lib_log(f"[CLEANED] Removed {len(old_rels)} superseded file(s) in {mapped_sys}")

                time.sleep(pacing["batch_pause_s"])

            self._lib_log(f"\n[SYNC COMPLETE] Copied {copied} item(s) to {t_key.upper()} ({errors} error(s)).")
        finally:
            self.after(0, lambda: self.btn_lib_scan.config(state="normal"))


    def _run_ezflash_cheat_convert(self):
        cht_p = pathlib.Path(self.ez_cht_v.get().strip()) if self.ez_cht_v.get().strip() else None
        rom_p = pathlib.Path(self.ez_rom_v.get().strip()) if self.ez_rom_v.get().strip() else None
        sd_str = self.ez_sd_v.get().strip() or self.cfg_mgr.cfg["Target_ezflashomega"].get("base_roms_path", "").strip()
        if not cht_p or not cht_p.is_file():
            messagebox.showwarning("Missing Cheat File", "Select a source .cht file first.")
            return
        if not sd_str:
            messagebox.showwarning("Missing SD Root", "Select your EZ-Flash Omega SD card root folder first.")
            return
        sd_p = pathlib.Path(sd_str)
        out = convert_and_stage_ezflash_cheat(cht_p, sd_p, gba_rom_path=rom_p, cheat_lib_dir=(sd_p / "CHEAT"), log_fn=self.log)
        if out:
            messagebox.showinfo("Cheat Installed", f"Converted and saved EZ-Flash Omega cheat to:\n{out}")
        else:
            messagebox.showerror("Failed", "Could not convert cheat file.")

    def _run_pcsx2_cheat_install(self):
        src_str = self.ps2_cheat_src_v.get().strip()
        if not src_str or not pathlib.Path(src_str).exists():
            messagebox.showwarning("Missing Source", "Select a source .pnach file or cheats folder first.")
            return
        t_key = self.ps2_cheat_dst_v.get()
        t_cfg = dict(self.cfg_mgr.cfg[f"Target_{t_key}"])
        if not t_cfg.get("base_roms_path", "").strip():
            messagebox.showwarning("Missing Destination", f"Configure Base ROMs Path for {t_key.upper()} in tab '2. Destinations & Formats' first.")
            return
        src_p = pathlib.Path(src_str)
        style = self.ps2_cheat_fmt_v.get()
        inc_ws = self.ps2_cheat_ws_v.get()
        def worker():
            try:
                cnt, dupes = convert_and_stage_pcsx2_cheats(src_p, t_cfg, naming_style=style, include_ws_ni=inc_ws, log_fn=self.log)
                self.after(0, lambda: messagebox.showinfo(
                    "PCSX2 Cheats Installed",
                    f"Merged, renamed, and installed {cnt} unique game .pnach file(s) to {t_key.upper()} (cheats/ps2/)!\n"
                    f"Duplicate patch lines removed: {dupes}",
                ))
            except Exception as exc:
                self.after(0, lambda: messagebox.showerror("PCSX2 Cheat Error", f"Failed installing PCSX2 cheats:\n{exc}"))
        threading.Thread(target=worker, daemon=True).start()

    def _run_dat_verify_rename(self):
        dat_str = self.dat_file_v.get().strip()
        tgt_str = self.dat_target_v.get().strip()
        if not dat_str or not pathlib.Path(dat_str).is_file():
            messagebox.showwarning("Missing DAT File", "Select a valid No-Intro or Redump .dat XML file first.")
            return
        if not tgt_str or not pathlib.Path(tgt_str).exists():
            messagebox.showwarning("Missing Target", "Select a .chd/.zip/ROM file or folder to verify first.")
            return
        dat_p, tgt_p = pathlib.Path(dat_str), pathlib.Path(tgt_str)
        keep_decomp, dry, tools = self.dat_decomp_chd_v.get(), self.dat_dry_run_v.get(), self.get_tools()
        self.bios_out.delete("1.0", "end")
        self.bios_out.insert("end", f"Running DAT audit on {tgt_p.name} against {dat_p.name}...\nPlease wait (decompressing CHDs and hashing files)...\n")

        def worker():
            try:
                report = run_dat_audit_and_rename(tgt_p, dat_p, tools, keep_decompressed_chd=keep_decomp, dry_run=dry, log_fn=self.log)
                def finish():
                    self.bios_out.delete("1.0", "end")
                    self.bios_out.insert("end", report)
                self.after(0, finish)
            except Exception as exc:
                self.after(0, lambda: messagebox.showerror("DAT Audit Error", f"Failed running DAT verification:\n{exc}"))

        threading.Thread(target=worker, daemon=True).start()

    def _run_bios_audit(self):
        t_key = self.bios_target_v.get()
        sec = f"Target_{t_key}"
        report = audit_bios_folder(self.cfg_mgr.cfg[sec].get("bios_path", ""), self.cfg_mgr.cfg[sec].get("base_roms_path", ""), self.bios_json_v.get().strip())
        self.bios_out.delete("1.0", "end")
        self.bios_out.insert("end", report)

    def _prompt_review_dialog(self, title: str, dupes: list, upgrades: list) -> tuple[str, bool]:
        res = {"dupe_action": "skip", "del_old": False}
        dlg = tk.Toplevel(self)
        dlg.title(title)
        dlg.geometry("620x380")
        dlg.transient(self)
        dlg.grab_set()
        txt = tk.Text(dlg, height=14, wrap="word")
        txt.pack(fill="both", expand=True, padx=10, pady=8)
        if dupes:
            txt.insert("end", f"DUPLICATES FOUND ({len(dupes)}):\n" + "\n".join(f"  - {f.name} (matches {m})" for f, m in dupes) + "\n\n")
        if upgrades:
            txt.insert("end", f"NEWER VERSIONS / HACKS FOUND ({len(upgrades)}):\n" + "\n".join(f"  - {f.name} -> replaces {olds}" for f, olds in upgrades) + "\n")
        txt.config(state="disabled")
        d_var = tk.StringVar(value="skip")
        del_var = tk.BooleanVar(value=True)
        if dupes:
            f1 = ttk.Frame(dlg)
            f1.pack(fill="x", padx=10)
            ttk.Radiobutton(f1, text="Discard / Skip Duplicates", variable=d_var, value="skip").pack(side="left", padx=6)
            ttk.Radiobutton(f1, text="Overwrite Duplicates", variable=d_var, value="overwrite").pack(side="left", padx=6)
        if upgrades:
            ttk.Checkbutton(dlg, text="Delete older superseded version(s) at destination after verified transfer", variable=del_var).pack(anchor="w", padx=14, pady=4)
        ttk.Button(dlg, text="Confirm & Continue", command=dlg.destroy).pack(pady=8)
        self.wait_window(dlg)
        return d_var.get(), del_var.get()

    def _on_r3c_mode_toggle(self):
        enabled = self.r3c_mode_var.get()
        self.cfg_mgr.cfg["General"]["r3c_mode"] = "true" if enabled else "false"
        if enabled:
            apply_r3c_mode(self.cfg_mgr)
        self.cfg_mgr.save()
        self.title("RomSyncStudio - Portable Multi-Target ROM Processor" + (" [R3C Mode]" if enabled else ""))
        self.log(f"[CONFIG] R3C Companion Mode {'ENABLED' if enabled else 'DISABLED'}.")

    def start_pipeline(self):
        targets = [k for k, v in self.target_vars.items() if v.get()]
        systems = [s for s, v in self.run_sys_vars.items() if v.get()]
        if not targets or not systems:
            messagebox.showwarning("Nothing Selected", "Select at least one destination and one system.")
            return
        self.cfg_mgr.cfg["General"]["active_targets"] = ",".join(targets)
        self.cfg_mgr.cfg["General"]["concurrency"] = self.conc_var.get()
        self.cfg_mgr.cfg["General"]["readme_action"] = self.readme_act_var.get().split()[0]
        self.cfg_mgr.increment_run_and_maybe_backup()
        self.start_btn.config(state="disabled")
        threading.Thread(target=self._run_worker, args=(targets, systems), daemon=True).start()

    def _run_worker(self, targets: list[str], systems: list[str]):
        run_stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_path = LOG_DIR / f"RomSyncStudio_run_{run_stamp}.log"
        with self._log_lock:
            self.log_lines.clear()
            self._active_log_fh = open(log_path, "w", encoding="utf-8", buffering=1)
        stage_root = pathlib.Path(tempfile.mkdtemp(prefix="rss_"))
        all_errors = []
        self.log("=" * 75)
        self.log(f"RUN STARTED | Targets: {', '.join(targets)} | Systems: {len(systems)}")
        self.log(f"Master verbose log: {log_path}")
        self.log("=" * 75)
        r3c_active = self.cfg_mgr.cfg["General"].get("r3c_mode", "").strip().lower() in ("1", "true", "yes")
        if r3c_active:
            self.log("[R3C MODE] Pass-through enabled: skipping re-compression, preserving .hidden_discs/noload.txt, and syncing gamelist.xml + media/.")

        try:
            results = {}
            consumed_sources = set()
            if r3c_active:
                self._set_progress(10, "R3C Mode: scanning pre-verified library...")
                r3c_skip_dirs = {"new", "images", "videos", "manuals", "imgs", "patch", "patches", "media"} | R3C_IGNORED_DIRS
                r3c_skip_exts = {".txt", ".xml", ".png", ".jpg", ".jpeg", ".pdf", ".nfo", ".dat", ".bak", ".py", ".pyw", ".ps1", ".bat", ".cmd", ".exe", ".dll", ".ini", ".cfg", ".log", ".db"}
                for t in targets:
                    p_meta = TARGET_PRESETS[t].get(self.cfg_mgr.cfg[f"Target_{t}"].get("preset", ""), {})
                    allowed = p_meta.get("allowed_systems")
                    for s in systems:
                        if allowed and s not in allowed:
                            self.log(f"[SKIP] {t.upper()}: '{s}' not supported on this device")
                            continue
                        src_str = self.cfg_mgr.cfg["Sources"].get(s, "").strip()
                        if not src_str:
                            continue
                        src_p = pathlib.Path(src_str)
                        base_sys_dir = src_p.parent if src_p.name.lower() == "new" else src_p
                        if not base_sys_dir.is_dir():
                            continue
                        cands = []
                        for item in sorted(base_sys_dir.iterdir()):
                            if item.name.startswith((".", "_")):
                                continue
                            if item.is_dir():
                                if item.name.lower() not in r3c_skip_dirs and (item.suffix.lower() in {".m3u", ".ps3", ".pc"} or s in {"wiiu", "ps3"}):
                                    cands.append(item)
                                continue
                            if item.suffix.lower() in r3c_skip_exts:
                                continue
                            cands.append(item)
                        if cands:
                            results[(t, s)] = cands
            else:
                tasks = []
                for t in targets:
                    p_meta = TARGET_PRESETS[t].get(self.cfg_mgr.cfg[f"Target_{t}"].get("preset", ""), {})
                    allowed = p_meta.get("allowed_systems")
                    for s in systems:
                        if allowed and s not in allowed:
                            self.log(f"[SKIP] {t.upper()}: '{s}' not supported on this device")
                            continue
                        default_ez = {"gba": ".gba", "gb": ".gb", "gbc": ".gbc", "nes": ".nes"}.get(s, SYSTEM_CATALOG[s]["default_fmt"])
                        fmt_val = default_ez if t == "ezflashomega" else self.cfg_mgr.cfg[f"Target_{t}"].get(f"fmt.{s}", SYSTEM_CATALOG[s]["default_fmt"])
                        tasks.append((t, s, fmt_val))
                self._set_progress(0, f"Starting {len(tasks)} job(s)...")
                results, consumed_sources, conv_errors = run_parallel_conversions(tasks, self.cfg_mgr, stage_root, self.log, status_cb=self._set_progress)
                all_errors.extend(conv_errors)

            for t_key in targets:
                t_cfg = dict(self.cfg_mgr.cfg[f"Target_{t_key}"])
                preset_meta = TARGET_PRESETS[t_key].get(t_cfg.get("preset", ""), {"aliases": {}, "m3u_style": "hidden_folder"})
                med = detect_storage_medium(t_cfg.get("base_roms_path", ""), t_cfg.get("mode", "Local/SMB")) if t_cfg.get("medium") == "Auto" else t_cfg.get("medium", "External HDD")
                pacing = MEDIUM_PACING[med]
                self.log(f"[TRANSFER] Target={t_key.upper()} | Medium={med} | Pacing={pacing['bwlimit_kbps']} KB/s")
                for sys_id in systems:
                    staged = results.get((t_key, sys_id), [])
                    if not staged:
                        continue
                    if not r3c_active and SYSTEM_CATALOG[sys_id].get("m3u"):
                        staged = build_m3u_sets(staged, stage_root / t_key / sys_id, preset_meta["m3u_style"])
                    mapped_sys = preset_meta["aliases"].get(sys_id, sys_id)
                    if preset_meta.get("folder_case") == "upper":
                        mapped_sys = mapped_sys.upper()
                    dst_sys_dir = t_cfg.get(f"dir.{sys_id}", "").strip() or f"{t_cfg['base_roms_path'].rstrip('/\\')}/{mapped_sys}"
                    inv = scan_destination_inventory(t_cfg, dst_sys_dir)
                    brand_new, dupes, upgrades = classify_transfers(staged, inv)
                    dupe_act, del_old = ("skip", False)
                    if dupes or upgrades:
                        ev = threading.Event()
                        box = {}
                        def ask():
                            box["ans"] = self._prompt_review_dialog(f"{t_key.upper()} - {sys_id} Review", dupes, upgrades)
                            ev.set()
                        self.after(0, ask)
                        ev.wait()
                        dupe_act, del_old = box["ans"]

                    queue = list(brand_new) + [f for f, _ in upgrades] + ([f for f, _ in dupes] if dupe_act == "overwrite" else [])
                    if r3c_active:
                        extra_dirs = set()
                        for item in queue:
                            if item.suffix.lower() == ".m3u" and item.is_file():
                                for line in item.read_text(encoding="utf-8", errors="ignore").splitlines():
                                    rel = line.strip().replace("\\", "/")
                                    if "/" in rel:
                                        sub_folder = item.parent / rel.split("/")[0]
                                        if sub_folder.is_dir():
                                            extra_dirs.add(sub_folder)
                        for d in sorted(extra_dirs):
                            self.log(f"[R3C MULTI-DISC] Syncing {mapped_sys}/{d.name}")
                            if not transfer_item(t_cfg, d, dst_sys_dir, pacing):
                                all_errors.append(f"[{t_key}/{mapped_sys}] Failed syncing multi-disc folder {d.name}")
                    for idx_q, item in enumerate(queue, 1):
                        self._set_progress(100, f"Transferring {t_key.upper()}/{mapped_sys}: {item.name} ({idx_q}/{len(queue)})")
                        if transfer_item(t_cfg, item, dst_sys_dir, pacing):
                            self.log(f"[OK] {t_key.upper()}/{mapped_sys}: {item.name}")
                        else:
                            all_errors.append(f"[{t_key}/{mapped_sys}] Failed transferring {item.name}")

                    if r3c_active:
                        src_str = self.cfg_mgr.cfg["Sources"].get(sys_id, "").strip()
                        if src_str:
                            src_p = pathlib.Path(src_str)
                            base_sys_dir = src_p.parent if src_p.name.lower() == "new" else src_p
                            gl_xml = base_sys_dir / "gamelist.xml"
                            if gl_xml.is_file() and transfer_item(t_cfg, gl_xml, dst_sys_dir, pacing):
                                self.log(f"[R3C METADATA] Synced {mapped_sys}/gamelist.xml")
                            for media_name in ("media", "images", "videos", "manuals"):
                                m_dir = base_sys_dir / media_name
                                if m_dir.is_dir() and transfer_item(t_cfg, m_dir, dst_sys_dir, pacing):
                                    self.log(f"[R3C MEDIA] Synced {mapped_sys}/{media_name}/")

                    if del_old and upgrades:
                        old_rels = [r for _, rlist in upgrades for r in rlist]
                        delete_remote_old_files(t_cfg, dst_sys_dir, old_rels)
                        src_s = self.cfg_mgr.cfg["Sources"].get(sys_id, "").strip()
                        if src_s:
                            sp = pathlib.Path(src_s)
                            local_root = sp.parent if sp.name.lower() == "new" else sp
                            if local_root.is_dir():
                                upg_map = {normalize_title(f.stem): f.stem for f, _ in upgrades}
                                for loc_it in sorted(local_root.iterdir()):
                                    if loc_it.is_file() and normalize_title(loc_it.stem) in upg_map and loc_it.stem != upg_map[normalize_title(loc_it.stem)]:
                                        if move_to_trash(loc_it):
                                            self.log(f"[LOCAL CLEANUP] Recycled superseded local file: {loc_it.name}")
                    if sys_id == "ps2":
                        pnach_stage = stage_root / t_key / "ps2" / "_pnach"
                        if pnach_stage.is_dir() and any(pnach_stage.iterdir()):
                            p_cnt, p_dupes = convert_and_stage_pcsx2_cheats(pnach_stage, t_cfg, naming_style="crc_only", include_ws_ni=True, log_fn=self.log)
                            if p_cnt:
                                self.log(f"[PCSX2 CHEATS] Auto-installed {p_cnt} renamed .pnach file(s) to {t_key.upper()} (cheats/ps2/)")
                    cht_stage = stage_root / t_key / sys_id / "_cht"
                    if cht_stage.is_dir() and any(cht_stage.iterdir()):
                        install_staged_cht_files(sys_id, mapped_sys, t_key, t_cfg, cht_stage, staged, pacing, log_fn=self.log)
                    all_errors.extend(sync_system_extra_paths(sys_id, t_key, self.cfg_mgr, t_cfg, pacing, self.log))
                    time.sleep(pacing["batch_pause_s"])

            collected_readmes: dict[str, list[pathlib.Path]] = {}
            for t_key in targets:
                for sys_id in systems:
                    r_dir = stage_root / t_key / sys_id / "_readmes"
                    if r_dir.is_dir():
                        for rf in sorted(r_dir.iterdir()):
                            if rf.is_file():
                                existing_names = {x.name for x in collected_readmes.get(sys_id, [])}
                                if rf.name not in existing_names:
                                    collected_readmes.setdefault(sys_id, []).append(rf)

            if collected_readmes:
                r_mode = self.cfg_mgr.cfg["General"].get("readme_action", "ask").strip().lower()
                if r_mode == "ask":
                    ev_r = threading.Event()
                    r_ans = {"mode": "delete"}
                    def ask_readmes():
                        total_r = sum(len(v) for v in collected_readmes.values())
                        preview = "\n".join(f"  Ã¢â‚¬Â¢ [{s}] {f.name}" for s, flist in collected_readmes.items() for f in flist[:8])
                        dlg = tk.Toplevel(self)
                        dlg.title(f"Readmes & Documentation Found ({total_r} file(s))")
                        dlg.geometry("560x340")
                        dlg.transient(self)
                        dlg.grab_set()
                        ttk.Label(dlg, text="Save legitimate readmes/manuals into a 'readme' folder or delete them?", font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=10, pady=(8, 4))
                        tb = tk.Text(dlg, height=10, wrap="word")
                        tb.pack(fill="both", expand=True, padx=10, pady=4)
                        tb.insert("end", preview)
                        tb.config(state="disabled")
                        mv = tk.StringVar(value="both")
                        for val, lbl in [
                            ("both", "Save to BOTH Source & Destination /readme/"),
                            ("source", "Save to Source /readme/ only"),
                            ("dest", "Save to Destination /readme/ only"),
                            ("delete", "Delete all readmes"),
                        ]:
                            ttk.Radiobutton(dlg, text=lbl, variable=mv, value=val).pack(anchor="w", padx=14, pady=1)
                        ttk.Button(dlg, text="Confirm", command=lambda: (r_ans.update({"mode": mv.get()}), dlg.destroy())).pack(pady=8)
                        self.wait_window(dlg)
                        ev_r.set()
                    self.after(0, ask_readmes)
                    ev_r.wait()
                    r_mode = r_ans["mode"]

                if r_mode in {"source", "both"}:
                    for sys_id, rfiles in collected_readmes.items():
                        src_s = self.cfg_mgr.cfg["Sources"].get(sys_id, "").strip()
                        if src_s:
                            sp = pathlib.Path(src_s)
                            sys_root = sp.parent if sp.name.lower() == "new" else sp
                            dst_readme_dir = sys_root / "readme"
                            dst_readme_dir.mkdir(parents=True, exist_ok=True)
                            for rf in rfiles:
                                shutil.copy2(rf, dst_readme_dir / rf.name)
                            self.log(f"[READMES] Saved {len(rfiles)} doc(s) to {dst_readme_dir}")

                if r_mode in {"dest", "both"}:
                    for t_key in targets:
                        t_cfg = dict(self.cfg_mgr.cfg[f"Target_{t_key}"])
                        preset_meta = TARGET_PRESETS[t_key].get(t_cfg.get("preset", ""), {"aliases": {}})
                        med = detect_storage_medium(t_cfg.get("base_roms_path", ""), t_cfg.get("mode", "Local/SMB")) if t_cfg.get("medium") == "Auto" else t_cfg.get("medium", "External HDD")
                        pacing = MEDIUM_PACING[med]
                        for sys_id, rfiles in collected_readmes.items():
                            mapped_sys = preset_meta["aliases"].get(sys_id, sys_id)
                            dst_sys_dir = t_cfg.get(f"dir.{sys_id}", "").strip() or f"{t_cfg['base_roms_path'].rstrip('/\\')}/{mapped_sys}"
                            dst_readme_dir = f"{dst_sys_dir.rstrip('/\\')}/readme"
                            for rf in rfiles:
                                transfer_item(t_cfg, rf, dst_readme_dir, pacing)
                            self.log(f"[READMES] Transferred {len(rfiles)} doc(s) to {t_key.upper()}:{dst_readme_dir}")

                if r_mode == "delete":
                    self.log("[READMES] Discarded extracted readmes per user setting.")

            if consumed_sources and not all_errors:
                self._set_progress(100, f"Cleanup: moving {len(consumed_sources)} source item(s) to Trash...")
                for src_item in sorted(consumed_sources):
                    move_to_trash(src_item)
                self.log(f"[CLEANUP] Moved {len(consumed_sources)} processed source item(s) to Trash/Recycle Bin.")
        finally:
            shutil.rmtree(stage_root, ignore_errors=True)
            self.log("=" * 75)
            self.log(f"RUN SUMMARY: {len(all_errors)} error(s) recorded")
            for err in all_errors:
                self.log(f"  [FAILED] {err}")
            self.log(f"Master log saved to: {log_path}")
            self.log("=" * 75)
            self._set_progress(100, f"Complete Ã¢â‚¬â€ {len(all_errors)} error(s).")
            with self._log_lock:
                if self._active_log_fh:
                    self._active_log_fh.close()
                    self._active_log_fh = None
            if all_errors:
                send_error_toast("RomSyncStudio - Errors Occurred", f"{len(all_errors)} item(s) failed. Check {log_path.name}.")
            self.after(0, lambda: self.start_btn.config(state="normal"))


R3C_IGNORED_DIRS = {"0_r3c_quarantine", "_recovered", "phantom_workzones", ".hidden_discs", ".hidden"}


def parse_cli_args():
    parser = argparse.ArgumentParser(
        description="RomSyncStudio - Cross-Platform ROM, Save & Cheat Sync Engine"
    )
    parser.add_argument("--headless", action="store_true", help="Run sync in terminal without opening GUI.")
    parser.add_argument("--r3c-mode", action="store_true", help="Enable R3C Companion Mode.")
    parser.add_argument("--config", type=str, default=None, help="Path to custom rom_sync_config.txt.")
    parser.add_argument("--source", type=str, default=None, help="Override master source root (e.g., D:\\R3C\\Output).")
    parser.add_argument("--targets", type=str, default=None, help="Comma-separated targets (e.g., batocera,bazzite).")
    parser.add_argument("--systems", type=str, default=None, help="Comma-separated system IDs (e.g., psx,ps2,snes).")
    parser.add_argument("--dry-run", action="store_true", help="Preview sync operations without writing files.")
    parser.add_argument("--quiet", action="store_true", help="Only print warnings, errors, and summary.")
    return parser.parse_args()


def apply_r3c_mode(cfg_mgr: ConfigManager, source_root: str | None = None) -> None:
    """Configures ConfigManager in-memory to consume R3C Output folders cleanly."""
    cfg_mgr.cfg["General"]["r3c_mode"] = "true"
    if source_root:
        root_p = pathlib.Path(source_root).resolve()
        if root_p.is_dir():
            for sub in sorted(root_p.iterdir()):
                if not sub.is_dir():
                    continue
                low = sub.name.lower()
                if low in R3C_IGNORED_DIRS:
                    continue
                sys_id = low if low in SYSTEM_CATALOG else FOLDER_ALIASES.get(low)
                if sys_id:
                    cfg_mgr.cfg["Sources"][sys_id] = str(sub)
                    cfg_mgr.cfg["SystemsEnabled"][sys_id] = "true"


def run_headless_sync(args) -> int:
    """Executes library sync directly from CLI without initializing Tkinter."""
    cfg_path = pathlib.Path(args.config).resolve() if args.config else CONFIG_FILE
    if not cfg_path.exists():
        print(f"[ERROR] Config file not found: {cfg_path}", file=sys.stderr)
        return 2

    cfg_mgr = ConfigManager(cfg_path)
    r3c_active = args.r3c_mode or cfg_mgr.cfg["General"].get("r3c_mode", "").strip().lower() in ("1", "true", "yes")

    if r3c_active:
        apply_r3c_mode(cfg_mgr, source_root=args.source)
    elif args.source:
        root_p = pathlib.Path(args.source).resolve()
        if root_p.is_dir():
            for sub in sorted(root_p.iterdir()):
                if sub.is_dir():
                    low = sub.name.lower()
                    sys_id = low if low in SYSTEM_CATALOG else FOLDER_ALIASES.get(low)
                    if sys_id:
                        new_sub = next((d for d in sub.iterdir() if d.is_dir() and d.name.lower() == "new"), None)
                        cfg_mgr.cfg["Sources"][sys_id] = str(new_sub if (SYSTEM_CATALOG[sys_id]["kind"] == "cart" and new_sub) else sub)

    targets = (
        [t.strip().lower() for t in args.targets.split(",") if t.strip() in TARGET_PRESETS]
        if args.targets
        else [t.strip().lower() for t in cfg_mgr.cfg["General"].get("active_targets", "batocera").split(",") if t.strip() in TARGET_PRESETS]
    )
    if not targets:
        print("[ERROR] No valid targets selected.", file=sys.stderr)
        return 2

    selected_systems = (
        [s.strip().lower() for s in args.systems.split(",") if s.strip() in SYSTEM_CATALOG]
        if args.systems
        else [s for s in SYSTEM_CATALOG if cfg_mgr.cfg["SystemsEnabled"].getboolean(s, True)]
    )

    def cli_log(msg: str, level: str = "INFO"):
        if args.quiet and level not in ("WARN", "ERROR", "SUMMARY"):
            return
        print(f"[{level}] {msg}", flush=True)

    mode_tag = " [R3C MODE]" if r3c_active else ""
    dry_tag = " [DRY RUN]" if args.dry_run else ""
    cli_log(f"Starting headless sync{mode_tag}{dry_tag} | Targets: {', '.join(targets)}", "SUMMARY")

    skip_dirs = {"new", "images", "videos", "manuals", "imgs", "patch", "patches", "media"} | R3C_IGNORED_DIRS
    skip_exts = {".txt", ".xml", ".png", ".jpg", ".jpeg", ".pdf", ".nfo", ".dat", ".bak", ".py", ".pyw", ".ps1", ".bat", ".cmd", ".exe", ".dll", ".ini", ".cfg", ".log", ".db"}
    raw_arch_exts = {".7z", ".rar"}
    copied = skipped = errors = 0

    try:
        for t_key in targets:
            t_cfg = dict(cfg_mgr.cfg[f"Target_{t_key}"])
            if not t_cfg.get("base_roms_path", "").strip():
                cli_log(f"Target '{t_key}' has no base_roms_path configured; skipping.", "WARN")
                continue

            preset_meta = TARGET_PRESETS[t_key].get(t_cfg.get("preset", ""), {"aliases": {}, "m3u_style": "hidden_folder"})
            allowed = preset_meta.get("allowed_systems")
            med = detect_storage_medium(t_cfg.get("base_roms_path", ""), t_cfg.get("mode", "Local/SMB")) if t_cfg.get("medium") == "Auto" else t_cfg.get("medium", "External HDD")
            pacing = MEDIUM_PACING[med]

            for sys_id in selected_systems:
                if allowed and sys_id not in allowed:
                    continue
                src_str = cfg_mgr.cfg["Sources"].get(sys_id, "").strip()
                if not src_str:
                    continue
                src_p = pathlib.Path(src_str)
                base_sys_dir = src_p.parent if src_p.name.lower() == "new" else src_p
                if not base_sys_dir.is_dir():
                    continue

                candidates = []
                for item in sorted(base_sys_dir.iterdir()):
                    if item.name.startswith((".", "_")):
                        continue
                    if item.is_dir():
                        if item.name.lower() not in skip_dirs and (item.suffix.lower() in {".m3u", ".ps3", ".pc"} or sys_id in {"wiiu", "ps3"}):
                            candidates.append(item)
                        continue
                    ext = item.suffix.lower()
                    if ext in skip_exts or (SYSTEM_CATALOG[sys_id]["kind"] == "disc" and ext in raw_arch_exts):
                        continue
                    candidates.append(item)

                if not candidates:
                    continue

                mapped_sys = preset_meta["aliases"].get(sys_id, sys_id)
                if preset_meta.get("folder_case") == "upper":
                    mapped_sys = mapped_sys.upper()
                dst_sys_dir = t_cfg.get(f"dir.{sys_id}", "").strip() or f"{t_cfg['base_roms_path'].rstrip('/\\')}/{mapped_sys}"

                inv = scan_destination_inventory(t_cfg, dst_sys_dir)
                brand_new, dupes, upgrades = classify_transfers(candidates, inv)
                skipped += len(dupes)
                queue = list(brand_new) + [f for f, _ in upgrades]
                if not queue:
                    continue

                cli_log(f"{t_key.upper()}/{mapped_sys}: {len(brand_new)} new, {len(upgrades)} upgrade(s), {len(dupes)} up-to-date")
                if args.dry_run:
                    for item in queue:
                        cli_log(f"[DRY-RUN] Would transfer {mapped_sys}/{item.name}")
                        copied += 1
                    continue

                extra_dirs = set()
                for item in queue:
                    if item.suffix.lower() == ".m3u" and item.is_file():
                        for line in item.read_text(encoding="utf-8", errors="ignore").splitlines():
                            rel = line.strip().replace("\\", "/")
                            if "/" in rel:
                                sub_folder = item.parent / rel.split("/")[0]
                                if sub_folder.is_dir():
                                    extra_dirs.add(sub_folder)

                for d in sorted(extra_dirs):
                    if not transfer_item(t_cfg, d, dst_sys_dir, pacing):
                        errors += 1
                        cli_log(f"Failed syncing multi-disc folder {mapped_sys}/{d.name}", "ERROR")

                for item in queue:
                    if transfer_item(t_cfg, item, dst_sys_dir, pacing):
                        copied += 1
                        cli_log(f"[OK] {mapped_sys}/{item.name}")
                    else:
                        errors += 1
                        cli_log(f"Failed transferring {mapped_sys}/{item.name}", "ERROR")

                if r3c_active:
                    gl_xml = base_sys_dir / "gamelist.xml"
                    if gl_xml.is_file():
                        transfer_item(t_cfg, gl_xml, dst_sys_dir, pacing)
                    for media_name in ("media", "images", "videos", "manuals"):
                        m_dir = base_sys_dir / media_name
                        if m_dir.is_dir():
                            transfer_item(t_cfg, m_dir, dst_sys_dir, pacing)

                for ee in sync_system_extra_paths(sys_id, t_key, cfg_mgr, t_cfg, pacing, cli_log):
                    errors += 1
                    cli_log(ee, "ERROR")

        cli_log(f"Sync complete: {copied} transferred, {skipped} skipped, {errors} error(s).", "SUMMARY")
        return 1 if errors > 0 else 0
    except Exception as exc:
        print(f"[FATAL] Unhandled headless sync exception: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    cli_args = parse_cli_args()
    if cli_args.headless:
        sys.exit(run_headless_sync(cli_args))
    else:
        app = RomSyncStudioApp(config_override=cli_args.config, r3c_mode=cli_args.r3c_mode)
        app.mainloop()














