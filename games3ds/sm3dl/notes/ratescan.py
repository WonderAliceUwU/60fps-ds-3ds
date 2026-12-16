"""Find what still runs at 2x: same state on both sides (same heap addresses), no input,
delta of every u32/float over N VBlanks, original vs patched.
ratescan.py <state|.cst> [N=40] [skip=4]  -> histogram of patched/original delta ratios and the
addresses whose ratio is ~2 (floats) or whose int counter moved twice as far, grouped by 4 KB page."""
import os, sys, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import sm
LO, HI = 0x14000000, 0x17CAE000


def side(st, patched, n, skip, out):
    import ab60
    emu = ab60.load(st, patched)
    emu.run(skip)
    a = b"".join(emu.read_bytes(p, 0x1000) for p in range(LO, HI, 0x1000))
    emu.run(n)
    b = b"".join(emu.read_bytes(p, 0x1000) for p in range(LO, HI, 0x1000))
    np.savez(out, a=np.frombuffer(a, "<u4"), b=np.frombuffer(b, "<u4"))


if __name__ == "__main__":
    if sys.argv[1] == "--side":
        side(sys.argv[2], sys.argv[3] == "1", int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]); sys.exit()
    st = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    skip = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    outs = [os.path.join(sm.OUT, f"rate_{p}.npz") for p in "01"]
    ps = [subprocess.Popen([sys.executable, __file__, "--side", st, p, str(n), str(skip), o])
          for p, o in zip("01", outs)]
    for p in ps:
        p.wait()
    O, P = np.load(outs[0]), np.load(outs[1])
    oa, ob, pa, pb = O["a"], O["b"], P["a"], P["b"]
    with np.errstate(all="ignore"):
        f = lambda x: x.view("<f4").astype(np.float64)
        do, dp = f(ob) - f(oa), f(pb) - f(pa)
        ok = np.isfinite(do) & np.isfinite(dp) & (np.abs(do) > 1e-3) & (np.abs(f(oa)) < 1e7) \
            & (np.abs(f(oa)) > 1e-6) & (np.abs(do) < 1e5) & (f(oa) == f(pa))
        r = dp[ok] / do[ok]
        idx = np.nonzero(ok)[0]
    print(f"floats moving in the original: {ok.sum()}")
    for lo_, hi_ in ((-1e9, 0.25), (0.25, 0.75), (0.75, 1.25), (1.25, 1.75), (1.75, 2.25), (2.25, 1e9)):
        print(f"  ratio {lo_:>6}..{hi_:<6}: {((r >= lo_) & (r < hi_)).sum()}")
    two = idx[(r > 1.75) & (r < 2.25)]
    pages = {}
    for i in two:
        a = LO + 4 * int(i); pages.setdefault(a & ~0xFFF, []).append(a)
    print("ratio ~2 floats by page:")
    for pg in sorted(pages, key=lambda k: -len(pages[k]))[:25]:
        ex = pages[pg][:3]
        print(f"  {pg:X} n={len(pages[pg]):4} e.g. " + " ".join(
            f"{a:X}:{f(oa[(a-LO)//4:(a-LO)//4+1])[0]:.3g}{do[(a-LO)//4]:+.3g}/{dp[(a-LO)//4]:+.3g}" for a in ex))
    io, ip = ob.astype(np.int64) - oa.astype(np.int64), pb.astype(np.int64) - pa.astype(np.int64)
    ints = (oa < 100000) & (oa == pa) & (io != 0) & (np.abs(io) < 1000) & (ip == 2 * io)
    print(f"int counters moving 2x: {ints.sum()}")
    for i in np.nonzero(ints)[0][:30]:
        print(f"  {LO + 4 * int(i):X} {int(oa[i])}: {int(io[i]):+d} / {int(ip[i]):+d}")
