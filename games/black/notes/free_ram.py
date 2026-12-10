"""Find zero areas in 0x023B4000-0x023E0000 across states, after running each. python free_ram.py [frames]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
emu = Emu("roms/Pokemon Black.nds")
n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
nz = set()
for st in ["1", "2", "6"]:
    emu.load_state(os.path.join(os.path.dirname(__file__), f"../states/{st}.dst"))
    for _ in range(n // 30):
        emu.run(30, inputs=[(0, 30, "A" if st == "6" else "DOWN")])
        for a in range(0x023B4000, 0x023E0000, 0x100):
            if a in nz: continue
            if any(emu.read(a + i) for i in range(0, 0x100, 4)): nz.add(a)
runs, start = [], None
for a in range(0x023B4000, 0x023E0100, 0x100):
    if a not in nz and a < 0x023E0000:
        start = a if start is None else start
    elif start is not None:
        runs.append((start, a)); start = None
for s, e in runs:
    if e - s >= 0x400: print(f"zero {s:08X}-{e:08X} ({(e-s)//1024} KB)")
