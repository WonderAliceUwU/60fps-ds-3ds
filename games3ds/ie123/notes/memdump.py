"""Dump a CRO as loaded in a bench state (mod words included) and take a screenshot.

    .venv/bin/python games3ds/ie123/notes/memdump.py <state> <out.mem> [--ie2] [--old]
IE1 ina_main1 at 0xA89000, IE2 ina_main2 at 0x9EC000 (lengths of the v3.2 files). Screenshot next to the dump.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ie import make_emu  # noqa: E402
ROOT = os.path.abspath(__file__ + "/../../../..")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
ie2 = "--ie2" in sys.argv
base, name = (0x9EC000, "ina_main2.cro") if ie2 else (0xA89000, "ina_main1.cro")
size = os.path.getsize(os.path.join(ROOT, "out", "ie123", "translation", "romfs", "cro", name))
emu = make_emu(args[0], new3ds="--old" not in sys.argv)
emu.step(None)
buf = bytearray()
for a in range(base, base + size, 0x1000):
    buf += emu.read_bytes(a, min(0x1000, base + size - a)) if emu.host(a) else bytes(min(0x1000, base + size - a))
open(args[1], "wb").write(buf)
emu.screenshot(os.path.splitext(args[1])[0] + ".png")
print(f"{len(buf):#x} bytes from {base:#x}")
