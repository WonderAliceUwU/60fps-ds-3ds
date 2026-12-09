"""Action Replay codes: validate, build the single cheat XML, compute the game ID,
export the public per-game cheat files.

    python tools/codes.py check  games/<game>
    python tools/codes.py gameid roms/<rom>.nds
    python tools/codes.py xml    games/<game>      # updates cheats/master.xml (+ export)
    python tools/codes.py export                   # cheats/<Game>.md/.xml + README table

`games/<game>/game.json`:
    {"name": "Spider-Man - Web of Shadows (USA)", "rom": "roms/....nds",
     "gameid": "CS5E 87DEB62E", "folder": "60 FPS",
     "status": "done" | "wip", "summary": "one line for players",
     "known_issues": ["optional", "list"]}

`codes.txt` format: one "ADDRESS VALUE" line (hex), comments with '#'.
A "## Title" line starts a group; it is only for reading, the XML ignores it.

melonDS on the Retroid only keeps ONE imported XML (importing another wipes the
previous one), so `cheats/master.xml` holds ALL of the player's cheats. This script
replaces only the given game's folder and leaves everything else untouched.
Each cheat holds at most 18 pairs, because longer cheats get cut off on the Retroid.
"""
from __future__ import annotations

import glob
import json
import os
import re
import shutil
import sys
import zlib
from typing import List, Optional, Tuple
from urllib.parse import quote
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER = os.path.join(ROOT, "cheats", "master.xml")
PAIRS_PER_CHEAT = 18

Code = Tuple[int, int]


def read_groups(path: str) -> List[Tuple[Optional[str], List[Code]]]:
    """[(title of the "## " group or None, codes)] in file order."""
    groups: List[Tuple[Optional[str], List[Code]]] = [(None, [])]
    in_header = False
    for n, raw in enumerate(open(path, encoding="utf-8"), 1):
        stripped = raw.strip()
        if stripped.startswith("##"):
            if not in_header:  # consecutive "##" lines continue the same heading
                groups.append((stripped.lstrip("#").strip(), []))
            in_header = True
            continue
        in_header = False
        line = stripped.split("#", 1)[0].strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) != 2 or not all(re.fullmatch(r"[0-9A-Fa-f]{8}", p) for p in parts):
            raise SystemExit(f"{path}:{n}: invalid line: {line!r}")
        groups[-1][1].append((int(parts[0], 16), int(parts[1], 16)))
    return [g for g in groups if g[1]]


def read_codes(path: str) -> List[Code]:
    return [c for _, codes in read_groups(path) for c in codes]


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


def chunked(codes: List[Code]) -> List[List[Code]]:
    return [codes[i:i + PAIRS_PER_CHEAT] for i in range(0, len(codes), PAIRS_PER_CHEAT)]


def build_folder(codes: List[Code], folder: str) -> str:
    chunks = chunked(codes)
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
    export()
    return master


# ---------------------------------------------------------------- public export
# One clean file per game in cheats/ for people browsing the repo, plus a table in
# README.md. Always generated from codes.txt + game.json, never edited by hand.

CHEATS = os.path.join(ROOT, "cheats")
README = os.path.join(ROOT, "README.md")
GENERATED = "Generated by tools/codes.py export from games/{short}/codes.txt. Do not edit by hand."
TABLE_START = "<!-- cheats-table:start (generated by tools/codes.py export) -->"
TABLE_END = "<!-- cheats-table:end -->"
REGIONS = {"E": "USA", "P": "Europe", "J": "Japan", "K": "Korea", "D": "Germany", "F": "France",
           "I": "Italy", "S": "Spain", "U": "Australia", "O": "USA, Europe"}
STATUS = {
    "done": "Done: played on a Retroid Pocket Duo (melonDS)",
    "wip": "Work in progress: measured in DeSmuME only, not checked on a device yet",
}
STATUS_SHORT = {"done": "Done", "wip": "Work in progress"}


def public_title(g: dict) -> str:
    """Clean game title with region, e.g. "Spider-Man 3 (USA)"."""
    name = g["name"].strip()
    region = REGIONS.get(g["gameid"][3:4])
    if "(" in name or not region:
        return name
    return f"{name} ({region})"


def safe_filename(title: str) -> str:
    return re.sub(r'[\\/:*?"<>|]', "-", title)


