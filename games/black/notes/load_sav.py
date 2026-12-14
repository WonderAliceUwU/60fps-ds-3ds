"""Boot with a save file, go through the title to CONTINUE and save a clean state.
python load_sav.py <out.dst> [extra seconds of A presses] [save file, default roms/Pokemon Black.sav]"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
sav = sys.argv[3] if len(sys.argv) > 3 else "roms/Pokemon Black.sav"
e = Emu("roms/Pokemon Black.nds")
assert e.e.backup.import_file(os.path.abspath(sav)); e.e.reset()
e.run(600)
for s in range(int(sys.argv[2]) if len(sys.argv) > 2 else 12):
    e.run(60, inputs=[(30, 6, "A")])
e.run(300)
e.save_state(sys.argv[1]); e.screenshot(sys.argv[1] + ".png"); print("saved")
