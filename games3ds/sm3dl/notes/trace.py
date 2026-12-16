"""Print floats at addrs every N VBlanks with input: trace.py <state> <orig|ref|variant> <every> <script> addr..
script: steps like nav.py (KEYS:frames, w:frames, S=x,y:frames), comma-free, space-separated in one arg."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import sm, patch60
st, mode, every, script = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
addrs = [int(a, 16) for a in sys.argv[5:]]
path = os.path.join(sm.STATES, st + ".st")
if mode == "orig":
    emu = sm.make_emu(path)
elif mode == "ref":
    emu = sm.make_emu(path, save="refmod")
else:
    emu = sm.make_patched(patch60.build(mode), path)
n = 0
def show():
    print(f"{n:5d}", " ".join(f"{emu.read(a, 'f32'):10.3f}" for a in addrs))
show()
for step in script.split():
    k, f = step.rsplit(":", 1)
    f = int(f)
    if k.startswith("S="):
        emu.stick = tuple(map(float, k[2:].split(",")))
        k = "w"
    for _ in range(f):
        emu.step(None if k == "w" else k)
        n += 1
        if n % every == 0:
            show()
    emu.stick = None
