"""Drive an in-game save from a state and export the battery. Steps given as KEY:frames:wait pairs;
screenshots after each step to out/plat_save_<i>.png. Final arg 'export' writes out/plat.sav."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
e = Emu("roms/Pokemon Platinum.nds")
e.load_state("games/plat/states/4.dst"); e.run(10)
steps = [s for s in sys.argv[1:] if s != "export"]
for i, s in enumerate(steps):
    k, d, w = s.split(":")
    e.run(int(d) + int(w), inputs=[(0, int(d), k)] if k != "-" else [])
    e.screenshot(f"out/plat_save_{i}.png")
if "export" in sys.argv:
    
    for p in ("out/plat_export.sav", "out/plat_export.dsv", "out/plat_export.duc"):
        print(p, e.e.backup.export_file(os.path.abspath(p)), os.path.exists(p) and os.path.getsize(p))
    e.save_state("out/plat_saved")
