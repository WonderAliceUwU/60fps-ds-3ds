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
     "completion": 85,                    # optional: % done, shown in the README table
     "known_issues": ["optional", "list"],
     "guard": ["02000DF8", "F0096325"],   # optional, see below
     "blocks": true}                      # optional: deliver runs of writes as block writes (type E)

"guard" (address, value): every delivered part is wrapped in "5<addr> <value>" ... "D2000000 00000000",
so nothing is written until that word of the game's own code is in RAM. Needed when the emulator boots
through the DS firmware with cheats already on (melonDS on the Retroid): without it, code patches land
in the firmware menu's memory and the game never starts (white screen). Pick a word that is never patched.

`codes.txt` format: one "ADDRESS VALUE" line (hex), comments with '#'.
A "## Title" line starts a group; it is only for reading, except "## Optional: <Name>. <comment>":
that group becomes its own cheat <Name> (an extra the player can enable or not), outside the parts.
Conditional codes (3-A ... D0/D2) are allowed; parts are cut only where no condition is open.

melonDS on the Retroid only keeps ONE imported XML (importing another wipes the
previous one), so `cheats/master.xml` holds ALL of the player's cheats. This script
replaces only the given game's folder and leaves everything else untouched.
Each cheat holds at most 18 pairs, because longer cheats get cut off on the Retroid. To fit more,
runs of 3+ consecutive 32-bit writes are delivered as AR block writes (type E, see pack).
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


def read_codes(path: str, optional: bool = True) -> List[Code]:
    """All codes in file order (optional extras included unless optional=False)."""
    return [c for t, codes in read_groups(path) if optional or not is_optional(t) for c in codes]


def is_optional(title: Optional[str]) -> bool:
    return bool(title) and title.lower().startswith("optional:")


def optional_name(title: str) -> str:
    return re.split(r"\. |: | \(", title.split(":", 1)[1].strip(), 1)[0].rstrip(". ")


def split_groups(groups):
    """(main groups, [(extra cheat name, codes)])."""
    main = [(t, cs) for t, cs in groups if not is_optional(t)]
    extras = [(optional_name(t), cs) for t, cs in groups if is_optional(t)]
    return main, extras


def depth_after(codes: List[Code]) -> List[int]:
    """Open-condition depth after each code."""
    d, out = 0, []
    for a, _ in codes:
        t = a >> 28
        if a >> 24 == 0xD0:
            d = max(0, d - 1)
        elif a >> 24 == 0xD2:
            d = 0
        elif 3 <= t <= 0xA:
            d += 1
        out.append(d)
    return out


def load_game(gdir: str) -> dict:
    with open(os.path.join(gdir, "game.json"), encoding="utf-8") as f:
        return json.load(f)


def gameid(rom: str) -> str:
    """Game code + inverted CRC32 of the first 0x200 header bytes (R4/melonDS cheat format)."""
    h = open(rom, "rb").read(0x200)
    return f"{h[12:16].decode('ascii')} {zlib.crc32(h) ^ 0xFFFFFFFF:08X}"


def check(gdir: str) -> List[Code]:
    groups = read_groups(os.path.join(gdir, "codes.txt"))
    main, extras = split_groups(groups)
    codes = [c for _, cs in main for c in cs]
    errors, seen = [], {}
    for name, cs in [("main", codes)] + extras:
        if cs and depth_after(cs)[-1]:
            errors.append(f"{name}: a condition is not closed with D0000000/D2000000 at the end")
    for a, v in [c for _, cs in groups for c in cs]:
        t, addr = a >> 28, a & 0x0FFFFFFF
        if a >> 24 in (0xD0, 0xD2):
            continue
        if t > 0xA:
            errors.append(f"{a:08X}: type {t:X} (special), review by hand")
        if (t == 0 or 3 <= t <= 6) and addr % 4 or (t == 1 or t >= 7) and addr % 2:
            errors.append(f"{a:08X}: address not aligned for its size")
        if not 0x02000000 <= addr < 0x02400000:
            errors.append(f"{a:08X}: outside main RAM (0x02000000-0x023FFFFF)")
        if t <= 2 and a in seen and seen[a] != v:
            errors.append(f"{a:08X}: duplicated with different values ({seen[a]:08X} and {v:08X})")
        seen[a] = v
    guard, blocks = load_game(gdir).get("guard"), load_game(gdir).get("blocks", False)
    print(f"{len(codes)} codes, {len(chunked(codes, guard, blocks))} parts of up to {PAIRS_PER_CHEAT}."
          + (" Each part guarded." if guard else "")
          + "".join(f" Extra \"{n}\": {len(cs)} codes, {len(chunked(cs, guard, blocks))} part(s)." for n, cs in extras))
    for e in errors:
        print("ERROR", e)
    if errors:
        raise SystemExit(1)
    return codes


