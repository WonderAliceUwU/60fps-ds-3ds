"""Boot with roms/Pokemon SoulSilver.sav (raw 512 KB battery; a DeSmuME .dst is the same plus a 122-byte
footer: head -c 524288), press through the title to CONTINUE, screenshot, optionally save a clean state.
    load_sav.py [state number to write] [extra A presses]"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
e = Emu("roms/Pokemon SoulSilver.nds")
assert e.e.backup.import_file(os.path.abspath("roms/Pokemon SoulSilver.sav")); e.e.reset()
n = int(sys.argv[2]) if len(sys.argv) > 2 else 0
for s in range(24 + n):
    e.run(60, inputs=[(30, 4, "A")] if 10 < s else [])
e.run(240)
e.screenshot("out/ss_sav_continue.png")
if len(sys.argv) > 1 and sys.argv[1] != "-":
    p = f"games/soulsilver/states/{sys.argv[1]}.dst"
    assert not os.path.exists(p + ".xz") and not os.path.exists(p), "state exists"
    e.save_state(p); print("saved", p)
