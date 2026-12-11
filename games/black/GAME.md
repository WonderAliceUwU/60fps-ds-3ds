# Pokemon Black at 60 fps

Internal ROM name `POKEMON B`, game ID `IRBO 106820A5`. Codes in `codes.txt`, tests in `tests/`.

## Current status
- **Retroid report fixes (2026-12-10, evening)** after the player tested the 21:02 push:
  1. **Battle crash on the first move: fixed.** While ov093 (battle) loads over ov021, ov021's
     dispatcher words (the old AR condition) stay intact for ~14 frames, so the codes wrote the two table
     pointers into ov093 code; the battle froze at "used Tackle!". Each table write is now conditioned on
     the table word itself holding ov021's pointer. `tests/encounter.json` (field -> wild battle -> Tackle)
     checks ov093 is byte-identical; bench states 6/13 start inside the battle and never showed it.
  2. **Ghost / trail on the player: fixed.** Sprites are drawn from render items (billboard actors,
     container items at [c+8] + i*0x1C, xyz at +4) that the logic step copies from the map objects with
     the setter 0x0204F638; the cave only interpolated the map objects, so in the extra frame every sprite
     was half a step ahead of the camera (player 1 px off every other frame). The setter is now hooked
     (`b set_hook`) and logs each item's old position during the logic step; the extra draw writes the
     midpoint and restores. Player screen y now matches the original exactly (`notes/` cap test: blocks
     of 8 frames, no alternation), walking and on the bike.
  3. "Some intro scenes still look 30": only the overworld field is patched; intro/cutscene procs are
     other code. Not looked at.
  - The arm9 patches (main loop 0x020051A0, setter 0x0204F638) are no longer AR codes: the cave applies
    them while the field runs, only while the word is still original, with D-cache clean + I-cache
    invalidate (melonDS caches; 0x0204F638 is in the compressed part of arm9, which starts ~0x0200800C).
  - All tests OK (walk, run, stairs, grass, bike, encounter), delivered form boots, 386 codes / 14 parts.
    Not pushed yet.
- **Overworld 60 fps by interpolation, working in the bench** (2026-12-10, `caves/field.s`, codes.txt
  "60 FPS overworld", 9 guarded parts). Logic stays 30 steps/s (so no timer/speed rescaling at all); on
  the logic frame the cave also draws, with every map object and the G3D camera half way between the
  previous and new step, then restores them. Measured: scroll 1 px every frame instead of 2 px every
  other frame (`notes/shift.py`), player centred, walking NPCs drawn at half steps (`notes/npc_probe.py`).
- **Crash fixed (session 2)**: the old hook rewrote the dispatcher's 2-byte `blx r2` (0x02188B86) as a
  4-byte `blx cave`. When the code was first written while the game was inside that call (any state
  saved mid-frame, or on hardware a slow frame / overlay load), the return address landed in the middle
  of the new instruction and the game froze (all postgame-save states froze at once). Now the cave is
  reached through the field's function table (data words 0x021D36D0/D4 -> entry_logic/entry_draw).
- **Budget now includes the frame's tail** (session 2): after the field dispatcher the main loop does
  more work (on the bike ~60 lines of map streaming, walking ~8). The fixed 16-line margin let the extra
  draw overrun on the first bike step: one frame lost, bike stopped a tile short (`tests/bike.json`).
  A second hook (arm9 main loop 0x020051A0, `blx OS_WaitIrq` -> `blx loopend`, same length) measures
  the tail every frame (TAIL, decays 4 lines/frame). Check: elapsed + DT + TAIL + 8 < 263.
- Tests (`tests/`, all OK): walk, run, stairs (warp event: same fade timeline), grass (Route 1, 52/52
  steps, same encounter timing), bike (50/50 steps, same distance). Battle states 6/13: untouched.
  Delivered form (guard + block writes) checked: boot OK, walk smooth (`notes/delivered.py`).
