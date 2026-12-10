"""Run a script (drive.py syntax) from a state in one mode and print a hash of RAM areas + screenshot.
python compare.py <state> "<script>" original|patch <shot.png>   (run once per mode: one Emu per process)"""
import os, sys, hashlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
from codes import read_codes
st, script, mode, shot = sys.argv[1:5]
emu = Emu("roms/Pokemon Black.nds"); emu.load_state(st)
if mode == "patch":
    emu.set_codes(read_codes(os.path.join(os.path.dirname(__file__), "../codes.txt")))
for item in script.split():
    if item.isdigit():
        emu.run(int(item))
    elif ":" in item:
        k, n = item.split(":"); emu.run(int(n), inputs=[(0, int(n), k)])
    else:
        k, m = (item.split("x") + ["1"])[:2]
        for _ in range(int(m)):
            emu.run(26, inputs=[(0, 6, k)])
# wait for an even point so both modes compare whole steps
emu.run(2)
emu.screenshot(shot)
print("frame", emu.frame, "player z/x", hex(emu.read(0x02252730)), hex(emu.read(0x02252728)))
