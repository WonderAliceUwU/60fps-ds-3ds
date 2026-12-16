"""Build the real-60 mod: patch60.build("real") code hooks + Mario's constants table scaled in
code.bin data (applied from boot, before any level copies them) -> one code.ips.
Usage: build_real.py [dest-dir]   (default out/sm3dl/mod_real/0004000000053F00)
Also returns the words for the bench (`words()`)."""
import os, sys, struct, hashlib
sys.path.insert(0, os.path.dirname(__file__))
import sm, patch60, real60


def words():
    w = dict(patch60.build("real"))
    code = open(sm.CODE, "rb").read()
    rd = lambda a: struct.unpack_from("<I", code, a - 0x100000)[0]
    rf = lambda a: struct.unpack_from("<f", code, a - 0x100000)[0]
    fw = lambda x: struct.unpack("<I", struct.pack("<f", x))[0]
    for a in real60.VEL:
        w[a] = fw(rf(a) * 0.5)
    for a in real60.ACC:
        w[a] = fw(rf(a) * 0.25)
    for a in real60.SQRT:
        w[a] = fw(rf(a) ** 0.5)
    for a in real60.FRM:
        w[a] = rd(a) * 2
    for a, k in real60.INTMUL:
        w[a] = rd(a) * k
    return w


if __name__ == "__main__":
    dest = sys.argv[1] if len(sys.argv) > 1 else os.path.join(sm.OUT, "mod_real", sm.TID)
    ips = os.path.join(dest, "exefs", "code.ips")
    sm.write_ips(words(), ips)
    print(ips, os.path.getsize(ips), hashlib.sha256(open(ips, "rb").read()).hexdigest()[:16])
