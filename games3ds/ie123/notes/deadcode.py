"""Dead-code candidates in code.bin or ina_main1 (static scan), proven later at runtime by execwatch.py.

A function = a `push {...,lr}` prologue, extended back over any leaf preamble that falls into it (to the
previous return / unconditional branch). It is a candidate when nothing references any address in it from
outside: no b/bl/blx/adr in code.bin or ina_main1, no aligned word (vtables, literal pools, relocated
pointers) in code.bin, the ina_main1 dump or its runtime data segment, and (code.bin) no static.crs
export (CROs import code.bin functions by name through that table: 1129 exported functions).

Inputs (out/ie123/, regenerable): code.bin, ina_main1.mem (relocated dump), ina_main1_data.mem (data
segment 0x86097A0, 0x2CBC bytes, dumped from zeus_play.st), static.crs (romfs /cro/static.crs).

    .venv/bin/python games3ds/ie123/notes/deadcode.py [code|m1] [min_bytes]
"""
import bisect, os, struct, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUT = os.path.join(ROOT, "out", "ie123")
rd = lambda n: open(os.path.join(OUT, n), "rb").read() if os.path.exists(os.path.join(OUT, n)) else b""
C, M, D = rd("code.bin"), rd("ina_main1.mem"), rd("ina_main1_data.mem")
MODS = {"code": (C, 0x100000, 0x100000, 0x258FB0),          # buf, base, text lo, text hi
        "m1": (M, 0xA89000, 0xA89180, 0xC20E9C)}         # segment table at 0xC3C00C
words = lambda b: struct.unpack_from(f"<{len(b) // 4}I", b)


def static_exports():
    S = rd("static.crs")
    if not S:
        return set()
    no, nc = struct.unpack_from("<2I", S, 0xD0)
    return {0x100000 + (t >> 4) for t in (struct.unpack_from("<2I", S, no + 8 * i)[1] for i in range(nc))
            if t & 0xF == 0}


def branches(buf, base, lo, hi, targets):
    W = words(buf)
    for i in range((lo - base) // 4, (hi - base) // 4):
        w, a = W[i], base + 4 * i
        if (w & 0x0E000000) == 0x0A000000 and (w >> 28) != 0xF:            # b/bl
            targets.setdefault(a + 8 + 4 * ((w & 0xFFFFFF) - ((w & 0x800000) << 1)), []).append(a)
        elif (w >> 25) == 0x7D:                                             # blx imm
            targets.setdefault(a + 8 + 4 * ((w & 0xFFFFFF) - ((w & 0x800000) << 1)) + ((w >> 23) & 2),
                               []).append(a)
        elif (w & 0x0FEF0000) in (0x028F0000, 0x024F0000):                  # adr (add/sub rX, pc, #imm)
            r = 2 * ((w >> 8) & 15)
            imm = (((w & 0xFF) >> r) | ((w & 0xFF) << (32 - r))) & 0xFFFFFFFF if r else w & 0xFF
            targets.setdefault((a + 8 + (imm if w & 0x00800000 else -imm)) & ~3, []).append(a)


def term(w):
    return (w == 0xE12FFF1E or (w & 0xFFFF8000) == 0xE8BD8000 or (w & 0xFF000000) == 0xEA000000
            or (w & 0xFFFFF000) == 0xE49DF000 or (w & 0x0FFFF000) == 0x059FF000)


def candidates(mod="m1"):
    """-> [(start, end)] unreferenced functions of mod (start = first word, possibly a preamble)."""
    buf, base, lo, hi = MODS[mod]
    W = words(buf)
    starts = [base + 4 * i for i in range((lo - base) // 4, (hi - base) // 4)
              if (W[i] & 0x0FFF4000) == 0x092D4000]
    ss, ext = set(starts), []
    for s in starts:
        a = s
        while a - 4 >= lo and not term(W[(a - 4 - base) // 4]) and a - 4 not in ss:
            a -= 4
        ext.append(a)
    targets = {}
    for b, bs, l, h in MODS.values():
        branches(b, bs, l, h, targets)
    ptrs = {w & ~1 for b in (C, M, D) for w in words(b) if lo <= w < hi}
    if mod == "code":
        ptrs |= static_exports()
    keys, out = sorted(set(targets) | ptrs), []
    for s, e in zip(ext, ext[1:] + [hi]):
        i, ok = bisect.bisect_left(keys, s), True
        while ok and i < len(keys) and keys[i] < e:
            t = keys[i]
            ok = t not in ptrs and all(s <= x < e for x in targets.get(t, []))
            i += 1
        if ok:
            out.append((s, e))
    return out


if __name__ == "__main__":
    mod = sys.argv[1] if len(sys.argv) > 1 else "code"
    mn = int(sys.argv[2], 0) if len(sys.argv) > 2 else 0x100
    c = candidates(mod)
    print(f"{mod}: {len(c)} unreferenced functions, {sum(e - s for s, e in c):#x} bytes")
    for s, e in sorted(c, key=lambda r: r[0] - r[1])[:20]:
        if e - s >= mn:
            print(f"{s:#x}-{e:#x} {e - s:#x}")
