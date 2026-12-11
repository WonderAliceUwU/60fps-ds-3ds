"""Battle acceptance test: length of one whole battle turn in VBlanks, 30 Hz original vs 60 Hz
forced + patch60 (same state, no input).

From `battle_turn.st` (Flash chosen; ~900 VBlanks at 30 Hz: Flash anim, text, Poochyena attacks,
HP 102->101, back at the command menu). "Back at the menu" = every indicator word below holds its
command-menu value again (found by comparing battle_menu.st with the end of the turn: words equal
at both, different through the whole middle of the turn). Also prints when each indicator first
leaves and returns, which shows which phase of the turn is still fast.

    .venv/bin/python games3ds/oras/notes/turnlen.py [orig|patch|60] [frames]   # one mode
    .venv/bin/python games3ds/oras/notes/turnlen.py                            # orig and patch
PATCH_NAMES=A,B limits the hooks written; TURN_STATE=battle_intro measures the battle intro
(wild Pokemon appears, "Go!" send-out, up to the command menu) instead.
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(ROOT, "games3ds/oras/states", os.environ.get("TURN_STATE", "battle_turn") + ".st")
FLAG = 0x08C650C1
# address: command-menu value
IND = {0x08152BF0: 0x0000076A, 0x083F8A7C: 2, 0x083F8C20: 0x14, 0x0852FCB4: 0,
       0x0852FD04: 0x01000000, 0x08530118: 0x01010000, 0x08554760: 0x16, 0x0857D910: 4,
       0x08C3D788: 0x001F003F}


def child(mode, frames):
    sys.path[:0] = [os.path.join(ROOT, "games3ds", "tools"), HERE]
    from emu3ds import Emu3DS
    emu = Emu3DS(os.path.join(ROOT, "roms", "Pokemon Omega Ruby.3ds"))
    emu.run(1)
    emu.load_state(STATE)
    if mode == "patch":
        from patch60 import apply
        names = os.environ.get("PATCH_NAMES")
        print("hooks:", ",".join(apply(emu, names.split(",") if names else None)))
    trans = {a: [] for a in IND}
    prev = {a: emu.read(a) == v for a, v in IND.items()}
    end = None
    for f in range(1, frames + 1):
        if mode != "orig":
            emu.write(FLAG, 0, 1)
        emu.step(None)
        allm = True
        for a, v in IND.items():
            m = emu.read(a) == v
            allm &= m
            if m != prev[a]:
                trans[a].append(("+" if m else "-") + str(f))
                prev[a] = m
        if allm and f > 60 and end is None:
            end = f
            if os.environ.get("SHOT"):
                emu.screenshot(os.path.join(ROOT, "out", "oras", f"turnend_{mode}.png"))
            if not os.environ.get("FULL"):
                break
    for a in IND:
        print(f"  {a:08X} " + " ".join(trans[a][:12]))
    print(f"TURN {end}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        child(sys.argv[2], int(sys.argv[3]))
        sys.exit()
    modes = [sys.argv[1]] if len(sys.argv) > 1 else ["orig", "patch"]
    frames = int(sys.argv[2]) if len(sys.argv) > 2 else 1400
    for m in modes:
        r = subprocess.run([sys.executable, __file__, "--child", m, str(frames)],
                           capture_output=True, text=True)
        print(f"== {m}")
        print("\n".join(l for l in r.stdout.splitlines()))