- Extra-draw fit rate in DeSmuME (`notes/slack.py`, % of logic steps that also draw): Nuvema walking
  down 98, right 94, left 19; Route 1 walking 66-74 (one frame lost per tile: the tile-boundary step
  loads map rows); bike ~45; **Castelia 0** (needs ~12-30 more lines: logic ~110 + draw ~124). No
  slowdown anywhere (same logic step count as the original). Real speed on the Retroid unknown:
  melonDS may be faster or slower than DeSmuME. When only some steps fit, 30 and 60 mix (judder);
  if the player finds that worse than steady 30, add hysteresis (as SoulSilver's load fallback).
- Per-draw side effects in the new scenes (`notes/draw_side.py`): same set as Nuvema plus 0x0227D3xx
  words, which are positions copied from map objects to attached 3D objects at every draw (caller ov021
  0x021AC3F8 -> setter 0x0204F638): they follow the interpolated position, which is correct.
- **Battles are already 60 fps in the original** (every frame changes, idle and attack animations,
  state 13): nothing to do there.
- Not delivered (no `codes.py xml`/export, no push): waiting for the player. Retroid checks needed:
  smoothness in towns/routes/bike, how often it falls back (Castelia), and the table/arm9 patches on
  melonDS (data + one arm9 word now, no overlay code is patched, so the icache is less of a concern).
- Not done: surf (no state: Nuvema's shore is fenced; try Route 1 north or another town), heavy-city
  budget (Castelia never gets the extra draw in DeSmuME).

- **Postgame save** (user, 2026-12-10): `roms/Pokemon Black.sav` (copy of ~/Downloads/"8. Postgame Pokemon -
  Black Version (USA, Europe) (NDSi Enhanced).sav", not in git). `notes/load_sav.py <out.dst>` boots it and
  continues: lands in the player's bedroom. Party: Stoutland 65, Reshiram 50, Pidove 10 (**Fly**), Herdier 17
  (**Surf, Strength**), Snivy 9 (**Cut**), Blitzle 10. Menu: X, then tap Pokemon at bottom-screen (64,48);
  party slots at (60,40) (190,40) (60,85) (190,85) (60,130) (190,130) (`notes/drive.py touch:x,y`, bottom
  screen coordinates). Use it for heavy scenes (Castelia), bike, surf, battles.

## States (clean savestates, saved with cheats OFF)
| State | What it is |
|---|---|
| 1 | Player's bedroom after the two starter battles, free control |
| 2 | Nuvema Town outside the house (winter), free control |
| 3 | Bedroom, next to the stairs (free control): RIGHT 16 frames then UP walks onto the stairs warp |
| 6 | Battle vs Bianca at "What will Tepig do?" (trainer battle) |
| 10 | Castelia City by the Pokemon Center, night, free control (heavy scene; NPC in slot 10) |
| 11 | Route 1 at the edge of the tall grass (autumn), free control; player slot 5 (x 02252728, z 02252730) |
| 12 | Route 1 on the bicycle, on the path just below the grass; player slot 5 |
| 13 | Wild battle (Patrat, Route 1) at "What will Stoutland do?" |
States 1-6 made by `notes/drive.py` from a fresh boot (no save). Player is "AAAAAAA" with Tepig.
States 10-13 from the player's postgame save (`notes/load_sav.py`, player CYCLOPS), driven with
`notes/nav.py` (drive.py syntax). Route from the bedroom: UP:16 UP:16 RIGHT:48 UP:16 UP:16 RIGHT:32
(stairs), then two long postgame cutscenes (mom + Looker, then Cheren outside: ~200 A presses).
Outside the house: DOWN:16 B+RIGHT:64 B+UP:150 = Route 1. Bag = X, touch (64,95); key items pocket
= touch (12,180); Bicycle (185,71) then USE (190,133). Fly: party, Pidove, touch (185,108); on the
map Castelia is (130,130) (after one tap at (157,98) to recentre), then A.
Surf: not found from Nuvema's shore (fenced/cliff); no surf state yet. Use `notes/slots.py` to find the
player's map object slot in a new state.

## Engine
Main loop (Thumb) 0x02005166: runs every VBlank (`OS_WaitIrq(1,1)` 0x0208459C called at 0x020051A0),
so the game process system (0x020312B4) runs at 60 Hz. The **field proc** (ov021) is two-phase: the
dispatcher 0x02188B58 calls table[seq][parity] (table 0x021D36B8; seq at fieldmap+0xC4, parity byte
+0xC9 toggles when the function returns 0). seq 3 = running: 0x02188759 = logic (update), 0x02188911
= draw. So field logic and 3D drawing are 30 Hz each, on alternate frames. Fixed step.
DeSmuME budget (Nuvema): update ~40 lines, draw ~110-150 lines, of 263 per frame.
Positions fx32, 1 tile = 0x10000; walking = 0x2000 per step (8 steps per tile = 16 frames).
Arena (0x023FFDA0): MAIN 0x023B47F0-0x023E0000, unused (zero in every state and in battle).
`tools/rom.py` needed a fallback: ndspy can't parse this arm9 copy table (raw decompressed arm9 used).

## Memory map
| Address | What it is | How it was found |
|---|---|---|
| 0x02005166 | main loop (Thumb) | OS_WaitIrq caller |
| 0x0208459C / 0x020882D4 | OS_WaitIrq / OS_Halt | DTCM 0x02FE3FF8 write hook |
| 0x020312B4 | proc system main (from 0x020055F8) | backtrace |
| ov021 0x02188B58 | field dispatcher; `blx r2` at 0x02188B86 calls table[seq][parity] | dis |
| ov021 0x021D36B8 | field function table, 8 bytes per seq; seq 3 = 0x021D36D0 logic, 0x021D36D4 draw (hook) | dis, only ref at 0x02188BD4 |
| 0x020051A0 | main loop `blx OS_WaitIrq` (4 bytes, 4-aligned; hook), main loop work after the field = the frame's tail | dis |
| 0x0204F638 (ARM, arm9, compressed part) | render item position setter (r0 container, r1 index, r2 -> xyz). Called in the logic step by 0x0219F175 (player) / 0x0219F2A9 (NPCs) for the billboard actors (items 0x0227A410.. in state 2) | write hooks |
| ov021 0x021AC3F8 / 0x0204F638 | DRAW callback (node+0xC8) of field effect/attachment nodes (0xD4 bytes, pool [fieldmap+0x94]+0x20, vtable 0x021D909C: init, delete, UPDATE 0x021AC3A5, DRAW): copies the owner map object's position (+y 0x1000) into render item [*(c+8)+idx*0x1C]+4 (setter 0x0204F638). Pure copy, no animation. Reached from DRAW via 0x021890AC -> 0x02189810 -> 0x021ABFEC -> 0x021AC074 -> 0x021AC18C | explorer, exec hooks |
| ov021 0x02188759 / 0x02188911 | field logic / field draw | table 0x021D36B8 |
| fieldmap (r1 of dispatcher, 0x022757AC in states) | +0x38 MMDLSYS, +0xA4 G3D camera, +0xC4 seq, +0xC9 parity | probes |
| MMDLSYS | +4 u16 max (64), +0x18 MMDL buffer, MMDL size 0x100, +0 flags (bit0 used), +0x44/48/4C pos xyz | find_pos + ghidra 0216D88C |
| G3D camera | +0x20 eye xyz, +0x2C up, +0x38 target xyz (set once per logic step by FIELD_CAMERA ov021 0x0218E540) | write hooks |
| 0x0234EE7C (state 2) | camera-effect wrapper: re-reads/re-applies the G3D camera every phase (so interpolate the G3D camera, not its +0xCA0 copy) | ov021 0x0219470C |
| 0x02011FCC | field proc outer main (60 Hz): runs game events (0x020123D8...) only when byte +0x1C8 of [arg0+0x1C] was 0; 0x020129FC increments it, the draw's last call 0x020129F0 clears it -> events at 30 Hz | probe of the stairs warp |
| ov021 0x021903E0 | per-frame updater at fieldmap+0x28 (anims, tasks, camera wrapper apply): called from logic AND draw = once per frame | draw_side.py |
| 0x02048AD0 | GFL camera switching (loads a G3D camera into the 3D engine) | dis |
| ov021 0x02188BD8 | FieldMap_Close (seq = 4), called by the warp event at 0x0201452A | write hook on fm+0xC4 |
| ov010 0x02155160 | map objects (MMDL) code; ov021 0x02187F00 field; ov093 battle | notes/loaded.py |

## Code caves (free memory in use)
| Address | Purpose | Patched site |
|---|---|---|
| 0x023DE000-0x023DE7FF | ACT: 64 x 32 bytes, render items moved by the logic step (ptr, old xyz, saved xyz, written) | |
| 0x023DEC00-0x023DF3FF | field cave (`caves/field.s`, ~0x5F0 bytes): loopend first, then entry_logic/entry_draw, set_hook, patch | table 0x021D36D0/D4 (each conditioned on its own original value); arm9 0x020051A0 and 0x0204F638 patched by the cave |
| 0x023DF400-0x023DFC57 | field cave variables: PREV 400, CUR 800, CAM C00 (+30 flag), DT C40, saved fm+0x28 C44, event-gate ptr/value C48/C4C, DEND C50, TAIL C54, LOGN C58, LOGON C5C. Never written by codes | |

## To do
- [x] Find the frame limiter (two-phase field, see Engine)
- [x] Field cave assembled, in codes.txt, measured (walk, run, stairs, long event run, battle untouched)
- [ ] User check on the Retroid (smoothness, fallback rate in towns, icache), then `codes.py xml`
- [x] Bike, grass, Route 1 NPCs, Castelia (falls back to 30), battles (already 60 in the original)
- [ ] Surf state and check
- [ ] Castelia budget (cheaper draw?) once the Retroid says whether it falls back there too

## Lessons for this game
1. The main loop is already 60 Hz; the 30 fps is the field's own logic/draw alternation. Look at proc
   dispatchers with a parity byte, not at the VBlank wait.
2. Drawing the same state twice changes nothing on screen and nothing advances twice in the draw: the
   draw is side-effect free enough to call on the logic frame (`notes/smooth.py --patch`).
3. Interpolating map objects alone does not move the camera: interpolate the G3D camera eye/target.
4. `notes/draw_inputs.py` (words changed by the logic step and then read by the draw) finds what to
   interpolate in one run. Don't name a notes script `dis.py` (shadows the stdlib module).
5. The extra draw must be invisible to everything but the screen. Find side effects with
   `notes/draw_side.py` (RAM + I/O words changed by the extra draw and by the next normal draw) and
   with `notes/steptimes.py` (frame of each logic step + object positions, original vs patch): a warp
   that starts early means something gated per draw (here: the event-gate byte).
6. Probes that hook cave addresses read them from codes.txt with `notes/cave.py` (DRAW_BLX, LOGIC_BLX,
   EXTRA_BLX); `notes/build.py` also rewrites the table and main-loop hook words. Avoid ";" in cave
   comments (asm.py splits on it).
7. DeSmuME's frame boundary falls in the middle of the extra draw: per-frame RAM reads after
   `emu.step` can show the interpolated midpoint. Compare logic-step values, not end-of-frame values.
8. Never hook by replacing a short instruction with a longer one at a call site the game can be inside
   (2-byte `blx r2` -> 4-byte `blx imm`): if the code is first written during that call the return
   address is mid-instruction. Hook through data (function tables) or same-length instructions.
   Test patches from states saved mid-frame (any state from the postgame save showed it at once).
9. The extra draw must leave room for the rest of the frame, which varies by scene (bike map streaming
   ~60 lines). Measure the tail at the VBlank wait rather than using a fixed margin.
10. Not every per-draw write is a side effect: check what it is (0x0227D3xx = attached-object positions
   re-synced from the interpolated map object at each draw: correct as is).
11. Pokemon Black battles already run at 60 in the original; only the field alternates logic/draw.
12. The bench states inside a battle cannot show overlay-swap bugs: test the transition (field -> battle)
    with the delivered codes. Condition a write on the word being written (its original value), not on
    other words of the same overlay: another overlay can be half loaded.
13. Interpolate what the draw reads, not what the logic owns: map object positions are copied into
    render items during the logic step. Measure the player's screen position per frame (a sprite that
    moves 1 px every other frame relative to the original = ghost image on a fast screen).
14. Patch arm9 code from the cave (field running = arm9 decompressed), only while the word is the
    original, and do the cache maintenance (mcr c7,c10,1 / c7,c10,4 / c7,c5,1).
15. A cave routine called before others must not clobber their inputs (patch clobbered r1 = fieldmap
    and silently disabled all interpolation).
