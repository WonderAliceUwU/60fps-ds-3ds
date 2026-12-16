"""Make a Retroid .cst (Azahar 2127.1.x) loadable on the bench core (2127.1): copy the header's
build hash (0x0C..0x1F) and version string (0x28..0x2F) from a bench state.
cstfix.py <in.cst> [<out.cst>]   (default: <in>_b.cst). The input file is not modified."""
import lzma, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import sm
src = sys.argv[1]
dst = sys.argv[2] if len(sys.argv) > 2 else src[:-4] + "_b.cst"
h = lzma.open(os.path.join(sm.STATES, "w11.st.xz")).read(0x30)
b = bytearray(open(src, "rb").read())
b[0x0C:0x20] = h[0x0C:0x20]
b[0x28:0x30] = h[0x28:0x30]
open(dst, "wb").write(b)
print(dst)
