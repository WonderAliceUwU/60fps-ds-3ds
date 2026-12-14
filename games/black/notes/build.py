"""Assemble caves/field.s and caves/anim.s and rewrite their block in codes.txt (between the "## 60 FPS
overworld" header comments and the ov021 conditional). python build.py"""
import os, subprocess, sys
g = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
root = os.path.join(g, "../..")
out = subprocess.run([sys.executable, os.path.join(root, "tools/asm.py"), "asm", "023DEC00", "-f",
                      os.path.join(g, "caves/field.s")], capture_output=True, text=True)
if out.returncode or "Error" in out.stderr:
    raise SystemExit(out.stderr)
cave = out.stdout.strip().splitlines()
assert int(cave[-1].split()[0], 16) < 0x023DF400, "cave overlaps its variables"
out = subprocess.run([sys.executable, os.path.join(root, "tools/asm.py"), "asm", "023DE800", "-f",
                      os.path.join(g, "caves/anim.s")], capture_output=True, text=True)
if out.returncode or "Error" in out.stderr:
    raise SystemExit(out.stderr)
anim = out.stdout.strip().splitlines()
assert int(anim[-1].split()[0], 16) < 0x023DEC00, "anim cave overlaps the field cave"
ANIM_HDR = ("# caves/anim.s at 0x023DE800: sub-frame interpolation of 3D animations played at half speed "
            "(gift-box cutscene).\n# field.s 'patch' points the joint-animation entry of the NNS anim "
            "table (arm9 0x020A8224) here.")
lines = open(os.path.join(g, "codes.txt")).read().splitlines()
i = next(k for k, l in enumerate(lines) if l.startswith("023DEC00") or l.startswith("023DF000"))
j = next(k for k, l in enumerate(lines) if l.startswith("# The field's seq-3 logic/draw table"))
lines[i:j] = cave + ANIM_HDR.split("\n") + anim
# table hooks: entry_logic = first word, entry_draw = the second "push" (same push as entry_logic)
push = "E92D4FF7"   # push {r0, r1, r2, r4-r11, lr}: first instruction of entry_logic and entry_draw
upd, drw = [c.split()[0] for c in cave if c.split()[1] == push][:2]
pro = [c.split()[0] for c in cave if c.split()[1] == "E1A0C000"]   # mov r12, r0: first of pro_hook
assert len(pro) == 1, pro
for k, l in enumerate(lines):
    if l.startswith("021D35D8 "): lines[k] = "021D35D8 " + pro[0]
    if l.startswith("021D36D0 "): lines[k] = "021D36D0 " + upd
    if l.startswith("021D36D4 "): lines[k] = "021D36D4 " + drw
open(os.path.join(g, "codes.txt"), "w").write("\n".join(lines) + "\n")
print(f"cave {len(cave)} words, ends {cave[-1].split()[0]}; anim cave {len(anim)} words, ends {anim[-1].split()[0]}")
