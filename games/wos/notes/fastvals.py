"""Find values that evolve faster with the patch: python fastvals.py <test.json> <lo> <hi> <mode> <out.npy>
Records RAM words lo..hi after every game step (mode original|patch), for the test's inputs (in steps)."""
import os,sys,json
import numpy as np
ROOT=os.path.abspath(__file__+"/../../../..")
sys.path.insert(0,ROOT+"/tools"); os.chdir(ROOT)
from ds import Emu
from codes import read_codes
t=json.load(open(sys.argv[1])); lo=int(sys.argv[2],16); hi=int(sys.argv[3],16); patch=sys.argv[4]=="patch"
N=int(sys.argv[6]) if len(sys.argv)>6 else 60
e=Emu("roms/Spider-Man - Web of Shadows.nds"); e.load_state("games/wos/"+t["state"])
if patch: e.set_codes(read_codes("games/wos/codes.txt"))
F=2 if patch else 1; G0=e.read(0x02296248); rows=[]; last=-1
while e.read(0x02296248)-G0 < N*F:
    st=(e.read(0x02296248)-G0)/F
    held=[]
    for s,d,k in t["inputs"]:
        if s<=st<s+d: held+=k.split('+')
    e.step(held)
    g=e.read(0x02296248)-G0
    if g!=last:
        last=g
        if g%F==0:
            rows.append(np.frombuffer(bytes(e.mem.read(lo,hi,1,False)),dtype='<i4'))
np.save(sys.argv[5],np.array(rows))
