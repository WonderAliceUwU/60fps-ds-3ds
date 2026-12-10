"""Heuristic backtrace when an address is executed: return-address-like words on the stack.
python backtrace.py <state> <exec addr> [frames] [hold KEY]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
emu = Emu("roms/Pokemon Black.nds"); emu.load_state(sys.argv[1])
addr = int(sys.argv[2], 16); n = int(sys.argv[3]) if len(sys.argv) > 3 else 30
key = sys.argv[4] if len(sys.argv) > 4 else ""
done = [0]
def h(e):
    if done[0] >= 2: return
    done[0] += 1
    r = e.regs(); sp = r["r13"]
    out = [f"lr={r['r14']:08X}"]
    for i in range(96):
        w = e.read(sp + 4 * i)
        if 0x02004000 <= w < 0x02300000:
            out.append(f"sp+{4*i:X}:{w:08X}")
    print(f"frame {e.frame}: " + " ".join(out))
emu.on_exec(addr, h)
emu.run(n, inputs=[(0, n, key)] if key else [])
