"""Let a match run, answering every duel prompt with the left command button, and report per-30-frame
how many frames changed on the bottom screen (30 = 60 fps, 15 = 30 fps). Saves a state every 300
frames to out/ie123/auto/<f>.st.xz and a screenshot per window.

    .venv/bin/python games3ds/ie123/notes/autoplay.py <state> <frames> [x y]
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ie import make_emu, screens, OUT  # noqa: E402
st, n = sys.argv[1], int(sys.argv[2])
tx, ty = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (50, 220)
emu = make_emu(st); emu.run(1)
d = os.path.join(OUT, os.environ.get("AUTO_DIR", "auto")); os.makedirs(d, exist_ok=True)
prev = screens(emu)[1]; cb = 0; line = []
for f in range(1, n + 1):
    emu.touch = (tx, ty) if f % 90 < 6 else None
    emu.step(None)
    cur = screens(emu)[1]; cb += cur != prev; prev = cur
    if f % 30 == 0:
        emu.screenshot(os.path.join(d, f"{f:05d}.png")); line.append(f"{f}:{cb}"); cb = 0
    if f % 300 == 0:
        emu.save_state(os.path.join(d, f"{f:05d}.st"))
print(" ".join(line))
