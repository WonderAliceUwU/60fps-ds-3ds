"""Who writes addr: python _who.py <test.json> <addr> <mode> [steps]"""
import os,sys,json,collections
ROOT=os.path.abspath(__file__+"/../../../..")
sys.path.insert(0,ROOT+"/tools"); os.chdir(ROOT)
from ds import Emu
from codes import read_codes
t=json.load(open(sys.argv[1])); A=int(sys.argv[2],16); patch=sys.argv[3]=="patch"; N=int(sys.argv[4]) if len(sys.argv)>4 else 30
e=Emu("roms/Spider-Man - Web of Shadows.nds"); e.load_state("games/wos/"+t["state"])
if patch: e.set_codes(read_codes("games/wos/codes.txt"))
c=collections.Counter(); ex=[]
def w(e):
    r=e.mem.register_arm9; k=(hex(r[15]),hex(r[14])); c[k]+=1
    if len(ex)<6: ex.append((k,[hex(r[i]) for i in range(8)]))
e.on_write(A,w)
F=2 if patch else 1; G0=e.read(0x02296248)
while e.read(0x02296248)-G0 < N*F:
    st=(e.read(0x02296248)-G0)/F; held=[]
    for s,d,k in t["inputs"]:
        if s<=st<s+d: held+=k.split('+')
    e.step(held)
print(c.most_common(8))
for x in ex[:4]: print(x)
