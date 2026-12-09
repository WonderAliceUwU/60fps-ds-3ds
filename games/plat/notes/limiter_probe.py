"""Count main-loop iterations (game steps) per 60 frames from boot, original vs patched limiter."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu

LOOP_END = 0x02000DF8      # str r5,[r4,#0x30]  (gSystem.frameCounter = 0), once per loop
PATCH = [(0x12000DC8, 0xE006)]  # bne -> b: skip the extra OS_WaitIrq

def probe(codes, frames=1500, shot=None):
    e = Emu("roms/Pokemon Platinum.nds")
    e.set_codes(codes)
    n = [0]; base = [0]
    def hit(em):
        n[0] += 1; base[0] = em.regs()["r4"]
    e.on_exec(LOOP_END, hit)
    out = []
    for s in range(frames // 60):
        n[0] = 0
        # press A now and then to get through the intro
        e.run(60, inputs=[(30, 4, "A")] if s > 8 else [])
        out.append(n[0])
    if shot: e.screenshot(shot)
    return out, base[0]

# One DeSmuME per process: run once per mode.
name = sys.argv[1] if len(sys.argv) > 1 else "original"
codes = PATCH if name == "patch" else []
if True:
    o, b = probe(codes, shot=f"out/plat_{name}.png")
    print(f"{name:8s} gSystem={b:08X} steps/60f: {o}")
