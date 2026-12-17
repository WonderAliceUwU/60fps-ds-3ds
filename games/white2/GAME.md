# Pokemon White 2 at 60 fps

Game ID `IRDO 012AF769`. Same engine as Pokemon Black (`games/black/`): the plan is to port Black's
field interpolation cave (`games/black/caves/field.s`) and its codes.

## Current status
- **2026-12-17, session 1d (stopped at 97% weekly quota): story progress toward the first battle.**
  States (cheats off): 1 bedroom; **2 Aspertia outside the player's house** (after mom's talk, free
  control); **3 Aspertia north road, below the gate to Route 19** (after the Hugh scene, rival named
  "HughAAA"; an NPC blocks the gate). The starter is given at the Aspertia lookout (Bianca): not found
  yet. From state 2 the route used: LEFT:48 UP:240, A x30, A x40 (Hugh scene), RIGHT:16 UP:300,
  RIGHT:96 UP:300, RIGHT:64 UP:800 = state 3. Next: find the lookout (try the hill with the lamp post
  north-west of the main road), get the starter, then test field -> battle (Black `tests/encounter.json`
  analogue, watching the table words 0x021CA020/24 and 0x021C9F28 inside the battle overlay).
- **2026-12-17, session 1c: smooth overworld ported and working in the bench.** `caves/field.s` is
  Black's cave with White 2 addresses (built by `notes/build.py`), codes in `codes.txt`.
  Measured from state 1: walking 48 logic steps in both versions, same final x, extra draw on every
  logic step, picture changes 60/96 frames vs 36/96 (`notes/smoke.py`). `tests/walk.json` OK (55/55
  steps, same distance). `notes/visual.py` (idle: every patched frame is an original picture) OK.
  Render item setter found with a write watchpoint: **0x0204EA54, Thumb** (same body as Black's ARM
  0x0204F638); hooked by the cave with a 12-byte trampoline (bx pc / nop / ldr pc,[pc,#-4] / set_hook).
  Map object buffer is at **MMDLSYS+0x1C** (Black +0x18), stride 0x100, xyz +0x44 (player slot 0,
  x at 0x0223DA28 in state 1). Camera load 0x0204A664 is **Thumb** (call 0x0204A665: calling it as
  ARM hung the game). Guard word 0x02005168 = F000F963.
  `notes/roam.py` (640 frames around the house: stairs warp to the ground floor and the mom's talk
  event): 320 logic steps and the same final x/z in both versions, no hang.
  Delivered to the Retroid (master.xml push). **Not checked yet:** battles (field -> battle overlay
  swap; table words conditioned like Black; no Pokemon yet in state 1), bike, heavy cities (budget), cutscenes,
  and whether 0x023DE000-0x023DFFFF stays free everywhere (zero in state 1). Next: Black's tests
  (encounter, stairs, bike) need White 2 states.
- **2026-12-17, session 1b: new game started from boot** (`notes/drive.py boot ...`, player "AAAA").
  `states/1.dst`: player's bedroom in Aspertia, free control (LEFT walks), cheats off.
  Confirmed in the running game: field logic 0x0217FFA4 / draw 0x0218015C alternate every frame (30 Hz
  each), table words 0x021CA020/24 hold 0x0217FFA5 / 0x0218015D.
  Fieldmap (r1 of logic/draw, 0x02263320 in state 1) offsets vs Black: MMDLSYS **+0x40** (Black +0x38),
  G3D camera **+0xB4** (+0xA4), map anim system **+0x50** (+0x48), per-frame updater +0x28 (same),
  prologue mode **+0x13C** (+0x12C), events struct [arg0+0x1C] with gate byte **+0x1CE** (+0x1C8).
  Seq/parity bytes not found in fm+0..0x200 (not needed: the cave hooks through the table).
  Functions: event gate clear 0x0201744C (Black 0x020129F0), end of logic 0x02180114 calls prologue
  0x02180910 (Black 0x02189084) -> table **0x021C9F28**[fm+0x13C], entry 0 = **0x021810BD** (Black
  0x021897DD), which loads the camera with **0x0204A664** (Black 0x02048AD0). Main loop word at
  0x020051A0 = 0xED1CF074 (`blx 0x02079BDC`, OS_WaitIrq). Map anim advance 0x021844E4 (reads [+0x50],
  guard +0x1C to check), draw-only part 0x021879AC.
  Render item setter (Black 0x0204F638) NOT found: Black's byte pattern is not in White 2 arm9.
  Find it with a write watchpoint on the player's render item position, or from the player update
  (candidate ov036 0x021964B4).
- **2026-12-17, session 1 (stopped early: weekly quota).** No codes yet, no savestates yet.
- Static port map done with `notes/sig.py` (masked Thumb signatures of Black's functions searched in the
  extracted White 2 binaries, `tools/rom.py extract`) and `notes/sdis.py` (static disassembly).
  The field overlay is **ov036** (Black: ov021). Matches below are high-confidence where noted.
- **Next steps:**
  1. Get a field state: no White 2 save exists on the Retroid. Either the player saves one with
     `tools/play.py games/white2` (best: a town, free control, cheats off) or drive a new game from boot
     (see Black's `notes/drive.py`). Save as `states/1.dst`.
  2. Confirm in the emulator (exec hooks) that 0x0217FFA4 / 0x0218015C alternate per frame (logic/draw)
     and find the fieldmap offsets (Black: +0x38 MMDLSYS, +0xA4 G3D camera, +0x28, +0x48, +0xC4 seq,
     +0xC9 parity, +0x12C prologue mode). They may have shifted in B2W2.
  3. Find in the running game (arm9 compressed part, so static matching fails): the render item setter
     (Black 0x0204F638, called by the player/NPC update, White 2 candidate caller ov036 0x021964B4),
     GFL camera load (Black 0x02048AD0), OS_WaitIrq (White 2 main loop `blx 0x02079BDC` at 0x020051A0),
     event-gate functions (Black 0x020129FC / 0x020129F0), prologue table (Black 0x021D35D8, read by
     Black 0x02189084).
  4. Port `field.s` with the new addresses, `codes.txt` with the table hooks at 0x021CA020/24
     (each conditioned on its own original value, as in Black), tests as in `games/black/tests/`,
     and `notes/visual.py`-style idle checks (Black lessons 16-18).

## Memory map (White 2, static, not yet confirmed in the emulator)
| White 2 | Black | What | Confidence |
|---|---|---|---|
| ov036 0x0217FFA4 | ov021 0x02188758 | field logic step (Thumb) | signature 22/30 |
| ov036 0x0218015C | ov021 0x02188910 | field draw (Thumb) | 23/32 |
| ov036 0x021CA020 / 0x021CA024 | ov021 0x021D36D0 / D4 | seq-3 entries of the field function table (hold 0x0217FFA5 / 0x0218015D; table base 0x021CA008) | exact (only hits) |
| ov036 0x02180114 | ov021 0x021888C8 | end of logic step: starts the 3D frame | 20/22 |
| ov036 0x021844E4 | ov021 0x0218CC34 | map anim advance (in draw) | 19/20 |
| ov036 0x021879AC | ov021 0x0219047C | draw-only part of the fm+0x28 object (balloon tail) | 6/6 |
| ov036 0x02187910 | ov021 0x021903E0 | per-frame updater (fm+0x28) | 26/26 |
| ov036 0x021810F0 | ov021 0x02189810 | 3D draw of the field | 23/26 |
| ov036 0x021964B4 | ov021 0x0219F174 | player update (calls the render item setter) | 13/18 |
| arm9 0x020051A0 | arm9 0x020051A0 | main loop `blx OS_WaitIrq` (White 2 target 0x02079BDC) | exact |
Dispatcher (Black 0x02188B58) not found yet: the signature hit 0x021803D4 is a debug-print block.
Black's prologue chain (0x02189084, 0x021897DC) did not match cleanly: look for the caller of the
table at fm+0x12C from 0x02180114's callees.

## Lessons for this game
2. Check each called function's mode in the new game: Black's camera load is ARM, White 2's is Thumb
   (`bl` from Thumb = Thumb target). Calling it as ARM hung the game on the first extra draw.
3. When a function's bytes don't match, find it with a write watchpoint on what it writes (setter:
   player x copies while walking, writer pc in seconds).
1. Field code ports from Black by masked signatures: same functions, overlay ov036 instead of ov021.
   Static matching fails for arm9 functions in the compressed part of arm9: take their addresses from
   the BL targets of matched overlay functions, or from the running game.
