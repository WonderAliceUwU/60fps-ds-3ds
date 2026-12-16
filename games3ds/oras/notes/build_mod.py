"""Build the ORAS 60 fps patch as an Azahar mod instead of a long Gateway cheat.

Reads the hooks and caves from notes/patch60.py (unchanged) and writes:

  out/oras/mod/000400000011C400/exefs/code.ips      caves + code.bin hooks
  out/oras/mod/000400000011C400/romfs/DllField.cro  field CRO hooks
  out/oras/mod/000400000011C400/romfs/DllBattle.cro battle CRO hooks
  out/oras/mod/enabler.txt                          short cheat: force 60 Hz in field/battle, R = 30

Copy the 000400000011C400 folder to `Azahar/load/mods/` and the enabler entry to
`Azahar/cheats/000400000011C400.txt`. Without the enabler the mod is inert: every cave is gated
on "the engine runs at 60 Hz but the game asked for 30", which never happens unforced.

CRO hooks: both CROs are mapped whole at 0x006F3000 (file offset = address - 0x006F3000; checked:
every hook's original word is at that offset in exactly one of the two files). Import thunks
(`ldr pc,[pc,#-4]` + word) get their word filled by RO at link time, so the "word" hooks of the
cheat (MOTF, MOTB, SEQ) become a `b cave` on the thunk instruction (word - 4) instead; the cave
ends in `ldr pc,=target` and LR is untouched, so it is equivalent. MOTF is a DllField import,
MOTB and SEQ are DllBattle imports (read in field.st / battle_menu.st).

The `bl`/`b` from a CRO to a cave in code.bin is PC-relative, so the mod relies on the CROs being
mapped at 0x006F3000 (the cheat relied on it too, but checked the original word first).

    .venv/bin/python games3ds/oras/notes/build_mod.py [--v14] [--release] [--install <Azahar user dir>]

--v14 builds the v1.4 port instead (patch60_14.py; v1.4 code.bin and CROs from out/oras14/, see
port14.py) into out/oras14/mod/. Same title ID folder: Azahar applies the mod to the update's code.

--release also writes games3ds/oras/release/ (code.ips + a cheat that applies the CRO hooks
itself), the public download: no game files; and games3ds/oras/cheats.txt (Sin contornos + it).
"""
import os
import shutil
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "games3ds", "tools"))
V14 = "--v14" in sys.argv
if V14:
    import patch60_14 as P  # noqa: E402
else:
    import patch60 as P  # noqa: E402

TID = "000400000011C400"
ROM = os.path.join(ROOT, "roms", "Pokemon Omega Ruby.3ds")
OUT = os.path.join(ROOT, "out", "oras14" if V14 else "oras", "mod")
CODE_BIN = os.path.join(ROOT, "out", "oras14" if V14 else "oras", "code.bin")
FLAG_CHEAT = "2%07X" % (P.FLAG - 0x08000000)  # byte write to the 60 Hz flag (D3 offset 0x08000000)
CODE_BASE = 0x00100000
CRO_BASE = 0x006F3000
CROS = tuple(P.GAP) if V14 else ("DllField.cro", "DllBattle.cro")
# word hook -> CRO it belongs to (the other CRO has an unrelated import at that slot)
WORD_HOOKS = {"MOTF": "DllField.cro", "MOTB": "DllBattle.cro", "SEQ": "DllBattle.cro",
              "CUTB0": "DllBattle.cro", "CUTB1": "DllBattle.cro", "CUTB2": "DllBattle.cro"}
THUNK = 0xE51FF004  # ldr pc, [pc, #-4]
ENABLER_NAME = "60 fps (needs the 60 fps mod in load/mods), hold R for 30"


