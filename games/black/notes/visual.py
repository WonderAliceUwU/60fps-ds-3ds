"""Visual regression for idle field scenes: with the player standing still, every patched frame must
show exactly a picture of the original (top screen rows 0-169: the dialog arrow below is 2D at 60 Hz
and one frame out of phase). Catches flicker (missing geometry in one of the two draws) and
animations running at double speed (water). python visual.py [state ...]   default: 14 15 16 17"""
import os, sys, zlib, subprocess, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
N = 40
if len(sys.argv) > 2 and sys.argv[1] == "--run":
    from ds import Emu
    from codes import read_codes
    e = Emu("roms/Pokemon Black.nds"); e.load_state(sys.argv[2])
    if sys.argv[3] == "patch": e.set_codes(read_codes(os.path.join(G, "codes.txt")))
    out = []
    for i in range(N):
        e.step(); out.append(zlib.crc32(e.e.screenshot().crop((0, 0, 256, 170)).tobytes()))
    print(json.dumps(out)); raise SystemExit
WHAT = {"14": "Nuvema shore: sea animation, west map edge", "15": "talk balloon (tail polygon)",
        "16": "Nuvema east edge (whole screen)", "17": "north exit, Route 1 edge"}
ok_all = True
for s in sys.argv[1:] or ["14", "15", "16", "17"]:
    st = os.path.join(G, "states", s + ".dst")
    r = lambda m: json.loads(subprocess.run([sys.executable, __file__, "--run", st, m], capture_output=True,
                                            text=True).stdout.strip().splitlines()[-1])
    o, p = set(r("orig")), r("patch")
    bad = [i for i, h in enumerate(p[2:], 2) if h not in o]
    ok_all &= not bad
    print(f"state {s:3} {'OK  ' if not bad else 'FAIL'} {WHAT.get(s, '')}" + (f"  frames {bad}" if bad else ""))
sys.exit(0 if ok_all else 1)
