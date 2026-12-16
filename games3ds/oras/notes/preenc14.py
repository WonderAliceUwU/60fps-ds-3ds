"""v1.4 bench: a state a few seconds BEFORE a wild battle loads (to record the encounter
transition and the battle intro). Like encounter14.py, but keeps in-memory states every 10
VBlanks and, once DllBattle loads, writes the one `back` VBlanks earlier (cheats off, original).

    .venv/bin/python games3ds/oras/notes/preenc14.py <field state> <out state> <back> [legs] [prefix]
e.g. field14.st, after DOWN*600: legs "LEFT,RIGHT", prefix "DOWN*600,LEFT*48".
"""
import ctypes as C
import lzma
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import emu14  # noqa: E402
import patch60_14 as Q  # noqa: E402

src, out, back = sys.argv[1], sys.argv[2], int(sys.argv[3])
legs = (sys.argv[4] if len(sys.argv) > 4 else "LEFT,RIGHT").split(",")
emu = emu14.new_emu14()
emu.run(1)
emu.load_state(src)
if len(sys.argv) > 5:
    for part in sys.argv[5].split(","):
        k, n = part.split("*")
        emu.run(int(n), k)


def snap():
    n = emu.lib.retro_serialize_size()
    buf = C.create_string_buffer(n)
    assert emu.lib.retro_serialize(buf, n)
    return buf.raw


ring = []
thunk = Q.HOOKS["MOTB"][0]
for i in range(8000):
    if i % 10 == 0:
        ring = (ring + [(i, snap())])[-(back // 10 + 2):]
    emu.step(legs[(i // 28) % len(legs)])
    if emu.host(thunk) and emu.read(thunk - 4) == 0xE51FF004 and emu.read(thunk) == 0x003BFCBC:
        print("battle CRO at VBlank", i + 1, flush=True)
        break
else:
    raise SystemExit("no battle")
j, raw = min(ring, key=lambda r: abs((i + 1 - r[0]) - back))
with lzma.open(out + ".xz" if not out.endswith(".xz") else out, "wb", preset=1) as f:
    f.write(raw)
print(f"saved {out} at VBlank {j} ({i + 1 - j} before DllBattle)")
