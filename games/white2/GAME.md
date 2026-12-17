# Pokemon White 2 at 60 fps

Game ID `IRDO 012AF769`. Same engine as Pokemon Black (`games/black/`): the plan is to port Black's
field interpolation cave (`games/black/caves/field.s`) and its codes.

## Current status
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
1. Field code ports from Black by masked signatures: same functions, overlay ov036 instead of ov021.
   Static matching fails for arm9 functions in the compressed part of arm9: take their addresses from
   the BL targets of matched overlay functions, or from the running game.
