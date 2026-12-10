"""Words changed by one field update and then read by the next draw (what must be interpolated).
python draw_inputs.py <state> <KEY|-> [skip_frames]"""
import os, sys, collections
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
emu = Emu("roms/Pokemon Black.nds"); emu.load_state(sys.argv[1])
key = sys.argv[2]; skip = int(sys.argv[3]) if len(sys.argv) > 3 else 20
LO, HI = 0x02140000, 0x02400000
keys = [key] if key != "-" else []
for _ in range(skip): emu.step(keys)
rd = lambda: [emu.mem.unsigned.read_long(a) for a in range(LO, HI, 4)]
st = {"phase": 0}
snap = {}
def upd_in(e):
    if st["phase"] == 0: snap["s0"] = rd(); st["phase"] = 1
def upd_out(e):
    if st["phase"] == 1: snap["s1"] = rd(); st["phase"] = 2
def drw_in(e):
    if st["phase"] == 2: st["phase"] = 3
def drw_out(e):
    if st["phase"] == 3: st["phase"] = 4
emu.on_exec(0x02188758, upd_in); emu.on_exec(0x021888BE, upd_out)
emu.on_exec(0x02188910, drw_in); emu.on_exec(0x02188984, drw_out)
reads = collections.defaultdict(set)
def on_read(addr, size):
    if st["phase"] == 3:
        reads[addr & ~3].add(emu.regs()["r15"])
    return
while st["phase"] < 2:
    emu.step(keys)
emu.mem.register_read(LO, on_read, HI - LO)
while st["phase"] < 4:
    emu.step(keys)
emu.mem.register_read(LO, None, HI - LO)
s0, s1 = snap["s0"], snap["s1"]
def sg(v): return v - (1 << 32) if v >= 1 << 31 else v
n = 0
for a in sorted(reads):
    i = (a - LO) // 4
    if 0 <= i < len(s0) and s0[i] != s1[i]:
        n += 1
        pcs = " ".join(f"{p:08X}" for p in sorted(reads[a])[:3])
        print(f"{a:08X} {sg(s0[i]):>11} -> {sg(s1[i]):>11}  (d {sg(s1[i]) - sg(s0[i])})  pc {pcs}")
print(n, "words")
