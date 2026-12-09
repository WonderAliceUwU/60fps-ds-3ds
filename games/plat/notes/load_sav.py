"""Boot with roms/Pokemon Platinum.sav (pulled from the Retroid), CONTINUE, and save a clean state.
    load_sav.py <state number to write>"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
e = Emu("roms/Pokemon Platinum.nds")
assert e.e.backup.import_file(os.path.abspath("roms/Pokemon Platinum.sav")); e.e.reset()
for s in range(20):
    e.run(60, inputs=[(30, 4, "A")] if 8 < s < 15 else [])
e.run(240)
e.screenshot("out/plat_sav_continue.png")
if len(sys.argv) > 1:
    p = f"games/plat/states/{sys.argv[1]}.dst"
    assert not os.path.exists(p + ".xz"), "state exists"
    e.save_state(p); print("saved", p)
