"""Who reads given addresses: python _reads.py <state> <frames> <keys-seq> addr..."""
import os,sys,collections
ROOT=os.path.abspath(__file__+"/../../../..")
sys.path.insert(0,ROOT+"/tools"); os.chdir(ROOT)
from ds import Emu
e=Emu("roms/Spider-Man - Web of Shadows.nds"); e.load_state(sys.argv[1])
c=collections.Counter()
for a in sys.argv[4:]:
    A=int(a,16)
    e.mem.register_read(A, (lambda A: lambda _a,_s: c.__setitem__((hex(A),hex(e.mem.register_arm9[15]),hex(e.mem.register_arm9[14])),c[(hex(A),hex(e.mem.register_arm9[15]),hex(e.mem.register_arm9[14]))]+1))(A), 4)
for fr,k in eval(sys.argv[3]):
    e.run(fr, inputs=[(0,fr,k)] if k else [])
for k,n in sorted(c.items()): print(n,k)
