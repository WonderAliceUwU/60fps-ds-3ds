"""Side-by-side screenshots (top screen): python _grid.py <test.json> <out.png> step1,step2,...  (original steps)"""
import os,sys,json,subprocess
ROOT=os.path.abspath(__file__+"/../../../..")
sys.path.insert(0,ROOT+"/tools"); os.chdir(ROOT)
if sys.argv[1]=="--one":
    from ds import Emu
    from codes import read_codes
    t=json.load(open(sys.argv[2])); patch=sys.argv[3]=="patch"; steps=[int(x) for x in sys.argv[4].split(',')]
    e=Emu("roms/Spider-Man - Web of Shadows.nds"); e.load_state("games/wos/"+t["state"])
    if patch: e.set_codes(read_codes(sys.argv[5] if len(sys.argv)>5 else "games/wos/codes.txt"))
    F=2 if patch else 1; G0=e.read(0x02296248)
    for s in steps:
        while e.read(0x02296248)-G0 < s*F:
            st=(e.read(0x02296248)-G0)/F; held=[]
            for a,d,k in t["inputs"]:
                if a<=st<a+d: held+=k.split('+')
            e.step(held)
        e.screenshot(f"out/wos/g_{sys.argv[3]}_{s}.png")
    sys.exit()
steps=sys.argv[3]
extra=sys.argv[4:]
for m in ["original","patch"]:
    subprocess.run([sys.executable,__file__,"--one",sys.argv[1],m,steps]+extra)
from PIL import Image
S=[int(x) for x in steps.split(',')]
W=Image.new('RGB',(256*len(S),192*2))
for i,s in enumerate(S):
    for j,m in enumerate(["original","patch"]):
        W.paste(Image.open(f"out/wos/g_{m}_{s}.png").crop((0,0,256,192)),(256*i,192*j))
W=W.resize((W.width*2//3,W.height*2//3)); W.save(sys.argv[2])
