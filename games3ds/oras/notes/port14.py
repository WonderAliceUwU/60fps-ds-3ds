"""Port patch60.HOOKS (v1.0) to Omega Ruby v1.4 by instruction patterns.

Each hook site is a window of v1.0 instructions around the hook (B/BL offsets masked, since
code moved); the window must match exactly once in the v1.4 binary (code.bin or the same CRO).
Inputs (not in git):
  v1.0: roms/Pokemon Omega Ruby.3ds (code.bin cached in out/oras/code.bin)
  v1.4: out/oras14/code.bin and out/oras14/cro/DllField.cro, DllBattle.cro (extracted from the
        decrypted update's RomFS: `port14.py --extract <update .app>`)

    .venv/bin/python games3ds/oras/notes/port14.py            # table v1.0 -> v1.4 per hook
    .venv/bin/python games3ds/oras/notes/port14.py --extract <decrypted update NCCH .app>

map_code(a) / map_cro(cro, a) map any v1.0 address the same way (used by patch60_14.py).
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "games3ds", "tools"))

CODE_BASE, CRO_BASE = 0x00100000, 0x006F3000
CROS = ("DllField.cro", "DllBattle.cro")
OUT14 = os.path.join(ROOT, "out", "oras14")
CRO14 = os.path.join(OUT14, "cro")


def extract(app):
    """Copy every .cro of a decrypted (NoCrypto) update NCCH's RomFS to out/oras14/cro/."""
    f = open(app, "rb")
    f.seek(0x1B0)
    off = struct.unpack("<I", f.read(4))[0] * 0x200
    f.seek(off)
    h = f.read(0x60)
    assert h[:4] == b"IVFC", "not a decrypted NCCH"
    bs = 1 << struct.unpack_from("<I", h, 0x4C)[0]
    l3 = off + ((0x60 + struct.unpack_from("<I", h, 8)[0] + bs - 1) // bs) * bs
    f.seek(l3)
    hh = struct.unpack("<10I", f.read(40))
    f.seek(l3 + hh[7])
    meta = f.read(hh[8])
    os.makedirs(CRO14, exist_ok=True)
    i, n = 0, 0
    while i < len(meta):
        _, _, doff, size, _, nl = struct.unpack_from("<IIQQII", meta, i)
        name = meta[i + 0x20:i + 0x20 + nl].decode("utf-16le")
        if name.endswith(".cro"):
            f.seek(l3 + hh[9] + doff)
            open(os.path.join(CRO14, name), "wb").write(f.read(size))
            n += 1
        i += 0x20 + ((nl + 3) & ~3)
    return n


_cache = {}


def bins():
    """-> {key: (v1.0 bytes, v1.4 bytes, base)} for 'code' and each CRO."""
    if _cache:
        return _cache
    import build_mod as B
    c10 = os.path.join(ROOT, "out", "oras", "code.bin")
    if not os.path.exists(c10):
        import ctr
        ctr.code(B.ROM, c10)
    _cache["code"] = (open(c10, "rb").read(), open(os.path.join(OUT14, "code.bin"), "rb").read(),
                      CODE_BASE)
    files, f = B.romfs_files(B.ROM)
    for name in CROS:
        o, size = files["/" + name]
        f.seek(o)
        _cache[name] = (f.read(size), open(os.path.join(CRO14, name), "rb").read(), CRO_BASE)
    return _cache


def _masked(words):
    """Mask what moves between builds: B/BL imm24 and the offset of pc-relative ldr literals."""
    out = []
    for w in words:
        if (w >> 25) & 7 == 5:                       # b/bl/blx imm
            out.append((w & 0xFF000000, 0xFF000000))
        elif (w & 0x0F7F0000) == 0x051F0000:         # ldr rX, [pc, #imm]
            out.append((w & 0xFFFFF000, 0xFFFFF000))
        elif (w & 0x0F3F0E00) == 0x0D1F0A00:         # vldr sX/dX, [pc, #imm]
            out.append((w & 0xFFFFFF00, 0xFFFFFF00))
        else:
            out.append((w, 0xFFFFFFFF))
    return out


def _find(new, pat):
    """Offsets in `new` (word aligned) where every (value, mask) of pat matches."""
    n = len(new) // 4
    words = struct.unpack(f"<{n}I", new[:n * 4])
    v0, m0 = pat[0]
    hits = []
    for i in range(n - len(pat) + 1):
        if words[i] & m0 != v0:
            continue
        if all(words[i + k] & m == v for k, (v, m) in enumerate(pat)):
            hits.append(i * 4)
            if len(hits) > 8:
                break
    return hits


def map_addr(key, a):
    """v1.0 address -> (v1.4 address, window used) by a unique masked instruction window."""
    old, new, base = bins()[key]
    off = a - base
    n = len(old) // 4
    for before, after in ((4, 4), (8, 8), (2, 6), (6, 2), (12, 12), (16, 16), (24, 8), (8, 24),
                          (1, 3), (3, 1), (32, 32)):
        lo, hi = off // 4 - before, off // 4 + after + 1
        if lo < 0 or hi > n:
            continue
        words = struct.unpack_from(f"<{hi - lo}I", old, lo * 4)
        pat = _masked(words)
        hits = _find(new, pat)
        if len(hits) == 1:
            return base + hits[0] + before * 4, (before, after)
        if 1 < len(hits) <= 8:  # repeated code (e.g. 3 TransVec::Start variants): same rank
            olds = _find(old, pat)
            if len(olds) == len(hits) and lo * 4 in olds:
                return base + hits[olds.index(lo * 4)] + before * 4, (before, after)
    return None, None


def bl_target(w, at):
    return (at + 8 + (((w & 0xFFFFFF) ^ 0x800000) - 0x800000) * 4) & 0xFFFFFFFF


def map_thunk(key, thunk):
    """Import thunk (`ldr pc,[pc,#-4]` + word): a run of identical thunks, so map a caller
    (bl thunk) instead and decode the v1.4 caller's bl."""
    old, new, base = bins()[key]
    n = len(old) // 4
    words = struct.unpack(f"<{n}I", old[:n * 4])
    for i, w in enumerate(words):
        if (w >> 24) & 0xF in (0xB,) and (w >> 28) != 0xF and bl_target(w, base + i * 4) == thunk:
            a14, _ = map_addr(key, base + i * 4)
            if a14 is not None:
                return bl_target(word14(key, a14), a14)
    return None


def which_cro(a, orig):
    for name in CROS:
        old = bins()[name][0]
        o = a - CRO_BASE
        if 0 <= o <= len(old) - 4 and struct.unpack_from("<I", old, o)[0] == orig:
            yield name


def word14(key, a):
    _, new, base = bins()[key]
    return struct.unpack_from("<I", new, a - base)[0]


def port_hooks():
    """-> {name: (key, v1.0 addr, v1.4 addr or None, v1.4 original word)}"""
    import patch60 as P
    out = {}
    for name, (addr, orig, how, _) in P.HOOKS.items():
        if CRO_BASE <= addr < P.CRO_HI:
            at = addr - 4 if how == "word" else addr
            o = 0xE51FF004 if how == "word" else orig
            keys = list(which_cro(at, o))
            if how == "word":
                import build_mod as B
                keys = [B.WORD_HOOKS[name]]
            key = keys[0] if len(keys) == 1 else None
        else:
            key, at = "code", addr
        if key is None:
            out[name] = (None, addr, None, None)
            continue
        a14 = map_thunk(key, at) if how == "word" else map_addr(key, at)[0]
        if a14 is not None and how == "word":
            assert word14(key, a14) == 0xE51FF004, name
            a14 += 4
        out[name] = (key, addr, a14, word14(key, a14 - 4 if how == "word" else a14)
                     if a14 else None)
    return out


if __name__ == "__main__":
    if "--extract" in sys.argv:
        print(extract(sys.argv[sys.argv.index("--extract") + 1]), "CROs to", CRO14)
        sys.exit()
    import patch60 as P
    for name, (key, a10, a14, w14) in port_hooks().items():
        orig = P.HOOKS[name][1]
        same = "" if w14 is None else ("same" if (w14 == orig or P.HOOKS[name][2] == "word")
                                       else f"DIFF {w14:08X}")
        print(f"{name:7s} {key or '?':14s} {a10:08X} -> "
              f"{'NOT FOUND' if a14 is None else f'{a14:08X} {a14 - a10:+#x}'} {same}")
