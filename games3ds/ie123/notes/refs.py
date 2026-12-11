"""Static refs in ina_main1 (dump) + code.bin: branches to <addr> and literal words equal to <addr>.
    .venv/bin/python games3ds/ie123/notes/refs.py <addr> [...]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cdis import M1, M1BASE, CODE, BASE  # noqa: E402
for t in (int(x, 0) for x in sys.argv[1:]):
    for buf, base in ((M1, M1BASE), (CODE, BASE)):
        for i in range(0, len(buf) - 3, 4):
            w = int.from_bytes(buf[i:i + 4], "little"); a = base + i
            if w == t:
                print(f"{t:#x}: literal at {a:#x}")
            elif (w >> 25) & 7 == 5:
                off = (w & 0xFFFFFF) - ((w & 0x800000) << 1)
                if a + 8 + off * 4 == t:
                    print(f"{t:#x}: {'bl' if w >> 24 & 1 else 'b'} cond{w >> 28:X} at {a:#x}")
