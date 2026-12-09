"""Rebuild the "## Optional: Battles at 60." group of codes.txt from caves/battle.s and the site list.
Variables (0x023DF400-0x023DF41F) and the zero tail of the WHITE list are not written by the codes
(the cheat engine would reset the variables every frame)."""
import re, subprocess
SITES = """0201CDFC EB10F3C2   # Thumb blx 0x023DF420 (SysTaskManager_ExecuteTasks callback call)
1203D1BE 0000F3A2   # Thumb blx 0x023DF424 (ApplicationMain_Battle: bl Battle_Main), first half
1203D1C0 0000E932
12000DFE 0000F3DE   # Thumb blx 0x023DF428 (main loop: bl ExecScreenFade), first half
12000E00 0000EB14
02000E0C EB0EF3DE   # Thumb blx 0x023DF42C (main loop: bl SoundSystem_Tick)
120146CE 0000F3CA   # Thumb blx 0x023DF430 (ParticleSystem_UpdateAll: bl ParticleSystem_Update), first half
120146D0 0000EEB0
020077FC EE1AF3D7   # Thumb blx 0x023DF434 (PokemonSpriteManager_DrawSprites: bl sprite anim tick)
02000D8C EB54F3DE   # Thumb blx 0x023DF438 (main loop: bl ReadKeypadAndTouchpad)
0201465C EEEEF3CA   # Thumb blx 0x023DF43C (ParticleSystem_Draw: blx SPLManager_Draw)
02007768 47184B00   # Thumb ldr r3,[pc,#0] + bx r3 -> 0x023DF440 (PokemonSpriteManager_DrawSprites entry)
0200776C 023DF440
0200C7EC 47184B00   # Thumb ldr r3,[pc,#0] + bx r3 -> 0x023DF444 (SpriteSystem_DrawSprites entry)
0200C7F0 023DF444
0200C8A0 47184B00   # Thumb ldr r3,[pc,#0] + bx r3 -> 0x023DF448 (SpriteSystem_FreeSpriteManager entry)
0200C8A4 023DF448
223DF0F1 00000008   # enable "Battles at 60" (the gate counts it down per step): last, after the caves"""
HEAD = """## Optional: Battles at 60. Battles run at 60 fps at the original speed (cave source: caves/battle.s).
## Needs the "60 FPS" codes. Per-step battle logic, tasks, particles, Pokemon sprite anims, fades and
## sound ticks run only on even steps (original timing); drawing runs every step."""
out = subprocess.run([".venv/bin/python", "tools/asm.py", "asm", "023DF400", "-f", "games/plat/caves/battle.s"],
                     capture_output=True, text=True, check=True).stdout.split("\n")
cave = [l.strip() for l in out if re.match(r"^[0-9A-F]{8} [0-9A-F]{8}$", l.strip())]
cave = [l for l in cave if not 0x023DF400 <= int(l[:8], 16) < 0x023DF420]
while cave and cave[-1].endswith("00000000") and cave[-2].endswith("00000000"):
    cave.pop()  # keep one zero: the WHITE terminator
p = "games/plat/codes.txt"; s = open(p).read()
i = s.index("## Optional: Battles at 60.")
j = s.find("\n## Optional:", i + 1)  # this group must be followed by another optional group or the end
rest = s[j:] if j >= 0 else "\n"
s = s[:i] + HEAD + "\n" + "\n".join(cave) + "\n" + SITES + rest
open(p, "w").write(s)
print(f"{len(cave)} cave words, ends {cave[-1][:8]}")
