"""Stack scan when ADDR is written: stack.py state KEY frames ADDR [maxprint]. Lists code-like words on the stack."""
import sys
sys.path.insert(0, "tools")
from ds import Emu
e = Emu("roms/Spider-Man Friend or Foe.nds"); e.load_state(sys.argv[1])
key, n, addr = sys.argv[2], int(sys.argv[3]), int(sys.argv[4], 16)
mx = int(sys.argv[5]) if len(sys.argv) > 5 else 3
seen = set(); printed = [0]
def f(em):
    r = em.regs()
    sp = r["r13"]
    ws = [em.read(sp + 4 * i) for i in range(96)]
    ra = [w for w in ws if 0x02000000 <= w < 0x02131000]
    k = (r["r15"], tuple(ra[:12]))
    if k in seen or printed[0] >= mx: return
    seen.add(k); printed[0] += 1
    print(f"pc {r['r15']:08X} lr {r['r14']:08X} val {em.read(addr,'s32')} stack:", " ".join(f"{w:08X}" for w in ra[:24]))
e.on_write(addr, f)
e.run(n, [(0, n, key)] if key != "-" else [])
