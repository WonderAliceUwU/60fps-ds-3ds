"""Animation restarts (writes by the anim setter 0x020B6E00) of an actor's main anim player (+0xDC),
orig vs patch, flagged when the actor's state (+0xC0) did not change since the previous restart.
restarts.py state actor frames 'sched'"""
import sys
sys.path.insert(0, "tools")
from ds import Emu
from codes import read_codes
e = Emu("roms/Spider-Man Friend or Foe.nds")
st, T, n = sys.argv[1], int(sys.argv[2], 16), int(sys.argv[3]); sched = eval(sys.argv[4]) if len(sys.argv) > 4 else []
for lab in ("orig", "patch"):
    e.load_state(st); e.set_codes(read_codes("games/fof/codes.txt") if lab == "patch" else [])
    q = e.read(e.read(T + 0xDC) + 0x10); ev = []
    def f(em):
        if em.regs()["r15"] & ~0xF == 0x020B6E00: ev.append((em.frame, em.read(T + 0xC0)))
    e.on_write(q, f)
    e.run(n, sched); e.on_write(q, None)
    same = [(a, hex(s)) for (a0, s0), (a, s) in zip(ev, ev[1:]) if s == s0 and a - a0 < 12]
    print(lab, len(ev), "restarts; quick restarts in the same state:", same)
