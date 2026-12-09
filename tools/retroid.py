"""Retroid Pocket over USB (adb).

    python tools/retroid.py roms [nds|3ds]        # list ROMs
    python tools/retroid.py pull-rom "<name>"     # copy a ROM into roms/
    python tools/retroid.py pull-cheats           # fetch the newest cheat XML from the Retroid
    python tools/retroid.py push-cheats           # upload cheats/master.xml

push-cheats uploads the master as "DS Cheats (all).xml" in the cheats folder without
overwriting any existing file. The player then imports it in melonDS from the cheats menu
(it replaces everything imported before; the master already contains all of it).
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADB = shutil.which("adb") or os.path.expanduser("~/Library/Android/sdk/platform-tools/adb")
SD = "/storage/6F4F-13D5"
ROMS = {"nds": f"{SD}/roms/nds", "3ds": f"{SD}/roms/3ds"}
CHEATS = "/sdcard/Download/Cheats"
PUSH_NAME = "DS Cheats (all).xml"
MASTER = os.path.join(ROOT, "cheats", "master.xml")


def adb(*args: str) -> str:
    r = subprocess.run([ADB, *args], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"adb {' '.join(args)} failed:\n{r.stderr or r.stdout}\n"
                         "Is the Retroid connected over USB with USB debugging enabled?")
    return r.stdout


def ensure_rom(path: str) -> str:
    """ROMs are temporary copies: if roms/<name> is missing, fetch it from the Retroid."""
    if not os.path.exists(path):
        name = os.path.basename(path)
        kind = "3ds" if name.lower().endswith((".3ds", ".cci", ".cia")) else "nds"
        os.makedirs(os.path.dirname(path), exist_ok=True)
        print(f"ROM not in roms/, fetching '{name}' from the Retroid...")
        adb("pull", f"{ROMS[kind]}/{name}", path)
    return path


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    cmd = sys.argv[1]
    if cmd == "roms":
        kind = sys.argv[2] if len(sys.argv) > 2 else "nds"
        print(adb("shell", f"ls '{ROMS[kind]}'"))
    elif cmd == "pull-rom":
        name = sys.argv[2]
        kind = "3ds" if name.lower().endswith((".3ds", ".cci", ".cia")) else "nds"
        if "." not in name:
            name += ".nds"
        os.makedirs(os.path.join(ROOT, "roms"), exist_ok=True)
        adb("pull", f"{ROMS[kind]}/{name}", os.path.join(ROOT, "roms", name))
        print(f"roms/{name}")
    elif cmd == "pull-cheats":
        listing = adb("shell", f"ls -t '{CHEATS}'").split("\n")
        xmls = [l.strip() for l in listing if l.strip().lower().endswith(".xml")]
        if not xmls:
            raise SystemExit("No cheat XML on the Retroid")
        if os.path.exists(MASTER):
            shutil.copy2(MASTER, MASTER + ".before-pull")
        adb("pull", f"{CHEATS}/{xmls[0]}", MASTER)
        print(f"'{xmls[0]}' -> cheats/master.xml")
    elif cmd == "push-cheats":
        adb("push", MASTER, f"{CHEATS}/{PUSH_NAME}")
        print(f"Uploaded to {CHEATS}/{PUSH_NAME}. Import it in melonDS (it contains every cheat).")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
