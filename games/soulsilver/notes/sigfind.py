"""Find Platinum functions in SoulSilver by masked Thumb byte signature.
    sigfind.py <plat_addr> [len_bytes] [ss_file]   (plat file = arm9 unless addr in an overlay given as ovNNN:addr)
Masks bl/blx pairs and pc-relative ldr offsets; prints the best SoulSilver matches."""
import sys, os
R = os.path.join(os.path.dirname(__file__), "../../../out")
def load(game, name):
    m = {l.split()[0]: int(l.split()[1], 16) for l in open(f"{R}/{game}/map.txt")}
    return open(f"{R}/{game}/{name}", "rb").read(), m[name]
def halfs(b):
    return [int.from_bytes(b[i:i+2], "little") for i in range(0, len(b) - 1, 2)]
def mask(h):
    out = []; i = 0
    while i < len(h):
        x = h[i]
        if (x & 0xF800) == 0xF000 and i + 1 < len(h) and (h[i+1] & 0xE800) == 0xE800:
            out += [None, None]; i += 2; continue
        if (x & 0xF800) == 0x4800: out.append(x & 0xFF00)  # ldr rX,[pc,#imm] -> keep reg
        elif (x & 0xF000) == 0xD000 or (x & 0xF800) == 0xE000: out.append(x & 0xFF00)  # branches
        else: out.append(x)
        i += 1
    return out
a = sys.argv[1]
pf = "arm9.bin"
if ":" in a: pf, a = a.split(":"); pf += ".bin"
addr = int(a, 16); n = int(sys.argv[2]) if len(sys.argv) > 2 else 40
pb, pbase = load("plat", pf)
sig = mask(halfs(pb[addr - pbase: addr - pbase + n]))
files = sys.argv[3:] or ["arm9.bin"]
res = []
for f in files:
    sb, sbase = load("soulsilver", f)
    sh = halfs(sb)
    sm = mask(sh)
    L = len(sig)
    for i in range(len(sm) - L):
        sc = 0
        for j in range(L):
            s = sig[j]
            if s is None or sm[i+j] is None:
                sc += 0.5 if (s is None) == (sm[i+j] is None) else 0
            elif s == sm[i+j]: sc += 1
        res.append((sc / L, f, sbase + 2 * i))
res.sort(reverse=True)
for sc, f, ad in res[:4]: print(f"{f} {ad:08X} {sc:.2f}")
