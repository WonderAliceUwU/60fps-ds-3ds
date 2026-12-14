"""Idle frames, original vs patch: for each patch frame, the index of the identical original frame
(0-based). Shows whether animations (water...) run at the original speed.
python match.py <state> [frames]   (runs itself twice: one emulator per process)"""
import os, sys, zlib, subprocess, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
n = int(sys.argv[2]) if len(sys.argv) > 2 else 40
if len(sys.argv) > 3:
    from ds import Emu
    from codes import read_codes
    e = Emu("roms/Pokemon Black.nds"); e.load_state(sys.argv[1])
    if sys.argv[3] == "patch": e.set_codes(read_codes(os.path.join(os.path.dirname(__file__), "../codes.txt")))
    out = []
    for i in range(n):
        e.step(); out.append(zlib.crc32(e.e.screenshot().tobytes()))
    print(json.dumps(out)); raise SystemExit
r = lambda m: json.loads(subprocess.run([sys.executable, __file__, sys.argv[1], str(n), m],
                                        capture_output=True, text=True).stdout.strip().splitlines()[-1])
o, p = r("orig"), r("patch")
idx = {}
for i, h in enumerate(o): idx.setdefault(h, i)
print("patch->orig:", " ".join(str(idx.get(h, "-")) for h in p))
