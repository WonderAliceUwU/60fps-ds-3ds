"""Free cave space inside ina_main1.cro by removing the port's leftover `nop`s from functions, in place.

ina_main1 has ~8500 `nop` (0xE320F000) words left by the DS -> 3DS port. The romfs CRO is replaced
wholesale by the mod, so a function can be rewritten more compactly where it is; no dead-code proof needed.

Method, per region [lo, hi) (whole functions):
- Fixed words never move: literal pool entries (targets of pc-relative loads), words the CRO loader
  relocates (they differ between the CRO file and the loaded dump; the relocation table points at their
  offset), jump-table bodies (`add pc, pc, rX, lsl #2` and the branches after it).
- Between fixed words, a run of code is packed: nops dropped, every pc-relative instruction re-encoded
  (b/bl/blx imm, ldr*/vldr literal, adr). The run must end in an unconditional terminator (return, `b`,
  `pop {..pc}`), so nothing falls through into the freed words, which are left at the end of the run.
- Refused (region not compacted): a branch from outside the region into it (other than its first word),
  an aligned pointer into it (other than its first word), any other instruction that reads pc.

    .venv/bin/python games3ds/ie123/notes/compact.py <lo> <hi>       # report free blocks
    .venv/bin/python games3ds/ie123/notes/compact.py --scan [n]     # best functions to compact

Use from patch60: `compact(lo, hi)` -> ({addr: (orig, new)} for the whole region, [(free_lo, free_hi)]).
Free blocks are filled with the original words in `patches()` until a cave takes them.
"""
import bisect, os, struct, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
OUT = os.path.join(ROOT, "out", "ie123")
# Which CRO: 1 = ina_main1 (default), 2 = ina_main2 (IE2). A second copy for IE2 is loaded with load(2), which
# sets CRO_N before running this file (both can live in one process: patch60 uses IE1's, ie2_match IE2's).
CRO_N = globals().get("CRO_N", int(os.environ.get("COMPACT_CRO", "1")))
if CRO_N == 0:
    # code.bin itself (session 11): not relocated, so the "file" and the "dump" are the same bytes
    BASE, TLO, THI, _NAME = 0x100000, 0x100000, 0x258FB0, "code"
elif CRO_N == 2:
    # ina_main2 (dumped from states/ie2_ko.st); data segment 0x8566068+0x3664 dumped to ina_main2_data.mem
    BASE, TLO, THI, _NAME = 0x9EC000, 0x9EC180, 0xBFD618, "ina_main2"
else:
    BASE, TLO, THI, _NAME = 0xA89000, 0xA89180, 0xC20E9C, "ina_main1"
NOP = 0xE320F000
if CRO_N == 0:
    _M = _F = open(os.path.join(OUT, "code.bin"), "rb").read()
else:
    _M = open(os.path.join(OUT, _NAME + ".mem"), "rb").read()
    _F = open(os.path.join(OUT, _NAME + ".cro"), "rb").read()