def romfs_files(rom):
    """-> {path: (absolute offset, size)} for every romfs file (decrypted .3ds)."""
    import ctr
    f = open(rom, "rb")
    off, hdr = ctr._ncch(f)
    romfs = off + struct.unpack("<I", hdr[0x1B0:0x1B4])[0] * ctr.MEDIA
    f.seek(romfs)
    iv = f.read(0x5C)
    assert iv[:4] == b"IVFC"
    master = struct.unpack("<I", iv[8:12])[0]
    bs = 1 << struct.unpack("<I", iv[0x4C:0x50])[0]
    l3 = romfs + ((0x60 + master + bs - 1) // bs) * bs
    f.seek(l3)
    h = struct.unpack("<10I", f.read(40))
    f.seek(l3 + h[3])
    dm = f.read(h[4])
    f.seek(l3 + h[7])
    fm = f.read(h[8])
    out = {}

    def walk(doff, path):
        _, _, child, fo, _, _ = struct.unpack("<6I", dm[doff:doff + 24])
        while fo != 0xFFFFFFFF:
            _, sib, data, size, _, nl = struct.unpack("<IIQQII", fm[fo:fo + 32])
            out[path + fm[fo + 32:fo + 32 + nl].decode("utf-16le")] = (l3 + h[9] + data, size)
            fo = sib
        while child != 0xFFFFFFFF:
            _, sib, _, _, _, nl = struct.unpack("<6I", dm[child:child + 24])
            walk(child, path + dm[child + 24:child + 24 + nl].decode("utf-16le") + "/")
            child = sib
    walk(0, "/")
    return out, f


def put(buf, off, orig, new, what):
    have = struct.unpack_from("<I", buf, off)[0]
    if have != orig:
        raise SystemExit(f"{what}: expected {orig:08X} at file offset 0x{off:X}, found {have:08X}")
    struct.pack_into("<I", buf, off, new)


def build():
    import ctr
    caves, hooks = P.layout()
    cros = {}
    if V14:
        for name in CROS:
            cros[name] = bytearray(open(os.path.join(ROOT, "out", "oras14", "cro", name), "rb").read())
    else:
        files, f = romfs_files(ROM)
        for name in CROS:
            o, size = files["/" + name]
            f.seek(o)
            cros[name] = bytearray(f.read(size))
    orig = {n: bytes(b) for n, b in cros.items()}

    code_path = CODE_BIN
    if not os.path.exists(code_path) and not V14:
        ctr.code(ROM, code_path)
    code = bytearray(open(code_path, "rb").read())
    gaps = getattr(P, "GAP", {})
    for a, w in caves.items():
        cro = next((c for c, (lo, hi) in gaps.items() if lo <= a < hi), None)
        if cro:  # v1.4: cave in the padding after the CRO's own text segment
            put(cros[cro], a - P.BASE[cro], 0, w, f"cave {a:08X}")
        else:
            put(code, a - CODE_BASE, 0, w, f"cave {a:08X}")

    report = []
    for name, (addr, o, new) in hooks.items():
        how = P.HOOKS[name][2]
        if how == "word":
            cro = WORD_HOOKS[name]
            at = addr - 4
            word = P.branch(0xEA000000, at, new)  # new = cave address
            put(cros[cro], at - CRO_BASE, THUNK, word, name)
            report.append(f"{name:6s} {cro} thunk {at:08X} -> b {new:08X}")
        elif V14 and P.cro_of(name):
            cro = P.cro_of(name)
            put(cros[cro], addr - P.BASE[cro], o, new, name)
            report.append(f"{name:6s} {cro} {addr:08X}")
        elif P.CRO_LO <= addr < P.CRO_HI:
            hits = [c for c in CROS if len(cros[c]) >= addr - CRO_BASE + 4 and
                    struct.unpack_from("<I", orig[c], addr - CRO_BASE)[0] == o]
            if len(hits) != 1:
                raise SystemExit(f"{name}: original word found in {hits or 'no CRO'}")
            put(cros[hits[0]], addr - CRO_BASE, o, new, name)
            report.append(f"{name:6s} {hits[0]} {addr:08X}")
        else:
            put(code, addr - CODE_BASE, o, new, name)
            report.append(f"{name:6s} code.bin {addr:08X}")

    mod = os.path.join(OUT, TID)
    shutil.rmtree(mod, ignore_errors=True)
    os.makedirs(os.path.join(mod, "exefs"))
    os.makedirs(os.path.join(mod, "romfs"))
    patched = os.path.join(OUT, "code.patched.bin")
    open(patched, "wb").write(code)
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        ctr.ips(code_path, patched, os.path.join(mod, "exefs", "code.ips"))
    os.remove(patched)
    for name, buf in cros.items():
        open(os.path.join(mod, "romfs", name), "wb").write(buf)

    enabler = enabler_cheat(hooks)
    open(os.path.join(OUT, "enabler.txt"), "w").write(enabler)
    return report, enabler


def enabler_cheat(hooks):
    """60 Hz forced while a patched field CRO (DUR hook) or battle CRO (MOTB thunk) is loaded.
    v1.4 also: ENABLE = 1 (0 while R is held) for the VBL hook, which forces 60 Hz in the other
    covered scenes (heartbeat, see patch60_14.VBL_SRC)."""
    dur_addr, _, dur_new = hooks["DUR"]
    motb_at = hooks["MOTB"][0] - 4
    motb_new = P.branch(0xEA000000, motb_at, hooks["MOTB"][2])
    lines = [f"[{ENABLER_NAME}]"]
    for addr, word in ((dur_addr, dur_new), (motb_at, motb_new)):
        lines += [f"5{addr:07X} {word:08X}", "D3000000 08000000", f"{FLAG_CHEAT} 00000000",
                  "DD000000 00000100", f"{FLAG_CHEAT} 00000001", "D2000000 00000000"]
    if hasattr(P, "ENABLE"):
        lines += ["D3000000 00000000", f"{P.ENABLE:08X} 00000001", "DD000000 00000100",
                  f"{P.ENABLE:08X} 00000000", "D2000000 00000000"]
    return "\n".join(lines) + "\n"


RELEASE = os.path.join(ROOT, "games3ds", "oras", "release")
RELEASE_NAME = "60 fps v1.0 (needs code.ips in load/mods), hold R for 30"


def release_cheat(hooks):
    """Public cheat for the release (no game files): every CRO hook written by the cheat, each only
    while its original word is there (both CROs load at 0x006F3000), then the enabler. Works the
    same over a mod that already carries patched CROs (the guards then skip the writes)."""
    lines = [f"[{RELEASE_NAME}]", "D3000000 00000000"]
    for name, (addr, orig, new) in hooks.items():
        if P.CRO_LO <= addr < P.CRO_HI:
            lines += [f"5{addr:07X} {orig:08X}", f"{addr:08X} {new:08X}", "D0000000 00000000"]
    dur_addr, _, dur_new = hooks["DUR"]
    motb_addr, _, motb_new = hooks["MOTB"]
    for addr, word in ((dur_addr, dur_new), (motb_addr, motb_new)):
        lines += [f"5{addr:07X} {word:08X}", "D3000000 08000000", f"{FLAG_CHEAT} 00000000",
                  "DD000000 00000100", f"{FLAG_CHEAT} 00000001", "D2000000 00000000"]
    return "\n".join(lines) + "\n"


def release():
    """games3ds/oras/release/: the files a user installs (code.ips is our code only; no CRO files)."""
    _, hooks = P.layout()
    dst = os.path.join(RELEASE, TID, "exefs")
    os.makedirs(dst, exist_ok=True)
    shutil.copyfile(os.path.join(OUT, TID, "exefs", "code.ips"), os.path.join(dst, "code.ips"))
    path = os.path.join(RELEASE, TID + ".txt")
    open(path, "w").write(release_cheat(hooks))
    # games3ds/oras/cheats.txt (linked from the README): "Sin contornos" + the release cheat. The
    # old TEST entries and the long all-in-one cheat live in notes/cheats_test.txt
    # (`patch60.py --cheat --battle`).
    open(os.path.join(ROOT, "games3ds", "oras", "cheats.txt"), "w").write(
        "[Sin contornos v1.0]\nD3000000 00000000\n00379EB4 00000000\n00379EB8 00000000\n"
        "D2000000 00000000\n\n" + release_cheat(hooks))
    return path


def install(user_dir):
    dst = os.path.join(user_dir, "load", "mods", TID)
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(os.path.join(OUT, TID), dst)
    return dst


if __name__ == "__main__":
    report, enabler = build()
    print("\n".join(report))
    ips = os.path.join(OUT, TID, "exefs", "code.ips")
    print(f"code.ips {os.path.getsize(ips)} bytes; {len(report)} hooks")
    print(enabler, end="")
    if "--release" in sys.argv and not V14:
        print("release:", release())
    if "--install" in sys.argv:
        print("installed to", install(sys.argv[sys.argv.index("--install") + 1]))
