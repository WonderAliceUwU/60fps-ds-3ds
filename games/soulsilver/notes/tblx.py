"""AR codes for a Thumb `blx <cave>` at a site (two 16-bit writes when the site is not 4-aligned).
    tblx.py <site> <cave> [comment]"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from asm import assemble
site, cave = int(sys.argv[1], 16), int(sys.argv[2], 16)
c = " ".join(sys.argv[3:])
(ad, w), = assemble(site, ".thumb\nblx 0x%X" % cave)[:1]
if site % 4 == 0:
    print(f"{site:08X} {w:08X}   # Thumb blx 0x{cave:08X} {c}")
else:
    print(f"1{site:07X} 0000{w & 0xFFFF:04X}   # Thumb blx 0x{cave:08X} {c}, first half")
    print(f"1{site+2:07X} 0000{w >> 16:04X}   # second half (unaligned site)")