def pack(codes: List[Code]) -> List[dict]:
    """Items to deliver: single codes, and runs of 3+ plain 32-bit writes to consecutive addresses as
    one AR block write "EXXXXXXX <bytes>" + data lines (2 words each), which melonDS (also on Android)
    supports and skips correctly inside false conditions. Each item: {"lines", "depth" (open
    conditions before it), "after" (after it), "block": list of (addr, value) words or None}."""
    depth = [0] + depth_after(codes)
    items, i = [], 0
    while i < len(codes):
        n = 1
        if codes[i][0] >> 28 == 0:
            while (i + n < len(codes) and codes[i + n][0] >> 28 == 0
                   and codes[i + n][0] == codes[i][0] + 4 * n):
                n += 1
        if n >= 3:
            items.append(block_item(codes[i:i + n], depth[i]))
        else:
            n = 1
            items.append({"lines": [codes[i]], "depth": depth[i], "after": depth[i + 1], "block": None})
        i += n
    return items


def block_item(words: List[Code], depth: int) -> dict:
    vals = [v for _, v in words] + ([0] if len(words) % 2 else [])
    lines = [(0xE0000000 | words[0][0], 4 * len(words))] + list(zip(vals[0::2], vals[1::2]))
    return {"lines": lines, "depth": depth, "after": depth, "block": words}


def chunked(codes: List[Code], guard=None, blocks=False) -> List[List[Code]]:
    """Parts of at most PAIRS_PER_CHEAT lines (packed with block writes, see pack), cut only where
    no condition is open, each wrapped in the game's guard condition if it has one (game.json "guard").
    With blocks (game.json "blocks": true) runs of writes become block writes; one that does not fit
    is split between parts."""
    size = PAIRS_PER_CHEAT - (2 if guard else 0)
    queue = pack(codes) if blocks else [{"lines": [c], "depth": d0, "after": d1, "block": None}
                                         for c, d0, d1 in zip(codes, [0] + depth_after(codes), depth_after(codes))]
    out, cur, used = [], [], 0
    while queue:
        it = queue.pop(0)
        n = len(it["lines"])
        if used + n <= size:
            cur.append(it); used += n
            continue
        room = size - used
        if it["block"] and it["depth"] == 0 and room >= 3:
            k = 2 * (room - 1)
            head = block_item(it["block"][:k], 0)
            rest = it["block"][k:]
            tail = block_item(rest, 0) if len(rest) >= 3 else None
            cur.append(head)
            queue[:0] = [tail] if tail else [{"lines": [c], "depth": 0, "after": 0, "block": None} for c in rest]
        else:
            j = len(cur)
            while j > 0 and cur[j - 1]["after"]:
                j -= 1
            if j == 0:
                raise SystemExit("a conditional block is longer than one part")
            queue[:0] = cur[j:] + [it]
            cur = cur[:j]
        out.append([c for x in cur for c in x["lines"]]); cur, used = [], 0
    if cur:
        out.append([c for x in cur for c in x["lines"]])
    if guard:
        g = (0x50000000 | int(guard[0], 16), int(guard[1], 16))
        out = [[g] + part + [(0xD2000000, 0)] for part in out]
    return out


