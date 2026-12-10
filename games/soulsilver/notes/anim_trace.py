"""Trace the battle anim system per step (30 fps time): script pointer, delay, active anim/sound tasks.
    anim_trace.py original|patch <state> <script> <t0> <t1>   (script as in battle_probe.py)
Prints one line per original-time step where something changed: t, scriptPtr, delay +0x8D,
activeAnimTasks +0x8E, activeSoundTasks +0x90 (Platinum offsets, BattleAnimSystem = r0 of
BattleAnimScript_Execute ov7 0x0221BE44)."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from battle_probe import codes_for, parse_script, G
from ds import Emu
mode, state, script, t0, t1 = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), float(sys.argv[5])
e = Emu("roms/Pokemon SoulSilver.nds"); e.load_state(f"{G}/states/{state}.dst")
if mode == "patch":
    e.set_codes(codes_for(["Battles at 60"]))
inputs = parse_script(script, t1)
c = {"t": 0.0, "sys": 0}
e.on_exec(0x02000DF8, lambda em: c.__setitem__("t", c["t"] + (0.5 if mode == "patch" and em.read(0x023DF0F0, "u8") else 1.0)))
e.on_exec(0x0221BE44, lambda em: c.__setitem__("sys", em.regs()["r0"]))
extra = [int(a, 16) for a in sys.argv[6:]]  # more addresses (u32) to print
last = None
while c["t"] < t1:
    keys = [k for t, ks, d in inputs if t <= c["t"] < t + d for k in ks.split("+")]
    e.step(keys)
    s = c["sys"]
    if c["t"] < t0 or not s:
        continue
    v = (hex(e.read(s + 0x18)), e.read(s + 0x8D, "u8"), e.read(s + 0x8E, "u16"), e.read(s + 0x90, "u16")) + tuple(hex(e.read(a)) for a in extra)
    if v != last:
        print(f"{c['t']:g}", *v); last = v
