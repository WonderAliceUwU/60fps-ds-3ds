"""Trace words per original step: python _trace.py <test.json> <mode> <N> addr[:type] ... [--codes file]"""
import os,sys,json
ROOT=os.path.abspath(__file__+"/../../../..")
sys.path.insert(0,ROOT+"/tools"); os.chdir(ROOT)
from ds import Emu
from codes import read_codes
a=sys.argv[1:]; codes="games/wos/codes.txt"
if "--codes" in a: i=a.index("--codes"); codes=a[i+1]; a=a[:i]+a[i+2:]
t=json.load(open(a[0])); patch=a[1]=="patch"; N=int(a[2])
W=[(int(x.split(':')[0],16), x.split(':')[1] if ':' in x else 's32') for x in a[3:]]
e=Emu("roms/Spider-Man - Web of Shadows.nds"); e.load_state("games/wos/"+t["state"])
if patch: e.set_codes(read_codes(codes))
F=2 if patch else 1; G0=e.read(0x02296248); last=-1
while e.read(0x02296248)-G0 < N*F:
    st=(e.read(0x02296248)-G0)/F; held=[]
    for s,d,k in t["inputs"]:
        if s<=st<s+d: held+=k.split('+')
    e.step(held)
    g=e.read(0x02296248)-G0
    if g!=last and g%F==0:
        last=g; print(g//F, *[e.read(ad,ty) for ad,ty in W])