def build_folder(codes: List[Code], folder: str, extras=(), guard=None, blocks=False) -> str:
    chunks = chunked(codes, guard, blocks)
    out = ["    <folder>", f"<name>{escape(folder)}</name>"]
    for name, cs in extras:
        ch = chunked(cs, guard, blocks)
        for k, chunk in enumerate(ch, 1):
            body = " ".join(f"{a:08X} {v:08X}" for a, v in chunk)
            label = name if len(ch) == 1 else f"{name} part {k} of {len(ch)}"
            note = "Optional extra." + (f" Enable all {len(ch)} parts." if len(ch) > 1 else "")
            out += ["<cheat>", f"<name>{escape(label)}</name>", f"<note>{escape(note)}</note>",
                    f"<codes>{body}</codes>", "</cheat>"]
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
    _, extras = split_groups(read_groups(os.path.join(gdir, "codes.txt")))
    folder_name = g.get("folder", "60 FPS")
    xml = open(master, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in xml else "\n"
    folder = build_folder(codes, folder_name, extras, g.get("guard"), g.get("blocks", False)).replace("\n", nl)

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
    groups, extras = split_groups(groups)
    codes = [c for _, cs in groups for c in cs]
    chunks = chunked(codes, g.get("guard"), g.get("blocks", False))
    status = g.get("status", "wip")
    title = public_title(g)
    out = [f"<!-- {GENERATED.format(short=short)} -->", f"# {title}: 60 fps", ""]
    if g.get("summary"):
        out += [g["summary"], ""]
    out += [
        f"- **Status:** {STATUS.get(status, status)}",
        *([f"- **Completion:** {g['completion']}%"] if "completion" in g else []),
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
    for name, cs in extras:
        ch = chunked(cs, g.get("guard"), g.get("blocks", False))
        out += [f"## Optional: {name}", "",
                "Not needed for 60 fps: add it as its own cheat only if you want it"
                + (f" (all {len(ch)} parts)." if len(ch) > 1 else "."), ""]
        for k, chunk in enumerate(ch, 1):
            if len(ch) > 1:
                out += [f"### {name}, part {k} of {len(ch)}", ""]
            out += ["```"] + [f"{a:08X} {v:08X}" for a, v in chunk] + ["```", ""]
    out += [f"Source with comments: [games/{short}/codes.txt](../games/{quote(short)}/codes.txt)", ""]
    return "\n".join(out)


def render_xml(short: str, g: dict, codes: List[Code], extras=()) -> str:
    folder = build_folder(codes, g.get("folder", "60 FPS"), extras, g.get("guard"), g.get("blocks", False))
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
        main, extras = split_groups(groups)
        codes = [c for _, cs in main for c in cs]
        if not codes:
            print(f"{short}: skipped (no codes yet)")
            continue
        check(gdir)
        base = safe_filename(public_title(g))
        md_path, xml_path = (os.path.join(CHEATS, base + ext) for ext in (".md", ".xml"))
        changed = write_if_changed(md_path, render_md(short, g, groups))
        changed |= write_if_changed(xml_path, render_xml(short, g, codes, extras))
        md.parse(xml_path)
        written |= {md_path, xml_path}
        rows.append((public_title(g), base, g))
        print(f"{short}: cheats/{base}.md/.xml {'updated' if changed else 'unchanged'}")
    for path in glob.glob(os.path.join(CHEATS, "*.md")) + glob.glob(os.path.join(CHEATS, "*.xml")):
        if path not in written and is_generated(path):
            os.remove(path)
            print(f"removed stale {os.path.relpath(path, ROOT)}")

    # 3DS games (games3ds/<g>/game.json: "cheats" = path the README links to, optional
    # "cheats_label" = its link text, default "Azahar cheats")
    for gj in sorted(glob.glob(os.path.join(ROOT, "games3ds", "*", "game.json"))):
        g = json.load(open(gj, encoding="utf-8"))
        if g.get("status") in STATUS:
            rows.append((g["name"], None, g))
            print(f"{os.path.basename(os.path.dirname(gj))}: 3DS row")
        # Other people's patches for the same game (credited, linked, never copied here):
        # "community": [{"name", "gameid", "by", "url", "label", optional "completion"}]
        for c in g.get("community", []):
            rows.append((c["name"], "community", c))

    def completion(g):
        c = g.get("completion")
        return "—" if c is None else f"{c}%"

    table = [TABLE_START, "| Game | System | Status | Completion | Game ID | Cheat |",
             "|---|---|---|---|---|---|"]
    for title, base, g in sorted(rows, key=lambda r: r[0].lower()):
        if base == "community":
            table.append(f"| {title} | 3DS | Community patch by {g['by']} | {completion(g)} | "
                         f"`{g['gameid']}` | [{g['label']}]({g['url']}) |")
            continue
        if base is None:
            link = (f"[{g.get('cheats_label', 'Azahar cheats')}]({quote(g['cheats'])})" if "cheats" in g
                    else "not public yet")   # e.g. a mod made of patched game files
            system = "3DS"
        else:
            q = quote(base)
            link = f"[code](cheats/{q}.md) · [melonDS .xml](cheats/{q}.xml)"
            system = "DS"
        table.append(f"| {title} | {system} | {STATUS_SHORT[g['status']]} | {completion(g)} | "
                     f"`{g['gameid']}` | {link} |")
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
