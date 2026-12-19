#!/usr/bin/env python3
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
import tempfile
import threading
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

IS_WIN = sys.platform.startswith("win")
IS_MAC = sys.platform == "darwin"
IS_LINUX = sys.platform.startswith("linux")

APP_DIR = pathlib.Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else pathlib.Path(__file__).resolve().parent
CONFIG_FILE = APP_DIR / "rom_sync_config.txt"
BACKUP_DIR = APP_DIR / "config_backups"
TOOLS_DIR = APP_DIR / "tools"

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
        for sec in ("General", "Tools", "SystemsEnabled", "Sources", "ExtraSources", "Target_batocera", "Target_pi", "Target_bazzite"):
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
            for sys_id, meta in SYSTEM_CATALOG.items():
                self.cfg[sec][f"fmt.{sys_id}"] = meta["default_fmt"]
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
DISC_RE = re.compile(r"[\(\[]\s*(?:disc|disk|cd)\s*0*(\d+)(?:\s*(?:of|/)\s*\d+)?\s*[\)\]]", re.IGNORECASE)


def normalize_title(stem: str) -> str:
    no_tags = RE_TAGS.sub(" ", stem)
    dm = re.search(r"\b(?:disc|disk|cd)\s*0*(\d+)", stem, re.IGNORECASE)
    ds = f"disc{int(dm.group(1))}" if dm else ""
    return f"{RE_NON_ALNUM.sub('', no_tags.lower())}{ds}"


def parse_version_tuple(stem: str) -> tuple:
    m = RE_VER.search(stem)
    if m:
        nums = tuple(int(p) for p in m.group(1).split(".") if p.isdigit())
        if nums:
            beta = 0 if re.search(r"\b(?:beta|alpha|demo|proto)\b", stem, re.IGNORECASE) else 1
            return (1, *nums, beta)
    mr = RE_REV.search(stem)
    if mr:
        rv = mr.group(1).upper()
        return (1, int(rv) if rv.isdigit() else (ord(rv) - 64), 1)
    if any(w in stem.lower() for w in ("complete", "definitive", "final", "proper", "fixed")):
        return (1, 1, 1)
    return (0,)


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


def extract_with_7z(tools: dict, archive: pathlib.Path, out_dir: pathlib.Path) -> bool:
    cmd = build_tool_cmd(tools, "7z", ["x", str(archive), f"-o{out_dir}", "-y"])
    return subprocess.run(cmd, capture_output=True).returncode == 0


def convert_cart_to_zip(tools: dict, src: pathlib.Path, dst_zip: pathlib.Path) -> bool:
    if src.suffix.lower() == ".zip":
        shutil.copy2(src, dst_zip)
        return True
    cmd = build_tool_cmd(tools, "7z", ["a", "-tzip", "-mx=9", str(dst_zip), str(src)])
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

def convert_to_chd(tools: dict, src: pathlib.Path, dst_chd: pathlib.Path, dvd: bool = False, progress_cb=None) -> bool:
    mode = "createdvd" if dvd or src.suffix.lower() == ".iso" else "createcd"
    cmd = build_tool_cmd(tools, "chdman", [mode, "-i", str(src), "-o", str(dst_chd), "-f"])
    if run_cmd_with_progress(cmd, cwd=str(src.parent), progress_cb=progress_cb).returncode != 0:
        return False
    ver = build_tool_cmd(tools, "chdman", ["verify", "-i", str(dst_chd)])
    if subprocess.run(ver, capture_output=True).returncode != 0:
        dst_chd.unlink(missing_ok=True)
        return False
    return dst_chd.exists() and dst_chd.stat().st_size > 102400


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
            groups.setdefault(title, []).append((int(m.group(1)), f))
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


