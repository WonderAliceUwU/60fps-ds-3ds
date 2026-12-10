"""Words changed by the extra draw AND by the next normal draw (no logic step in between):
per-draw counters that run 2x with the patch. python draw_side.py <state> "<script before>" [KEY held during the probe]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
from codes import read_codes
sys.path.insert(0, os.path.dirname(__file__))
from cave import DRAW_BLX, EXTRA_BLX
emu = Emu("roms/Pokemon Black.nds"); emu.load_state(sys.argv[1])
emu.set_codes(read_codes(os.path.join(os.path.dirname(__file__), "../codes.txt")))
for item in sys.argv[2].split():
    if item.isdigit(): emu.run(int(item))
    else:
        k, n = item.split(":"); emu.run(int(n), inputs=[(0, int(n), k)])
LO, HI = 0x02090000, 0x02400000
IO = list(range(0x04000000, 0x04000400, 4)) + list(range(0x04001000, 0x04001080, 4))
ADDRS = list(range(LO, HI, 4)) + IO
rd = lambda: [emu.mem.unsigned.read_long(a) for a in ADDRS]
S = {}; ph = {"p": 0}
def x_in(e):
    if ph["p"] == 0: S["a"] = rd(); ph["p"] = 1
def x_out(e):
    if ph["p"] == 1: S["b"] = rd(); ph["p"] = 2
def d_in(e):
    if ph["p"] == 2: S["c"] = rd(); ph["p"] = 3
def d_out(e):
    if ph["p"] == 3: S["d"] = rd(); ph["p"] = 4
emu.on_exec(EXTRA_BLX, x_in); emu.on_exec(EXTRA_BLX + 4, x_out)       # around the extra draw
emu.on_exec(DRAW_BLX, d_in); emu.on_exec(DRAW_BLX + 4, d_out)       # around the normal (timed) draw
n = 0
hold = sys.argv[3].split("+") if len(sys.argv) > 3 else []
while ph["p"] < 4 and n < 20:
    emu.step(hold); n += 1
if ph["p"] < 4: raise SystemExit("no extra draw seen")
a, b, c, d = S["a"], S["b"], S["c"], S["d"]
for i in range(len(a)):
    if a[i] != b[i] and (c[i] != d[i] or "--all" in sys.argv) and not (0x023DEC00 <= ADDRS[i] < 0x023E0000):
        print(f"{ADDRS[i]:08X}: extra {a[i]:08X}->{b[i]:08X}  normal {c[i]:08X}->{d[i]:08X}")
