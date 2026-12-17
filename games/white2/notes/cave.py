"""Addresses inside the field cave, read from codes.txt (so probes survive the cave growing).
from cave import DRAW_BLX, LOGIC_BLX, EXTRA_BLX  (each blx; +4 = right after it returns)"""
import os
_w = [l.split() for l in open(os.path.join(os.path.dirname(__file__), "../codes.txt"))
      if l[:4] == "023D" and len(l.split()) >= 2]
_blx = [int(a, 16) for a, v in _w if v.upper() in ("E12FFF32", "E12FFF33")]
DRAW_BLX, LOGIC_BLX, EXTRA_BLX = _blx[:3]   # timed normal draw, logic step, extra draw
