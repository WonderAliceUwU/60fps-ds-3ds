"""Assemble caves/field.s and rewrite its block in codes.txt (between the "## 60 FPS overworld" header
comments and the ov021 conditional). python build.py"""
import os, subprocess, sys
g = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
root = os.path.join(g, "../..")
out = subprocess.run([sys.executable, os.path.join(root, "tools/asm.py"), "asm", "023DEC00", "-f",
                      os.path.join(g, "caves/field.s")], capture_output=True, text=True)
if out.returncode or "Error" in out.stderr:
    raise SystemExit(out.stderr)
cave = out.stdout.strip().splitlines()
assert int(cave[-1].split()[0], 16) < 0x023DF400, "cave overlaps its variables"
lines = open(os.path.join(g, "codes.txt")).read().splitlines()
i = next(k for k, l in enumerate(lines) if l.startswith("023DEC00") or l.startswith("023DF000"))
j = next(k for k, l in enumerate(lines) if l.startswith("# ov021 (field) loaded"))
lines[i:j] = cave
# main loop hook: blx to loopend, the cave's first instruction
asm = subprocess.run([sys.executable, os.path.join(root, "tools/asm.py"), "asm", "020051A0",
                      ".thumb; blx 0x" + cave[0].split()[0]], capture_output=True, text=True).stdout.split()
lines = [" ".join(asm[:2]) if l.startswith("020051A0 ") else l for l in lines]
# table hooks: entry_logic = first word, entry_draw = the second "push" (same push as entry_logic)
push = "E92D4FF7"   # push {r0, r1, r2, r4-r11, lr}: first instruction of entry_logic and entry_draw
upd, drw = [c.split()[0] for c in cave if c.split()[1] == push][:2]
for k, l in enumerate(lines):
    if l.startswith("021D36D0 "): lines[k] = "021D36D0 " + upd
    if l.startswith("021D36D4 "): lines[k] = "021D36D4 " + drw
open(os.path.join(g, "codes.txt"), "w").write("\n".join(lines) + "\n")
print(f"cave {len(cave)} words, ends {cave[-1].split()[0]}")