def load(n):
    """A separate instance of this module for CRO n (1 or 2)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(f"compact{n}", os.path.abspath(__file__))
    m = importlib.util.module_from_spec(spec)
    m.CRO_N = n
    spec.loader.exec_module(m)
    return m
W = struct.unpack_from(f"<{(THI - BASE) // 4}I", _M, 0)
WF = struct.unpack_from(f"<{(THI - BASE) // 4}I", _F, 0)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.detail = False


def w(a):
    return W[(a - BASE) // 4]


def btarget(a, x):
    return a + 8 + 4 * ((x & 0xFFFFFF) - ((x & 0x800000) << 1))


_ext = None


def ext_refs():
    """{target: [sources]} for every b/bl/blx in ina_main1 text, and the set of aligned pointers into text
    (from the dump, its data segment and code.bin)."""
    global _ext
    if _ext is None:
        sys.path.insert(0, HERE)
        import deadcode as D
        t = {}
        D.branches(D.C, 0x100000, 0x100000, 0x258FB0, t)
        if CRO_N == 0:      # code.bin: branches from every CRO dump, pointers from every dump and data segment,
            # static.crs exports (CROs import code.bin functions by name)
            bufs = [D.C, D.D, D.rd("ina_main2_data.mem")]
            for name, base in (("ina_main1.mem", 0xA89000), ("ina_main2.mem", 0x9EC000), ("ina_menu.mem", 0xCA1000)):
                b = D.rd(name)
                assert b, name + " missing"
                D.branches(b, base, base, base + len(b) // 4 * 4, t)
                bufs.append(b)
            ptrs = {x & ~1 for b in bufs for x in D.words(b) if TLO <= x < THI} | D.static_exports()
            _ext = (t, ptrs)
            return _ext
        D.branches(_M, BASE, TLO, THI, t)
        data = D.D if CRO_N == 1 else D.rd("ina_main2_data.mem")
        assert data, "data segment dump missing"
        ptrs = {x & ~1 for b in (D.C, _M, data) for x in D.words(b) if TLO <= x < THI}
        _ext = (t, ptrs)
    return _ext


def kind(a, x):
    """-> (type, target) for pc-relative instructions; type None if not pc-relative."""
    if (x >> 28) == 0xF:
        if (x >> 25) == 0x7D:
            return "blx", btarget(a, x) + ((x >> 23) & 2)
        return None, None
    if (x & 0x0E000000) == 0x0A000000:
        return "b", btarget(a, x)
    if (x & 0x0E5F0000) == 0x041F0000 and not (x & 0x02000000):          # ldr/ldrb imm12 [pc]
        off = x & 0xFFF
        return "ldr12", a + 8 + (off if x & 0x00800000 else -off)
    if (x & 0x0E5F0090) == 0x004F0090 and (x & 0x60):                    # ldrh/ldrsb/ldrsh/ldrd imm8 [pc]
        off = ((x >> 4) & 0xF0) | (x & 0xF)
        return "ldr8", a + 8 + (off if x & 0x00800000 else -off)
    if (x & 0x0F3F0E00) == 0x0D1F0A00:                                   # vldr [pc]
        off = (x & 0xFF) * 4
        return "vldr", a + 8 + (off if x & 0x00800000 else -off)
    if (x & 0x0FEF0000) in (0x028F0000, 0x024F0000):                     # adr
        r = 2 * ((x >> 8) & 15)
        imm = (((x & 0xFF) >> r) | ((x & 0xFF) << (32 - r))) & 0xFFFFFFFF if r else x & 0xFF
        return "adr", a + 8 + (imm if x & 0x00800000 else -imm)
    return None, None


def reads_pc(a, x):
    """True for any other instruction that uses pc as an operand (not handled)."""
    if (x >> 28) == 0xF:
        return False
    k, _ = kind(a, x)
    if k:
        return False
    if (x & 0x0FFFFFD0) == 0x012FFF10 or (x & 0x0FFF0000) in (0x08BD0000, 0x049D0000):   # bx, pop
        return False
    if (x & 0x0E000000) in (0x08000000,):                                 # ldm/stm: rn == pc?
        return ((x >> 16) & 15) == 15
    if (x & 0x0C000000) == 0x00000000 or (x & 0x0C000000) == 0x04000000:  # data processing / ldr str
        rn, rm, rd = (x >> 16) & 15, x & 15, (x >> 12) & 15
        if (x & 0x0C000000) == 0x00000000 and (x & 0x02000000) == 0 and rm == 15 and (x & 0x0FF00000) != 0x03200000:
            return True
        if rn == 15 and (x & 0x0FE00000) not in (0x03A00000, 0x01A00000, 0x03E00000, 0x01E00000):  # mov/mvn ignore rn
            return True
        if (x & 0x0C000000) == 0x04000000 and rd == 15 and (x & 0x00100000) == 0:          # str pc
            return True
    return False


def terminator(x):
    return (x == 0xE12FFF1E or (x & 0xFFFF8000) == 0xE8BD8000 or (x & 0xFF000000) == 0xEA000000
            or (x & 0xFFFFF000) == 0xE49DF000 or (x & 0x0FFFF000) == 0x059FF000 and (x >> 28) == 0xE
            or (x & 0xFFFFFFF0) == 0xE12FFF10)


def encode(a, x, k, t):
    """Re-encode pc-relative instruction x (type k) placed at address a so that it reaches t."""
    d = t - (a + 8)
    if k == "b":
        assert d % 4 == 0 and -(1 << 25) <= d < (1 << 25)
        return (x & 0xFF000000) | ((d >> 2) & 0xFFFFFF)
    if k == "blx":
        assert d % 2 == 0
        return 0xFA000000 | ((d & 2) << 23) | ((d >> 2) & 0xFFFFFF)
    u = d >= 0
    m = abs(d)
    if k == "ldr12":
        assert m < 0x1000
        return (x & ~0x00800FFF) | (0x00800000 if u else 0) | m
    if k == "ldr8":
        assert m < 0x100
        return (x & ~0x00800F0F) | (0x00800000 if u else 0) | ((m & 0xF0) << 4) | (m & 0xF)
    if k == "vldr":
        assert m % 4 == 0 and m < 0x400
        return (x & ~0x008000FF) | (0x00800000 if u else 0) | (m // 4)
    if k == "adr":
        assert m < 0x100 or (m % 4 == 0 and m < 0x400)
        imm = m if m < 0x100 else (0xF00 | (m >> 2))           # rotate right by 30 = shift left by 2
        return (x & 0xFF1FF000) | (0x00800000 if u else 0x00400000) | 0x000F0000 | imm
    raise ValueError(k)


class Refuse(Exception):
    pass


def compact(lo, hi):
    """-> ({addr: (orig, new)} for changed words, [(free_lo, free_hi)])"""
    words = {a: w(a) for a in range(lo, hi, 4)}
    fixed, data = set(), set()                 # fixed: stays at its address, data: also never re-encoded
    for a, x in words.items():
        if x != WF[(a - BASE) // 4]:
            fixed.add(a); data.add(a)          # relocated by the loader
        k, t = kind(a, x)
        if k in ("ldr12", "vldr", "ldr8"):
            n = 2 if (k == "vldr" and (x & 0x100)) or (k == "ldr8" and (x & 0xF0) == 0xD0) else 1
            for j in range(n):
                fixed.add((t & ~3) + 4 * j); data.add((t & ~3) + 4 * j)
        if (x & 0x0FFFFFF0) == 0x0080F100 and ((x >> 12) & 15) == 15:  # add pc, pc, rX, lsl #2: jump table
            fixed.add(a)
            b = a + 8
            fixed.add(a + 4)
            while b < hi and (words[b] & 0x0F000000) == 0x0A000000:
                fixed.add(b); b += 4
    # outside references into the region stay where they are (anchors)
    t, ptrs = ext_refs()
    for tgt in range(lo, hi, 4):
        if tgt in ptrs or any(not lo <= s < hi for s in t.get(tgt, [])):
            fixed.add(tgt)
    for a, x in words.items():
        if a not in data and x != NOP and reads_pc(a, x):
            raise Refuse(f"reads pc at {a:#x}: {x:08X}")
    # runs between fixed words; only runs that end in a terminator (or whose nops are all trailing) pack
    runs, cur = [], []
    for a in range(lo, hi, 4):
        if a in fixed:
            if cur:
                runs.append(cur); cur = []
        else:
            cur.append(a)
    if cur:
        runs.append(cur)
    newaddr = {a: a for a in words}
    plan = []
    for r in runs:
        code = [a for a in r if words[a] != NOP]
        if len(code) == len(r):
            continue
        last = code[-1] if code else None
        if last is None or not terminator(words[last]) or (r[-1] + 4 < hi and r[-1] + 4 not in fixed and False):
            continue
        # a nop after the last terminator but before the fixed word is already dead: packing is still fine
        for i, a in enumerate(code):
            newaddr[a] = r[0] + 4 * i
        for a in r:
            if words[a] == NOP:
                newaddr[a] = None
        plan.append((r, code))
    # a nop that is a branch target inside the region: send it to the next code word
    def remap(tgt):
        if tgt not in newaddr:
            return tgt
        a = tgt
        while newaddr.get(a, a) is None:
            a += 4
        return newaddr.get(a, a)
    out, free = {}, []
    moved = {}
    for r, code in plan:
        for a in code:
            moved[newaddr[a]] = a
        free.append((r[0] + 4 * len(code), r[-1] + 4))
    final = dict(words)
    for r, code in plan:
        for a in r:
            final[a] = NOP
    for na, a in moved.items():
        final[na] = words[a]
    for a in words:                             # re-encode every pc-relative instruction at its new place
        if a in data or words[a] == NOP:
            continue
        na = newaddr[a]
        k, tgt = kind(a, words[a])
        if k:
            nt = remap(tgt) if k in ("b", "blx", "adr") else tgt
            if k == "adr" and tgt in newaddr and newaddr[tgt] is not None and tgt not in fixed and nt != tgt:
                raise Refuse(f"adr to moved code at {a:#x}")
            final[na] = encode(na, words[a], k, nt)
    for a in words:
        if final[a] != words[a]:
            out[a] = (words[a], final[a])
    return out, free


def funcs():
    if CRO_N in (0, 2):   # no Ghidra export for ina_main2: regions start at each `push {..., lr}` (any split works:
        # packed runs end in a terminator, and branches from outside a region into it are anchors)
        return [BASE + 4 * i for i in range((TLO - BASE) // 4, (THI - BASE) // 4) if (W[i] & 0x0FFF4000) == 0x092D4000]
    f = [int(l.split()[0], 16) for l in open(os.path.join(OUT, "ghidra_m1", "functions.tsv")).read().splitlines()[1:]]
    return sorted(set(f))


def region_of(addr):
    fs = funcs()
    i = bisect.bisect_right(fs, addr) - 1
    return fs[i], (fs[i + 1] if i + 1 < len(fs) else THI)


if __name__ == "__main__":
    if sys.argv[1] == "--scan":
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 20
        fs = [f for f in funcs() if f < THI] + [THI]
        res = []
        for lo, hi in zip(fs, fs[1:]):
            if sum(1 for a in range(lo, hi, 4) if w(a) == NOP) < 8:
                continue
            try:
                _, free = compact(lo, hi)
            except (Refuse, AssertionError) as e:
                continue
            if free:
                res.append((max(b - a for a, b in free), sum(b - a for a, b in free), lo, hi, free))
        res.sort(reverse=True)
        print(f"{len(res)} functions, {sum(r[1] for r in res):#x} bytes free in all, best:")
        for big, tot, lo, hi, free in res[:n]:
            print(f"{lo:#x}-{hi:#x} largest {big:#x} total {tot:#x}: " + " ".join(f"{a:#x}+{b - a:#x}" for a, b in free if b - a >= 16))
    else:
        lo, hi = int(sys.argv[1], 0), int(sys.argv[2], 0)
        try:
            ch, free = compact(lo, hi)
            print(f"{len(ch)} words change; free: " + " ".join(f"{a:#x}-{b:#x} ({b - a:#x})" for a, b in free))
        except Refuse as e:
            print("refused:", e)