def render_md(short: str, g: dict, groups) -> str:
    codes = [c for _, cs in groups for c in cs]
    chunks = chunked(codes)
    status = g.get("status", "wip")
    title = public_title(g)
    out = [f"<!-- {GENERATED.format(short=short)} -->", f"# {title}: 60 fps", ""]
    if g.get("summary"):
        out += [g["summary"], ""]
    out += [
        f"- **Status:** {STATUS.get(status, status)}",
        f"- **Game ID:** `{g['gameid']}`",
        f"- **Codes:** {len(codes)} lines in {len(chunks)} part{'s' if len(chunks) > 1 else ''}",
        f"- **melonDS import file:** [{safe_filename(title)}.xml]({quote(safe_filename(title))}.xml)",
        "",
    ]
    if g.get("known_issues"):
        out += ["**Known issues:**", ""] + [f"- {i}" for i in g["known_issues"]] + [""]
    # only the short name of each "## " group: the text before the first ": " or " ("
    titles = [re.split(r": | \(", t, 1)[0].rstrip(". ") for t, _ in groups if t]
    if titles:
        out += ["**What the code changes:**", ""] + [f"- {t}" for t in titles] + [""]
    out += [
        "## How to use",
        "",
        (f"Add every part below as an Action Replay cheat and enable **all {len(chunks)}**. "
         f"Parts hold at most {PAIRS_PER_CHEAT} lines because melonDS on Android cuts longer cheats off."
         if len(chunks) > 1 else "Add the code below as an Action Replay cheat and enable it.")
        + " On melonDS you can instead import the `.xml` file (Cheats, Import).",
        "",
    ]
    for k, chunk in enumerate(chunks, 1):
        if len(chunks) > 1:
            out += [f"### Part {k} of {len(chunks)}", ""]
        out += ["```"] + [f"{a:08X} {v:08X}" for a, v in chunk] + ["```", ""]
    out += [f"Source with comments: [games/{short}/codes.txt](../games/{quote(short)}/codes.txt)", ""]
    return "\n".join(out)


def render_xml(short: str, g: dict, codes: List[Code]) -> str:
    folder = build_folder(codes, g.get("folder", "60 FPS"))
    return (f"<?xml version='1.0' encoding='UTF-8'?>\n<!-- {GENERATED.format(short=short)} -->\n"
            f"<codelist>\n  <name>{escape(public_title(g))} 60 fps</name>\n  <game>\n"
            f"    <name>{escape(g['name'])}</name>\n    <gameid>{g['gameid']}</gameid>\n"
            f"{folder}\n  </game>\n</codelist>\n")


def is_generated(path: str) -> bool:
    with open(path, encoding="utf-8", errors="replace") as f:
        return "Generated by tools/codes.py export" in f.read(400)


def write_if_changed(path: str, text: str) -> bool:
    if os.path.exists(path) and open(path, encoding="utf-8").read() == text:
        return False
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return True


def export() -> None:
    """Regenerate cheats/<Game>.md and .xml for every game, and the README table."""
    import xml.dom.minidom as md
    rows, written = [], set()
    for gdir in sorted(glob.glob(os.path.join(ROOT, "games", "*", "game.json"))):
        gdir = os.path.dirname(gdir)
        short = os.path.basename(gdir)
        g = load_game(gdir)
        if g.get("status") not in STATUS:
            print(f"{short}: skipped (game.json has no status \"done\"/\"wip\")")
            continue
        groups = read_groups(os.path.join(gdir, "codes.txt"))
        codes = [c for _, cs in groups for c in cs]
        if not codes:
            print(f"{short}: skipped (no codes yet)")
            continue
        check(gdir)
        base = safe_filename(public_title(g))
        md_path, xml_path = (os.path.join(CHEATS, base + ext) for ext in (".md", ".xml"))
        changed = write_if_changed(md_path, render_md(short, g, groups))
        changed |= write_if_changed(xml_path, render_xml(short, g, codes))
        md.parse(xml_path)
        written |= {md_path, xml_path}
        rows.append((public_title(g), base, g))
        print(f"{short}: cheats/{base}.md/.xml {'updated' if changed else 'unchanged'}")
    for path in glob.glob(os.path.join(CHEATS, "*.md")) + glob.glob(os.path.join(CHEATS, "*.xml")):
        if path not in written and is_generated(path):
            os.remove(path)
            print(f"removed stale {os.path.relpath(path, ROOT)}")

    table = [TABLE_START, "| Game | Status | Game ID | Cheat |", "|---|---|---|---|"]
    for title, base, g in sorted(rows, key=lambda r: r[0].lower()):
        q = quote(base)
        table.append(f"| {title} | {STATUS_SHORT[g['status']]} | `{g['gameid']}` | "
                     f"[code](cheats/{q}.md) · [melonDS .xml](cheats/{q}.xml) |")
    table.append(TABLE_END)
    readme = open(README, encoding="utf-8").read()
    if TABLE_START not in readme:
        raise SystemExit(f"README.md has no {TABLE_START!r} marker")
    head, rest = readme.split(TABLE_START, 1)
    tail = rest.split(TABLE_END, 1)[1]
    if write_if_changed(README, head + "\n".join(table) + tail):
        print("README.md table updated")


if __name__ == "__main__":
    if sys.argv[1:] == ["export"]:
        export()
        raise SystemExit(0)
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
