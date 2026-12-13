"""Find the IE2 (ina_main2.cro) equivalents of patch60's IE1 match sites by instruction pattern.

    .venv/bin/python games3ds/ie123/notes/port2.py [radius]

For every IE1 site (hooks, entries, DEC sites, words of the match/duel work) takes the words around it in
ina_main1 (out/ie123/ina_main1.mem), masks what moves between the CROs (branch offsets, pc-relative load
offsets) and searches ina_main2.cro (out/ie123/ina_main2.cro, maps at 0x9EC000). Prints the unique match
or the number of candidates. Grows the window from `radius` words on each side until the match is unique.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
import patch60 as P  # noqa: E402

M1 = open(os.path.join(ROOT, "out", "ie123", "ina_main1.mem"), "rb").read()
M2 = open(os.path.join(ROOT, "out", "ie123", "ina_main2.cro"), "rb").read()
B1, B2 = 0xA89000, 0x9EC000


def words(buf):
    return [int.from_bytes(buf[i:i + 4], "little") for i in range(0, len(buf) - 3, 4)]


W1, W2 = words(M1), words(M2)


FUZZY = os.environ.get("FUZZY") == "1"   # also drop immediates/offsets (low 12 bits): finds sites whose struct offsets moved


def mask(w):
    if FUZZY and (w >> 25) & 7 != 5:
        return w & 0xFFFFF000
    if (w >> 25) & 7 == 5:                      # b / bl
        return w & 0xFF000000
    if (w & 0x0F7F0000) == 0x051F0000:          # ldr/str rX, [pc, #imm]
        return w & 0xFFFFF000
    if (w & 0x0F3F0F00) == 0x0D1F0A00 or (w & 0x0F3F0F00) == 0x0D1F0B00:   # vldr [pc]
        return w & 0xFFFFFF00
    return w


NOP = 0xE320F000
# sequences without the port's leftover nops (their placement differs between the CROs)
IDX2 = [j for j, w in enumerate(W2) if w != NOP]
S2 = [mask(W2[j]) for j in IDX2]
IDX1 = [j for j, w in enumerate(W1) if w != NOP]
POS1 = {j: k for k, j in enumerate(IDX1)}
CAND = {}
for _k, _w in enumerate(S2):
    CAND.setdefault(_w, []).append(_k)


def find(a, r0=2, rmax=12):
    i = (a - B1) // 4
    if i not in POS1:
        return None, 0, "nop"
    k1 = POS1[i]
    S1 = lambda lo, hi: [mask(W1[j]) for j in IDX1[lo:hi]]  # noqa: E731
    hits = []
    for r in range(r0, rmax + 1):
        pat = S1(k1 - r, k1 + r + 1)
        hits = [k for k in CAND.get(pat[r], ()) if k >= r and S2[k - r:k + r + 1] == pat]
        if len(hits) == 1:
            return B2 + 4 * IDX2[hits[0]], r, W2[IDX2[hits[0]]]
        if not hits:
            return None, r, 0
    return None, rmax, len(hits)


if __name__ == "__main__":
    r0 = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    sites = {}
    for n, (a, o, *_rest) in {**P.LIVE_HOOKS}.items():
        sites[n] = a
    for n, (a, *_r) in P.LIVE_ENTRIES.items():
        sites[n] = a
    for a in P.LIVE_WORDS:
        sites[f"W_{a:X}"] = a
    a0, origs, _ = P.REWRITES["EVENT3D"]
    sites["EVENT3D"] = a0
    sites["MAINLOOP"] = 0xC18BE4
    for n, a in sites.items():
        if not (P.M1[0] <= a < P.M1[1]):
            continue
        b, r, w = find(a, r0)
        o = W1[(a - B1) // 4]
        if b:
            same = "same word" if w == o else f"word {w:08X} (IE1 {o:08X})"
            print(f"{n:10s} IE1 {a:08X} -> IE2 {b:08X}  (+-{r} words, {same})")
        else:
            print(f"{n:10s} IE1 {a:08X} -> no unique match ({w} candidates at +-{r})")
