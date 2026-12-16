"""v1.4: how often the game skips a draw because the previous one ran over time (its own frame
skip, invisible to Azahar's FPS counter). draw() (0x10E55C..0x10E684) is timed with GetSystemTick;
over 16666 us (60 Hz) or 33333 us (30 Hz), with the skip enabled ([sys+0x1C]+0x1FC == 1), it sets
[sys+0x1C]+0x1FE = 1 and the next draw is skipped (0x10E538, which clears it). A memory watch on
that byte counts the sets. Runs on the debug core; patch mode = patch60_14 in RAM (its VBL hook
forces 60 Hz in battle, no cheat).

    .venv/bin/python games3ds/oras/notes/skip14.py <orig|patch> <state> <frames> [clock %] ["KEY*n,..."]
Env MASH=1: press A every 40 VBlanks after the key script (goes through battle menus).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import emu14  # noqa: E402
import patch60_14 as Q  # noqa: E402

mode, state, frames = sys.argv[1], sys.argv[2], int(sys.argv[3])
clock = sys.argv[4] if len(sys.argv) > 4 else "100"
plan = []
for part in (sys.argv[5].split(",") if len(sys.argv) > 5 and sys.argv[5] else []):
    k, n = part.split("*")
    plan += [None if k == "NONE" else k] * int(n)
emu = emu14.new_emu14(debug=True, options={"citra_cpu_clock_percentage": clock})
emu.run(1)
emu.load_state(state)
if mode == "patch":
    from ab14 import apply14
    print("hooks", len(apply14(emu)[0]))
gfx = emu.read(Q.SYS + 0x1C)
print(f"skip enabled byte {emu.read(gfx + 0x1FC, 'u8')}, alt byte {emu.read(gfx + 0x1FD, 'u8')}")
emu.watch_add(gfx + 0x1FE, 1)
emu.watch_add(gfx + 0x1FC, 1, reads=True)  # read once per finished draw (0x10E640)
sets, n60, per, draws, nodraw = 0, 0, [], 0, 0
for f in range(frames):
    k = plan[f] if f < len(plan) else ("A" if os.environ.get("MASH") and f % 40 < 2 else None)
    emu.step(k)
    hits = emu.watch_hits()
    sets += sum(1 for h in hits if h[0] == "W" and h[3] == gfx + 0x1FE and h[2] == 1)
    d = sum(1 for h in hits if h[0] == "R" and h[3] == gfx + 0x1FC)
    draws += d
    nodraw += d == 0 and emu.read(Q.FLAG, "u8") == 0
    n60 += emu.read(Q.FLAG, "u8") == 0
    if f % 100 == 99:
        per.append(sets)
print(f"{mode} clock {clock}%: {sets} skipped draws in {frames} VBlanks, 60 Hz VBlanks {n60};"
      f" cumulative per 100: {per}; draws {draws}, 60 Hz VBlanks without a draw {nodraw}")
