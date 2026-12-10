"""Logic-frame timeline with the patch: lines after VBlank (192) at field-logic start/end, the extra-draw
decision and the last measured draw (DT) + TAIL. slack = 263 - (elapsed + DT + TAIL + 8 margin) (>= 0 -> extra draw).
python slack.py <state> [frames] [KEY]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
from codes import read_codes
sys.path.insert(0, os.path.dirname(__file__))
from cave import LOGIC_BLX, EXTRA_BLX
emu = Emu("roms/Pokemon Black.nds"); emu.load_state(sys.argv[1])
emu.set_codes(read_codes(os.path.join(os.path.dirname(__file__), "../codes.txt")))
n = int(sys.argv[2]) if len(sys.argv) > 2 else 300
key = sys.argv[3] if len(sys.argv) > 3 else ""
el = lambda e: (e.read(0x04000006, "u16") - 192) % 263
cur = {}; rows = []
emu.on_exec(0x02188758, lambda e: cur.__setitem__("u0", el(e)))
emu.on_exec(0x021888BE, lambda e: cur.__setitem__("u1", el(e)))
def dec(e):   # after the logic returned (cave: "cmp r6, #0" path, before the vcount of the decision)
    rows.append((cur.get("u0"), cur.get("u1"), el(e), e.read(0x023DFC40) + e.read(0x023DFC54)))
emu.on_exec(LOGIC_BLX + 8, dec)
ends = []   # (lines from decision to the VBlank wait, extra draw done?) per logic frame
def wait(e):
    if "d" in cur: ends.append(((e.read(0x04000006, "u16") - 192) % 263 - cur.pop("d"), cur.pop("x", 0)))
emu.on_exec(0x020051A0, wait)
emu.on_exec(LOGIC_BLX + 12, lambda e: cur.__setitem__("d", el(e)))
emu.on_exec(EXTRA_BLX, lambda e: cur.__setitem__("x", 1))
emu.run(n, inputs=[(0, n, key)] if key else [])
rows = [r for r in rows if None not in r]
sl = [263 - (r[2] + r[3] + 16) for r in rows]
avg = lambda i: sum(r[i] for r in rows) / len(rows)
print(f"logic frames {len(rows)}: start {avg(0):.0f} end {avg(1):.0f} decision {avg(2):.0f} DT+TAIL {avg(3):.0f}; "
      f"tail(no draw) {max([t for t, x in ends if not x] or [0])} max; slack avg {sum(sl)/len(sl):.0f} min {min(sl)} max {max(sl)}; fits {sum(s >= 0 for s in sl)}")
steps = sum(1 for _ in rows)
print(f"logic steps {steps} in {n} frames (150 = no slowdown); extra draws {sum(x for _, x in ends)}")
