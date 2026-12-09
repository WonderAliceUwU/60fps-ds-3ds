"""HP gauge drain in the rival battle (state 3, A every 40 frames): frames during which the HP gauge
task 0x02262988 runs, grouped in drains. Run: original|patch"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
from codes import read_codes
e = Emu("roms/Pokemon Platinum.nds")
e.load_state("games/plat/states/3.dst")
if sys.argv[1] == "patch": e.set_codes(read_codes("games/plat/codes.txt"))
hits = set()
e.on_exec(0x02262988, lambda em: hits.add(em.frame))
e.on_exec(0x022674F8, lambda em: hits.add(em.frame))
for s in range(60):
    e.run(60, inputs=[(f, 3, "A") for f in range(0, 60, 40)])
fr = sorted(hits); runs = []
for f in fr:
    if runs and f - runs[-1][1] <= 3: runs[-1][1] = f
    else: runs.append([f, f])
print("drains (start, frames):", [(a, b - a + 1) for a, b in runs])
