"""Per-step trace with the patch (extras on): t (30 fps time), FLAG, BCAND, BFLAG, field task, non-base
SysTask callbacks run in the step, walk inits.   step_trace.py <state> <script> <t0> <t1> [original]"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from battle_probe import codes_for, parse_script, G
from ds import Emu
state, script, t0, t1 = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
orig = "original" in sys.argv
e = Emu("roms/Pokemon SoulSilver.nds"); e.load_state(f"{G}/states/{state}.dst")
if not orig: e.set_codes(codes_for(["Battles at 60"]))
BASE = {0x0205F12D, 0x02068BFD, 0x021EB56D, 0x021F69C1, 0x021FA565, 0x021FA7F9, 0x021FD4F5, 0x0225A321, 0x021FA6E1, 0x021FA71D}
c = {"t": 0.0, "cb": [], "w": []}
def stepped(em):
    c["t"] += 0.5 if not orig and em.read(0x023DF0F0, "u8") else 1.0
e.on_exec(0x02000DF8, stepped)
def cb(em):
    r = em.regs()
    if r["r2"] not in BASE: c["cb"].append(f"{r['r2']:07X}"[-5:])
e.on_exec(0x0201F8A8, cb)
e.on_exec(0x020624CC, lambda em: c["w"].append(f"W{em.regs()['r0'] & 0xFFFF:04X}"))
e.on_exec(0x02050544, lambda em: c["w"].append("R"))
inputs = parse_script(script, t1)
while c["t"] < t1:
    keys = [k for t, ks, d in inputs if t <= c["t"] < t + d for k in ks.split("+")]
    c["cb"], c["w"] = [], []
    tb = c["t"]
    e.step(keys)
    if tb >= t0:
        fs = e.read(e.read(0x02111860 + 0xC) + 0x1C)
        task = e.read(fs + 0x10) if 0x02000000 <= fs < 0x02400000 else -1
        print(f"{tb:6g} F{e.read(0x023DF0F0,'u8')} C{e.read(0x023DF0F9,'u8')} S{e.read(0x023DF414,'u8')} T{1 if task else 0}",
              " ".join(c["w"] + c["cb"]))
