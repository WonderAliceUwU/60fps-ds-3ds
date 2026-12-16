"""Cadence from a state, original or patched: cad.py <state> <orig|patch> <frames> [keys]"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import sm, patch60
st, mode, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
keys = sys.argv[4] if len(sys.argv) > 4 else None
path = os.path.join(sm.STATES, st + ".st")
emu = sm.make_emu(path) if mode == "orig" else sm.make_patched(patch60.build(mode), path)
print(mode, "cadence", sm.cadence(emu, n, keys), "/", n)
emu.screenshot(f"{sm.OUT}/shots/cad_{st}_{mode}.png")