def transfer_item(t_cfg: dict, src: pathlib.Path, dst_dir: str, pacing: dict) -> bool:
    time.sleep(pacing["chunk_delay_s"])
    if t_cfg["mode"] == "SSH/SCP":
        run_ssh_bash(t_cfg, f'mkdir -p "{dst_dir}"')
        cmd = ["scp", "-P", t_cfg.get("ssh_port", "22"), "-p", "-l", str(pacing["bwlimit_kbps"])]
        if t_cfg.get("ssh_key"):
            cmd.extend(["-i", t_cfg["ssh_key"]])
        if src.is_dir():
            cmd.append("-r")
        cmd.extend([str(src), f"{t_cfg['ssh_user']}@{t_cfg['ssh_host']}:{dst_dir}/"])
        return subprocess.run(cmd, capture_output=True).returncode == 0
    out_dir = pathlib.Path(dst_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    dst = out_dir / src.name
    if src.is_dir():
        shutil.copytree(src, dst, dirs_exist_ok=True)
    else:
        shutil.copy2(src, dst)
    return dst.exists()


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

def convert_system_for_target(sys_id: str, fmt: str, src_dir: pathlib.Path, stage_dir: pathlib.Path, tools: dict, log_fn, progress_cb=None, stage_cb=None) -> tuple[list[pathlib.Path], list[pathlib.Path], list[str]]:
    meta = SYSTEM_CATALOG[sys_id]
    outputs, consumed_sources, errors = [], [], []
    if not src_dir.is_dir():
        return outputs, consumed_sources, errors

    items = [p for p in sorted(src_dir.iterdir()) if not p.name.startswith((".", "_"))]
    for item in items:
        if item.is_dir() and item.name.lower() in {"images", "videos", "manuals", "new", "patch"}:
            continue
        # For disc systems stored in root ROM folders, only process incoming archives (.zip/.7z/.rar)
        if meta["kind"] == "disc":
            if not (item.is_file() and item.suffix.lower() in {".zip", ".7z", ".rar"}):
                continue
        if item.is_file() and (item.suffix.lower() in {".m3u", ".txt", ".xml", ".png", ".jpg", ".jpeg", ".pdf", ".py", ".pyw", ".ps1", ".bat", ".cmd", ".exe", ".dll", ".ini", ".cfg", ".log", ".db", fmt.lower()} or (item.suffix.lower() == ".sh" and sys_id != "ports")):
            continue
        tmp_work = pathlib.Path(tempfile.mkdtemp(prefix=f"rss_{sys_id}_"))
        try:
            work_item = item
            if item.is_file() and item.suffix.lower() in {".7z", ".zip", ".rar"}:
                if meta["kind"] == "cart" and fmt == ".zip" and item.suffix.lower() == ".zip":
                    dst = stage_dir / item.name
                    shutil.copy2(item, dst)
                    outputs.append(dst)
                    consumed_sources.append(item)
                    continue
                if stage_cb: stage_cb(f"extracting {item.name}", None)
                if not extract_with_7z(tools, item, tmp_work):
                    errors.append(f"[{sys_id}] Failed extracting {item.name}")
                    continue
                extracted = [f for f in sorted(tmp_work.rglob("*")) if f.is_file()]
                if not extracted:
                    errors.append(f"[{sys_id}] Empty archive {item.name}")
                    continue
                work_item = extracted[0]

            if meta["kind"] == "cart":
                if stage_cb: stage_cb(f"compressing {item.stem}", None)
                dst = stage_dir / (f"{item.stem}.zip" if fmt == ".zip" else work_item.name)
                ok = convert_cart_to_zip(tools, work_item, dst) if fmt == ".zip" else bool(shutil.copy2(work_item, dst))
                if ok:
                    outputs.append(dst)
                    consumed_sources.append(item)
                else:
                    errors.append(f"[{sys_id}] Failed converting {item.name}")
            elif sys_id == "jaguarcd" and fmt == ".bigpimg":
                if stage_cb: stage_cb(f"BigPEmu {item.stem}", None)
                cue = next((f for f in tmp_work.rglob("*") if f.suffix.lower() in {".cue", ".cdi"}), work_item)
                dst = stage_dir / f"{item.stem}.bigpimg"
                if convert_jaguarcd_bigpimg(tools, cue, dst, tools.get("_bigpemu_keys", "{ESC},{DOWN},{DOWN},{DOWN},{ENTER},{ENTER}")):
                    outputs.append(dst)
                    consumed_sources.append(item)
                else:
                    errors.append(f"[{sys_id}] BigPEmu conversion failed for {item.name}")
            elif sys_id in {"gamecube", "wii"} and fmt == ".rvz":
                if stage_cb: stage_cb(f"RVZ {item.stem}", 0.0)
                disc = next((f for f in tmp_work.rglob("*") if f.suffix.lower() in {".iso", ".gcm", ".wbfs", ".gcz", ".ciso"}), work_item)
                dst = stage_dir / f"{item.stem}.rvz"
                if convert_to_rvz(tools, disc, dst, progress_cb=progress_cb):
                    outputs.append(dst)
                    consumed_sources.append(item)
                else:
                    errors.append(f"[{sys_id}] DolphinTool RVZ failed for {item.name}")
            elif sys_id in {"xbox", "xbox360"} and fmt in {".xiso", ".cso", ".cci", ".god", ".zar"}:
                if stage_cb: stage_cb(f"XGDTool {item.stem}", None)
                res_out = convert_xbox_xgd(tools, work_item, stage_dir, fmt)
                if res_out:
                    outputs.append(res_out)
                    consumed_sources.append(item)
                else:
                    errors.append(f"[{sys_id}] XGDTool {fmt} failed for {item.name}")
            elif sys_id == "wiiu" and fmt == ".wua":
                if stage_cb: stage_cb(f"WUA {item.stem}", None)
                dst = stage_dir / f"{item.stem}.wua"
                if convert_wiiu_wua(tools, work_item.parent if work_item.is_file() else work_item, dst):
                    outputs.append(dst)
                    consumed_sources.append(item)
                else:
                    errors.append(f"[{sys_id}] zarchive .wua failed for {item.name}")
            elif fmt == ".chd":
                pre_chds = [f for f in tmp_work.rglob("*") if f.suffix.lower() == ".chd"]
                if pre_chds:
                    if stage_cb: stage_cb(f"verifying CHD {item.stem}", None)
                    all_ok = True
                    for pc in pre_chds:
                        ver = build_tool_cmd(tools, "chdman", ["verify", "-i", str(pc)])
                        if subprocess.run(ver, capture_output=True).returncode != 0:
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
                if stage_cb: stage_cb(f"CHD {item.stem}", 0.0)
                cue = next((f for f in tmp_work.rglob("*") if f.suffix.lower() in {".cue", ".gdi", ".iso", ".ccd"}), work_item)
                dst = stage_dir / f"{item.stem}.chd"
                if convert_to_chd(tools, cue, dst, dvd=(sys_id in {"ps2", "psp"}), progress_cb=progress_cb):
                    outputs.append(dst)
                    consumed_sources.append(item)
                else:
                    errors.append(f"[{sys_id}] chdman failed for {item.name}")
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
    tools = dict(cfg_mgr.cfg["Tools"]); tools["_bigpemu_keys"] = cfg_mgr.cfg["General"].get("bigpemu_keys", "{ESC},{DOWN},{DOWN},{DOWN},{ENTER},{ENTER}")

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
            txt = f"Active ({completed_jobs}/{total_jobs} completed):\n" + "\n".join(f"  • {lbl}" for lbl in labels) if labels else f"Converted {completed_jobs}/{total_jobs}"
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

import tkinter as tk
from tkinter import ttk, filedialog, messagebox

class RomSyncStudioApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("RomSyncStudio - Portable Multi-Target ROM Processor")
        self.geometry("980x700")
        self.cfg_mgr = ConfigManager()
        self.log_lines = []
        self._build_ui()
        self.after(300, self._check_missing_tools_startup)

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
        stamp = datetime.now().strftime("%H:%M:%S")
        line = f"[{stamp}] {msg}"
        self.log_lines.append(line)
        self.after(0, lambda: (self.log_box.insert("end", line + "\n"), self.log_box.see("end")))

    def _build_ui(self):
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=8, pady=8)

        self.tab_run = ttk.Frame(nb)
        self.tab_sources = ttk.Frame(nb)
        self.tab_dests = ttk.Frame(nb)
        self.tab_tools = ttk.Frame(nb)
        self.tab_bios = ttk.Frame(nb)
        self.tab_about = ttk.Frame(nb)

        nb.add(self.tab_run, text="Run & Sync")
        nb.add(self.tab_sources, text="1. Sources & Systems")
        nb.add(self.tab_dests, text="2. Destinations & Formats")
        nb.add(self.tab_tools, text="3. Converters")
        nb.add(self.tab_bios, text="BIOS & Library Sync")
        nb.add(self.tab_about, text="About")

        self._build_run_tab()
        self._build_sources_tab()
        self._build_dests_tab()
        self._build_tools_tab()
        self._build_bios_tab()
        self._build_about_tab()

    def _build_run_tab(self):
        top = ttk.LabelFrame(self.tab_run, text="Target Destinations & Parallel Workers", padding=8)
        top.pack(fill="x", padx=8, pady=6)

        self.target_vars = {}
        active_t = set(self.cfg_mgr.cfg["General"].get("active_targets", "batocera").split(","))
        for idx, (tk_key, label) in enumerate([("batocera", "Batocera"), ("pi", "Raspberry Pi"), ("bazzite", "Bazzite")]):
            v = tk.BooleanVar(value=(tk_key in active_t))
            self.target_vars[tk_key] = v
            ttk.Checkbutton(top, text=label, variable=v).grid(row=0, column=idx, padx=10, sticky="w")

        ttk.Label(top, text="Parallel Conversions:").grid(row=1, column=0, pady=6, sticky="w")
        self.conc_var = tk.StringVar(value=self.cfg_mgr.cfg["General"].get("concurrency", "2"))
        for idx, val in enumerate(["1", "2", "3"], start=1):
            ttk.Radiobutton(top, text=f"{val} at a time", variable=self.conc_var, value=val).grid(row=1, column=idx, sticky="w")

        note = "Note: Running more conversions at once finishes faster, though lower-RAM PCs may slow down or run out of memory on large disc images. Max 1 disc system runs on '2', and max 2 disc systems on '3' (paired with non-blocking cartridge slots)."
        note_lbl = ttk.Label(top, text=note, wraplength=880, foreground="#555")
        note_lbl.grid(row=2, column=0, columnspan=5, sticky="w", pady=(2, 4))
        top.bind("<Configure>", lambda e: note_lbl.configure(wraplength=max(320, e.width - 24)))

        sys_box = ttk.LabelFrame(self.tab_run, text="Systems to Process in This Run", padding=4)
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
        self.start_btn = ttk.Button(btn_row, text="Start Processing & Sync", command=self.start_pipeline)
        self.start_btn.pack(side="left")
        ttk.Label(btn_row, text="Reminder: PlayStation 1 .pbp EBOOTs belong in 'psx', not 'psp' when emulating.", foreground="#884400").pack(side="right")

        prog_box = ttk.Frame(self.tab_run)
        prog_box.pack(fill="x", padx=8, pady=(0, 4))
        self.status_var = tk.StringVar(value="Idle — ready to process.")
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
        btn_txt = tk.StringVar(value=f"{'▼' if expanded else '▶'} {title}")
        def toggle():
            state["open"] = not state["open"]
            btn_txt.set(f"{'▼' if state['open'] else '▶'} {title}")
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
        tip_lbl = ttk.Label(top, text="Tip: Store CD/DVD systems in their root ROM directory rather than a NEW subfolder to avoid slow multi-GB moves.", foreground="#005588", wraplength=820)
        tip_lbl.pack(fill="x", anchor="w", pady=(0, 4))
        top.bind("<Configure>", lambda e: tip_lbl.configure(wraplength=max(320, e.width - 20)))
        btns = ttk.Frame(top)
        btns.pack(fill="x")
        ttk.Button(btns, text="Save Sources & Systems", command=self._save_sources).pack(side="left", padx=(0, 6))
        ttk.Button(btns, text="Auto-Detect from Base Folder", command=self._autodetect_sources).pack(side="left", padx=(0, 6))
        ttk.Button(btns, text="Load Reference Layout", command=self._load_ref_preset).pack(side="left")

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
                ttk.Button(body, text="Browse", command=lambda s=sys_id, v=pv: self._browse_source_folder(s, v)).grid(row=row, column=2, padx=2)
                row += 1
                for ep in meta.get("extra_paths", []):
                    epv = tk.StringVar(value=self.cfg_mgr.cfg["ExtraSources"].get(f"{sys_id}.{ep}", ""))
                    self.extra_src_vars[f"{sys_id}.{ep}"] = epv
                    ttk.Label(body, text=f"   -> {sys_id} [{ep}] source:").grid(row=row, column=0, sticky="e", padx=4)
                    ttk.Entry(body, textvariable=epv).grid(row=row, column=1, sticky="ew", padx=4)
                    ttk.Button(body, text="Browse", command=lambda v=epv: v.set(filedialog.askdirectory() or v.get())).grid(row=row, column=2, padx=2)
                    row += 1

    def _build_dests_tab(self):
        sub_nb = ttk.Notebook(self.tab_dests)
        sub_nb.pack(fill="both", expand=True, padx=4, pady=4)
        self.dest_ui = {}
        for t_key, label in [("batocera", "Batocera"), ("pi", "Raspberry Pi"), ("bazzite", "Bazzite")]:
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

            ttk.Label(hdr, text="Preset:").grid(row=0, column=0, sticky="w")
            ttk.Combobox(hdr, textvariable=preset_v, values=list(TARGET_PRESETS[t_key].keys()), state="readonly", width=26).grid(row=0, column=1, padx=4, sticky="w")
            ttk.Label(hdr, text="Mode:").grid(row=0, column=2, sticky="w")
            ttk.Combobox(hdr, textvariable=mode_v, values=["Local/SMB", "SSH/SCP"], state="readonly", width=12).grid(row=0, column=3, padx=4, sticky="w")
            ttk.Label(hdr, text="Medium:").grid(row=0, column=4, sticky="w")
            ttk.Combobox(hdr, textvariable=med_v, values=["Auto", *MEDIUM_PACING.keys()], state="readonly", width=20).grid(row=0, column=5, padx=4, sticky="w")

            ttk.Label(hdr, text="Base ROMs Path:").grid(row=1, column=0, sticky="w", pady=3)
            ttk.Entry(hdr, textvariable=base_v, width=36).grid(row=1, column=1, columnspan=2, sticky="we", padx=4)
            ttk.Button(hdr, text="Browse", command=lambda v=base_v: v.set(filedialog.askdirectory() or v.get())).grid(row=1, column=3, padx=2, sticky="w")
            ttk.Label(hdr, text="BIOS Path:").grid(row=1, column=4, sticky="w")
            ttk.Entry(hdr, textvariable=bios_v, width=26).grid(row=1, column=5, padx=4)

            ttk.Label(hdr, text="SSH Host / User / Port / Key:").grid(row=2, column=0, sticky="w")
            ttk.Entry(hdr, textvariable=host_v, width=20).grid(row=2, column=1, padx=2, sticky="w")
            ttk.Entry(hdr, textvariable=user_v, width=12).grid(row=2, column=2, padx=2, sticky="w")
            ttk.Entry(hdr, textvariable=port_v, width=6).grid(row=2, column=3, padx=2, sticky="w")
            ttk.Entry(hdr, textvariable=key_v, width=24).grid(row=2, column=4, columnspan=2, padx=2, sticky="we")
            d_btns = ttk.Frame(hdr)
            d_btns.grid(row=3, column=0, columnspan=3, pady=4, sticky="w")
            ttk.Button(d_btns, text="Save Destination Settings", command=self._save_dests).pack(side="left", padx=(0, 6))
            ttk.Button(d_btns, text="Auto-Detect Target", command=lambda tk_k=t_key: self._autodetect_dest(tk_k)).pack(side="left")
            ttk.Label(hdr, text="Note: PS1 .pbp EBOOTs must go in 'psx', not 'psp' when emulating.", foreground="#884400").grid(row=3, column=2, columnspan=4, sticky="e")

            inner = self._make_scrollable(frame)
            fmt_vars, extra_dst_vars = {}, {}
            for cat in WIKI_CATEGORIES:
                cat_items = [(s, m) for s, m in SYSTEM_CATALOG.items() if m["cat"] == cat]
                if not cat_items:
                    continue
                body = self._make_collapsible_category(inner, f"{cat} ({len(cat_items)})", expanded=(cat in {"Home console", "Portable game console"}))
                body.columnconfigure(4, weight=1)
                r = 0
                for sys_id, meta in cat_items:
                    fv = tk.StringVar(value=self.cfg_mgr.cfg[sec].get(f"fmt.{sys_id}", meta["default_fmt"]))
                    fmt_vars[sys_id] = fv
                    ttk.Label(body, text=f"{sys_id} ({meta['name']})", width=30).grid(row=r, column=0, sticky="w", padx=4, pady=1)
                    for ci, opt in enumerate(meta["formats"], start=1):
                        ttk.Radiobutton(body, text=opt, variable=fv, value=opt).grid(row=r, column=ci, sticky="w", padx=4)
                    r += 1
                    for ep in meta.get("extra_paths", []):
                        edv = tk.StringVar(value=self.cfg_mgr.cfg[sec].get(f"extra.{sys_id}.{ep}", ""))
                        extra_dst_vars[f"{sys_id}.{ep}"] = edv
                        ttk.Label(body, text=f"   -> {sys_id} [{ep}] dest:").grid(row=r, column=0, sticky="e", padx=4)
                        ttk.Entry(body, textvariable=edv).grid(row=r, column=1, columnspan=4, sticky="ew", padx=4)
                        r += 1
            self.dest_ui[t_key] = {"preset": preset_v, "mode": mode_v, "base": base_v, "bios": bios_v, "medium": med_v, "host": host_v, "user": user_v, "port": port_v, "key": key_v, "fmts": fmt_vars, "extras": extra_dst_vars}

    def _build_tools_tab(self):
        box = ttk.Frame(self.tab_tools, padding=10)
        box.pack(fill="both", expand=True)
        if not IS_WIN:
            ttk.Label(box, text="Linux/macOS Note: Windows-only tools (BigPEmu, XGDTool .exe) run via Wine/CrossOver if configured, or are disabled.", foreground="#884400").grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 8))
        self.tool_vars = {}
        for idx, (t_key, spec) in enumerate(TOOL_SPECS.items(), start=1):
            tv = tk.StringVar(value=self.cfg_mgr.cfg["Tools"].get(t_key, ""))
            self.tool_vars[t_key] = tv
            win_blocked = (not IS_WIN) and spec["win_only"] and not self.cfg_mgr.cfg["Tools"].get("wine", "")
            lbl = f"{t_key} {'(Windows-only - needs Wine on Linux/macOS)' if spec['win_only'] and not IS_WIN else ''}:"
            ttk.Label(box, text=lbl).grid(row=idx, column=0, sticky="w", pady=3)
            ent = ttk.Entry(box, textvariable=tv, width=56, state="disabled" if win_blocked else "normal")
            ent.grid(row=idx, column=1, padx=6)
            btn = ttk.Button(box, text="Browse", state="disabled" if win_blocked else "normal", command=lambda v=tv: v.set(filedialog.askopenfilename() or v.get()))
            btn.grid(row=idx, column=2)
        r_bp = len(TOOL_SPECS) + 1
        ttk.Label(box, text="BigPEmu Menu Keys (comma-separated):").grid(row=r_bp, column=0, sticky="w", pady=4)
        self.bp_keys_var = tk.StringVar(value=self.cfg_mgr.cfg["General"].get("bigpemu_keys", "{ESC},{DOWN},{DOWN},{DOWN},{ENTER},{ENTER}"))
        ttk.Entry(box, textvariable=self.bp_keys_var, width=56).grid(row=r_bp, column=1, padx=6)
        btn_bar = ttk.Frame(box)
        btn_bar.grid(row=r_bp + 1, column=0, columnspan=2, pady=10, sticky="w")
        ttk.Button(btn_bar, text="Save Converter Paths", command=self._save_tools).pack(side="left", padx=(0, 8))
        ttk.Button(btn_bar, text="Rescan Tools", command=self._rescan_tools).pack(side="left")

    def _build_bios_tab(self):
        box = ttk.Frame(self.tab_bios, padding=10)
        box.pack(fill="both", expand=True)

        bios_lf = ttk.LabelFrame(box, text="BIOS Verification", padding=8)
        bios_lf.pack(fill="both", expand=True, pady=(0, 8))
        self.bios_target_v = tk.StringVar(value="batocera")
        self.bios_json_v = tk.StringVar(value="")
        row1 = ttk.Frame(bios_lf)
        row1.pack(fill="x", pady=4)
        ttk.Label(row1, text="Destination:").pack(side="left")
        ttk.Combobox(row1, textvariable=self.bios_target_v, values=["batocera", "pi", "bazzite"], state="readonly", width=14).pack(side="left", padx=6)
        ttk.Label(row1, text="Optional bios_status.json:").pack(side="left", padx=(10, 4))
        ttk.Entry(row1, textvariable=self.bios_json_v, width=38).pack(side="left")
        ttk.Button(row1, text="Browse", command=lambda: self.bios_json_v.set(filedialog.askopenfilename() or self.bios_json_v.get())).pack(side="left", padx=4)
        ttk.Button(row1, text="Run BIOS Audit", command=self._run_bios_audit).pack(side="left", padx=6)
        self.bios_out = tk.Text(bios_lf, height=9, wrap="word")
        self.bios_out.pack(fill="both", expand=True, pady=(4, 0))

        sync_lf = ttk.LabelFrame(box, text="Full Library Sync (Compare All Base Source ROM Folders -> Destination)", padding=8)
        sync_lf.pack(fill="both", expand=True)
        s_row = ttk.Frame(sync_lf)
        s_row.pack(fill="x", pady=4)
        ttk.Label(s_row, text="Target Destination:").pack(side="left")
        self.lib_target_v = tk.StringVar(value="batocera")
        ttk.Combobox(s_row, textvariable=self.lib_target_v, values=["batocera", "pi", "bazzite"], state="readonly", width=14).pack(side="left", padx=6)
        self.lib_del_old_v = tk.BooleanVar(value=True)
        ttk.Checkbutton(s_row, text="Remove older superseded versions at destination", variable=self.lib_del_old_v).pack(side="left", padx=10)
        self.btn_lib_scan = ttk.Button(s_row, text="Scan & Sync Missing ROMs", command=self._start_library_sync)
        self.btn_lib_scan.pack(side="right", padx=4)
        self.lib_out = tk.Text(sync_lf, height=11, wrap="word")
        self.lib_out.pack(fill="both", expand=True, pady=(4, 0))

    def _build_about_tab(self):
        box = ttk.Frame(self.tab_about, padding=16)
        box.pack(fill="both", expand=True)
        info = (
            "RomSyncStudio — Portable Cross-Platform ROM Converter & Multi-Target Sync\n"
            "Supports Windows, Linux, and macOS (x86_64 & ARM64).\n"
            "Targets: Batocera, Raspberry Pi (Batocera/RetroPie/Recalbox), and Bazzite (EmuDeck/RetroDECK).\n\n"
            "Third-Party Converter Credits:\n"
            "  • 7-Zip (7z) — Igor Pavlov (GNU LGPL-2.1+)\n"
            "  • chdman — MAMEdev Team (GPL-2.0 / BSD-3-Clause)\n"
            "  • DolphinTool — Dolphin Emulator Project (GPL-2.0+)\n"
            "  • maxcso — Unknown W. Brackets (ISC License)\n"
            "  • zarchive — Exzap (MIT License)\n"
            "  • XGDTool — Ashnar2602\n"
            "  • extract-xiso — XboxDev\n"
            "  • BigPEmu — Rich Whitehouse (Freeware)"
        )
        ttk.Label(box, text=info, justify="left").pack(anchor="w", pady=(0, 12))
        ttk.Button(box, text="Export Source Code (.py)", command=self._export_source).pack(anchor="w")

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
                f"• Yes = Creates '{p_obj / 'NEW'}' and sets it as the source\n"
                f"• No = Uses '{chosen}' directly",
            ):
                new_dir = p_obj / "NEW"
                new_dir.mkdir(parents=True, exist_ok=True)
                chosen = str(new_dir)
        var.set(chosen)

    def _autodetect_sources(self):
        base = filedialog.askdirectory(title="Select Base Source ROMs Folder")
        if not base:
            return
        create_new = messagebox.askyesno(
            "Create NEW Subfolders?",
            "Create 'NEW' subfolders inside cartridge and home computer system folders that do not already have one?\n\n"
            "• Yes = Creates <system>\\NEW where missing (skips folders that already have NEW; leaves disc systems in root)\n"
            "• No = Uses existing folders only",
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
                        if item.suffix.lower() in {".m3u", ".ps3"} or sys_id in {"wiiu", "ps3"}:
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
                dst_sys_dir = f"{t_cfg['base_roms_path'].rstrip('/\\')}/{mapped_sys}"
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

    def start_pipeline(self):
        targets = [k for k, v in self.target_vars.items() if v.get()]
        systems = [s for s, v in self.run_sys_vars.items() if v.get()]
        if not targets or not systems:
            messagebox.showwarning("Nothing Selected", "Select at least one destination and one system.")
            return
        self.cfg_mgr.cfg["General"]["active_targets"] = ",".join(targets)
        self.cfg_mgr.cfg["General"]["concurrency"] = self.conc_var.get()
        self.cfg_mgr.increment_run_and_maybe_backup()
        self.start_btn.config(state="disabled")
        threading.Thread(target=self._run_worker, args=(targets, systems), daemon=True).start()

    def _run_worker(self, targets: list[str], systems: list[str]):
        stage_root = pathlib.Path(tempfile.mkdtemp(prefix="romsync_stage_"))
        all_errors = []
        try:
            tasks = [(t, s, self.cfg_mgr.cfg[f"Target_{t}"].get(f"fmt.{s}", SYSTEM_CATALOG[s]["default_fmt"])) for t in targets for s in systems]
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
                    if SYSTEM_CATALOG[sys_id].get("m3u"):
                        staged = build_m3u_sets(staged, stage_root / t_key / sys_id, preset_meta["m3u_style"])
                    mapped_sys = preset_meta["aliases"].get(sys_id, sys_id)
                    dst_sys_dir = f"{t_cfg['base_roms_path'].rstrip('/\\')}/{mapped_sys}"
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
                    for idx_q, item in enumerate(queue, 1):
                        self._set_progress(100, f"Transferring {t_key.upper()}/{mapped_sys}: {item.name} ({idx_q}/{len(queue)})")
                        if transfer_item(t_cfg, item, dst_sys_dir, pacing):
                            self.log(f"[OK] {t_key.upper()}/{mapped_sys}: {item.name}")
                        else:
                            all_errors.append(f"[{t_key}/{mapped_sys}] Failed transferring {item.name}")
                    if del_old and upgrades:
                        old_rels = [r for _, rlist in upgrades for r in rlist]
                        delete_remote_old_files(t_cfg, dst_sys_dir, old_rels)
                    time.sleep(pacing["batch_pause_s"])

            if consumed_sources and not all_errors:
                self._set_progress(100, f"Cleanup: moving {len(consumed_sources)} source item(s) to Trash...")
                for src_item in sorted(consumed_sources):
                    move_to_trash(src_item)
                self.log(f"[CLEANUP] Moved {len(consumed_sources)} processed source item(s) to Trash/Recycle Bin.")
        finally:
            shutil.rmtree(stage_root, ignore_errors=True)
            log_path = APP_DIR / f"RomSyncStudio_run_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            log_path.write_text("\n".join(self.log_lines) + "\n", encoding="utf-8")
            self._set_progress(100, "Complete — all tasks finished.")
            self.log(f"Run complete. Log saved to: {log_path}")
            if all_errors:
                send_error_toast("RomSyncStudio - Errors Occurred", f"{len(all_errors)} item(s) failed. Check {log_path.name}.")
            self.after(0, lambda: self.start_btn.config(state="normal"))


if __name__ == "__main__":
    app = RomSyncStudioApp()
    app.mainloop()











