"""Smoke test of the 3DS bench: boot ORAS, run N frames, save a state, read the frame-mode flag.

    .venv/bin/python games3ds/oras/notes/bench_smoke.py [frames]
"""
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, "games3ds", "tools"))
from emu3ds import Emu3DS  # noqa: E402

frames = int(sys.argv[1]) if len(sys.argv) > 1 else 600
t = time.time()
emu = Emu3DS(os.path.join(ROOT, "roms", "Pokemon Omega Ruby.3ds"))
print(f"boot {time.time() - t:.1f}s")
t = time.time()
emu.run(frames)
dt = time.time() - t
print(f"{frames} frames in {dt:.1f}s ({frames / dt:.1f} fps)")
emu.screenshot(os.path.join(ROOT, "out", "oras", f"bench_{frames}.png"))
t = time.time()
st = emu.save_state(os.path.join(ROOT, "games3ds", "oras", "states", "bench.st"))
print(f"state {os.path.getsize(st) / 1e6:.1f} MB in {time.time() - t:.1f}s")
t = time.time()
print(f"code[0x100000] = {emu.read(0x00100000):#010x}  (page table found in {time.time() - t:.1f}s)")
print(f"frame-mode flag [0x08C650C1] = {emu.read(0x08C650C1, 'u8')}  (1 = 30 Hz)")
