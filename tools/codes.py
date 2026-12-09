"""Action Replay codes: validate, build the single cheat XML, compute the game ID.

    python tools/codes.py check  games/<game>
    python tools/codes.py gameid roms/<rom>.nds
    python tools/codes.py xml    games/<game>      # updates cheats/master.xml

`games/<game>/game.json`:
    {"name": "Spider-Man - Web of Shadows (USA)", "rom": "roms/....nds",
     "gameid": "CS5E 87DEB62E", "folder": "60 FPS"}

`codes.txt` format: one "ADDRESS VALUE" line (hex), comments with '#'.
A "## Title" line starts a group; it is only for reading, the XML ignores it.

melonDS on the Retroid only keeps ONE imported XML (importing another wipes the
previous one), so `cheats/master.xml` holds ALL of the player's cheats. This script
replaces only the given game's folder and leaves everything else untouched.
Each cheat holds at most 18 pairs, because longer cheats get cut off on the Retroid.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import zlib
from typing import List, Tuple
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER = os.path.join(ROOT, "cheats", "master.xml")
PAIRS_PER_CHEAT = 18

Code = Tuple[int, int]


def read_codes(path: str) -> List[Code]:
    codes = []
    for n, line in enumerate(open(path, encoding="utf-8"), 1):
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) != 2 or not all(re.fullmatch(r"[0-9A-Fa-f]{8}", p) for p in parts):
            raise SystemExit(f"{path}:{n}: invalid line: {line!r}")
        codes.append((int(parts[0], 16), int(parts[1], 16)))
    return codes


def load_game(gdir: str) -> dict:
    with open(os.path.join(gdir, "game.json"), encoding="utf-8") as f:
        return json.load(f)


def gameid(rom: str) -> str:
    """Game code + inverted CRC32 of the first 0x200 header bytes (R4/melonDS cheat format)."""
    h = open(rom, "rb").read(0x200)
    return f"{h[12:16].decode('ascii')} {zlib.crc32(h) ^ 0xFFFFFFFF:08X}"


def check(gdir: str) -> List[Code]:
    codes = read_codes(os.path.join(gdir, "codes.txt"))
    errors, seen = [], {}
    for a, v in codes:
        t, addr = a >> 28, a & 0x0FFFFFFF
        if t > 2:
            errors.append(f"{a:08X}: type {t:X} (conditional/special), review by hand")
        if t == 0 and addr % 4 or t == 1 and addr % 2:
            errors.append(f"{a:08X}: address not aligned for its size")
        if not 0x02000000 <= addr < 0x02400000:
            errors.append(f"{a:08X}: outside main RAM (0x02000000-0x023FFFFF)")
        if a in seen and seen[a] != v:
            errors.append(f"{a:08X}: duplicated with different values ({seen[a]:08X} and {v:08X})")
        seen[a] = v
    parts = -(-len(codes) // PAIRS_PER_CHEAT)
    print(f"{len(codes)} codes, {parts} parts of up to {PAIRS_PER_CHEAT}.")
    for e in errors:
        print("ERROR", e)
    if errors:
        raise SystemExit(1)
    return codes


def build_folder(codes: List[Code], folder: str) -> str:
    chunks = [codes[i:i + PAIRS_PER_CHEAT] for i in range(0, len(codes), PAIRS_PER_CHEAT)]
    out = ["    <folder>", f"<name>{escape(folder)}</name>"]
    for k, chunk in enumerate(chunks, 1):
        body = " ".join(f"{a:08X} {v:08X}" for a, v in chunk)
        out += [
            "<cheat>",
            f"<name>{escape(folder)} part {k} of {len(chunks)}</name>",
            f"<note>Enable ALL {len(chunks)} parts. A single long cheat gets cut off.</note>",
            f"<codes>{body}</codes>",
            "</cheat>",
        ]
    out.append("    </folder>")
    return "\n".join(out)


def update_xml(gdir: str, master: str = MASTER) -> str:
    g = load_game(gdir)
    codes = check(gdir)
    folder_name = g.get("folder", "60 FPS")
    xml = open(master, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in xml else "\n"
    folder = build_folder(codes, folder_name).replace("\n", nl)

    gid = re.escape(g["gameid"])
    game_re = re.compile(r"(<game>(?:(?!</game>).)*?<gameid>" + gid + r"</gameid>)(.*?)(</game>)", re.S)
    m = game_re.search(xml)
    if m:
        fold_re = re.compile(r"\s*<folder>\s*<name>" + re.escape(escape(folder_name)) + r"</name>.*?</folder>", re.S)
        inner = fold_re.sub("", m.group(2)).rstrip()
        new_game = m.group(1) + inner + nl + folder + nl + "  " + m.group(3)
        xml = xml[:m.start()] + new_game + xml[m.end():]
        action = "updated"
    else:
        new_game = (f"  <game>\n    <name>{escape(g['name'])}</name>\n    <gameid>{g['gameid']}</gameid>\n"
                    f"{folder}\n  </game>\n").replace("\n", nl)
        xml = xml.replace("</codelist>", new_game + "</codelist>")
        action = "added"

    shutil.copy2(master, master + ".bak")
    with open(master, "w", encoding="utf-8", newline="") as f:
        f.write(xml)
    import xml.dom.minidom as md  # make sure it is still valid XML
    md.parse(master)
    print(f"{g['name']}: {action} in {os.path.relpath(master, ROOT)} (backup in .bak)")
    return master


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    cmd, arg = sys.argv[1], sys.argv[2]
    if cmd == "check":
        check(arg)
    elif cmd == "gameid":
        print(gameid(arg))
    elif cmd == "xml":
        update_xml(arg)
    else:
        raise SystemExit(__doc__)
