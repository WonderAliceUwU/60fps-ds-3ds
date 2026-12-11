"""Battle montage: shots.py <orig|60|patch> <f1,f2,...> -> out/oras/<mode>_<f>.png and out/oras/<mode>_mont.png (from battle_turn.st)."""
import sys, os
ROOT=__import__("os").path.abspath(__file__ + "/../../../..")
sys.path[:0]=[ROOT+"/games3ds/tools", ROOT+"/games3ds/oras/notes"]
from emu3ds import Emu3DS
mode=sys.argv[1]; fr=[int(x) for x in sys.argv[2].split(",")]
emu=Emu3DS(ROOT+"/roms/Pokemon Omega Ruby.3ds"); emu.run(1)
emu.load_state(ROOT+"/games3ds/oras/states/battle_turn.st")
if mode=="patch":
    from patch60 import apply; apply(emu)
from PIL import Image
ims=[]
for f in range(1,max(fr)+1):
    if mode!="orig": emu.write(0x08C650C1,0,1)
    emu.step(None)
    if f in fr:
        p=f"{ROOT}/out/oras/{mode}_{f}.png"; emu.screenshot(p); ims.append(Image.open(p))
W=sum(i.width//2 for i in ims); m=Image.new("RGB",(W,ims[0].height//2))
x=0
for i in ims: m.paste(i.resize((i.width//2,i.height//2)),(x,0)); x+=i.width//2
m.save(f"{ROOT}/out/oras/{mode}_mont.png")
