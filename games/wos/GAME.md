# Spider-Man: Web of Shadows (USA) at 60 fps

Game ID `CS5E 87DEB62E`. Full technical write-up from the Windows work (engine, memory map, caves,
12 lessons): `notes/windows_history.md`. This file only keeps the status and what is new since the
Mac workshop.

## Current status
- Delivered and played on the Retroid (153 codes, 9 parts). Open items in section 6 of
  `notes/windows_history.md`.
- 2026-12-09: migrated to the workshop as the example game. `codes.txt` = the old `codigos_finales.txt`.
  The rebuilt XML has the same 153 codes as the one on the Retroid.
- 2026-12-16: four Retroid reports fixed and measured on the bench (226 codes, 13 parts), pending
  the player's check on the Retroid: symbiote wall climb with repeated held jumps, yoyo + direction
  too fast, crate pickup/throw too fast, enemy jump too high. Details, addresses and tests:
  `notes/retroid_bugs_2.md`.
- 2026-12-16 (round 2, 230 codes, 13 parts): the player's check of 16ff08e found the intro camera
  zoomed in (regression of the camera spring cave) and the symbiote wall still too high. Both
  fixed (camera spring divided after the product, intro camera track nodes counted on even steps,
  wall-jump table values T+0x34/T+0x74/T+0x78 halved). Open: the shadows of the intro still move
  2x fast; the yoyo "first impulse" was not reproduced (needs a state saved before the yoyo).
  Pending the player's check on the Retroid.
- 2026-12-16 (round 3, 242 codes, 14 parts): new player states. Yoyo from the ceiling (rope drop timer, first
  swing impulse T+0xD4) and the web zip / wall run (zip speed T+0x64, web target timers, wall run
  start clamp T+0xC/T+0x18, wall run gravity T+0x278, wall run duration) fixed. Left: the climb over
  the edge still runs 2x fast, zip starts ~1 step early. Details: `notes/retroid_bugs_2.md`.
- 2026-12-16 (round 4, 251 codes): wall run follow-up. Climb over the edge (generic lerp routine
  `0x02073098`, n steps doubled by caves), wall run end threshold T+0x20, zip start one step later.
  The web zip and the wall run now match the original within half a step. Pending Retroid check.
- 2026-12-17 (round 5, 253 codes, 15 parts): dodge (R, action state 53) ran 2x: its two counter limits
  (`020B5958`, `020B5A48`, cmp #8) -> 17.
- 2026-12-17 (round 6): symbiote floor. The slippery-surface ramp multiplier T+0x2C (`02134220`) had
  been halved like a speed: back to 0x800. Jump already matched. `melon_import.py` handles states
  saved in the OS idle thread.

## States
| State | What it is |
|---|---|
| `title.dst` | title screen (made by script) |
| `nav.dst` | start of the tutorial ("Press + to move"), full health (made by script) |
| `ceiling.dst`, `yoyodone.dst`, `wallrun.dst` | the player's melonDS states 1-3 of round 3 (on the ceiling before the yoyo, yoyo done, in front of a wall) |
| `symfloor.dst` | the player's melonDS state of round 6 (whole floor is symbiote; hero `0x022A20D0`) |
| `intro.dst` | right after the opening comic, Spider-Man about to drop on his web (made by script from `title.dst`) |
| `yoyo_ground.dst` | `yoyo.dst` after dropping to the ground (made by script) |
| `symwall.dst`, `yoyo.dst`, `crate.dst`, `enemyjump.dst` | the player's melonDS states 1-4 of 2026-12-16 converted with `notes/melon_import.py` (cheats-off RAM, no sound). See `notes/retroid_bugs_2.md` |

States 1, 2, 7, 9 and 10 from the history were DeSmuME-on-Windows states and are not here.

## New findings (Mac workshop, DeSmuME 0.9.12)
| Address | What it is | How it was found |
|---|---|---|
| `0x022A4D58` | hero object in `nav.dst` (vtable `0x0212E3F0`) | searched RAM for the vtable |
| hero+`0x148` | x (4.12 fixed point) | diffed the object before and after walking |
| hero+`0x18` | vx per step (6144 original, 3072 with patch) | same |
| `0x02134230` (T+0x3C) | max air speed, back to 0x1800: all readers halve it except `020BF9E8`, now a cave | read hook |
| `0x022A613C` / `0x022A6140` | web-move state (component+0x84) / its step counter (+0x88) | watchpoint |
| `0x0207D4BC` | camera "approach target" controller (object `0x022B2570`) | fastvals.py |
| `0x02139798` | thrown-prop parameter row (gravity +0x24, drag +0x2C) | watchpoint |
| enemy brain +0x7C | AI countdown, now counts on even steps (cave `023707C0`) | watchpoint |
| T+`0x28`/`0x34`/`0x74` | wall-jump apex window: if T+0x28 <= vy <= T+0x34 then vy = T+0x74 (`020BFBD4`, `020BFD6C`); all three must be halved | sweep of jump rhythms + watchpoint |
| T+`0x78` (`0213426C`) | vy of the second chained wall jump (first one: T+0x8C) | watchpoint on vy |
| `0x022A60CC` / `0x022A60C0` | hero action state (15 jump, 30 shoot web, 31 zip, 10 wall run, 8 wall crawl, 7 climb over, 53 dodge) / its step counter | watchpoint |
| `0x02073098` | generic "move position smoothly over n steps" (n = 5th arg, byte render+0x2F0, stepped by `0x02071338`); caves double n for every caller | climb over the edge |
| `0x020B1F40` | per-state gravity switch (vtable+0x64 of the hero physics object); wall run uses T+0x278 | integrator `0x0207069C` |
| path object (class `0x02075718`) | scripted camera track; node duration +0x1C decremented at `02075A8C` (now on even steps) | counter search |
| `0x02370740`-`0x0237084B` | new caves (see `notes/retroid_bugs_2.md`) | |

- On DeSmuME 0.9.12 (Mac) the patched tutorial runs at **~43 steps/s, not 60**. The player confirms the
  Retroid reaches 60, so it is a limit of the Mac emulator. **Per game step the physics are correct**:
  `tests/walk_tutorial.json` with `"axis": "steps"` gives a 3.6 % difference in x.

- **melonDS savestates** (`<ROM>.mlN` next to the ROM on the Retroid) can be turned into bench states:
  `notes/melon_import.py` (RAM transplant onto a clean DeSmuME state + fixes, see `notes/retroid_bugs_2.md`).

## Lessons (Mac workshop)
1. **Halving twice through two readers.** T+0x3C (max air speed) is read raw by one site and
   through `asr #1` or CT by the others. Fixing the raw reader by halving the table halved all the
   others twice (symbiote wall climb). Before changing a table value, list ALL its readers with a
   read hook (`emu.mem.register_read`) and scale at the odd reader.
2. **CA only halves.** A ramp step that is not halved in the table ends up ÷2, not ÷4: check every
   step pointer the ramp 0x020C9AD0 receives (T+0x4C and T+0x98 were missing).
3. **Step counters hide in state machines.** A `ldrb [rX,#off]; add; strb; cmp #N` pattern is a
   timer in steps: grep the whole state machine for the same offset and double every N at once.
4. **Search instead of guessing.** `notes/fastvals.py` + `fastcmp.py` record a RAM range per step in
   both versions and list what runs faster with the patch; then `who.py` finds the writer.
5. **Bench states saved at 60 fps carry counters counted at 60.** Reset them (or start fresh)
   before comparing timings.

6. **Divide the product, not the constant.** A small multiplier (FX_Div result 1) divided by 4
   becomes 0. Scale after the multiplication, where the precision still exists.
7. **Sweep the input rhythm.** One input pattern hid the wall bug; a sweep of held-jump rhythms
   (`P`, `H`) showed 981000 vs 540000 at once. Measure max height per rhythm, not one trace.
8. **A value window needs all its edges scaled.** "if lo <= v <= hi then v = c": halving lo only
   moves every fresh value into the window.

9. **State handlers hide step limits.** Action-state transition handlers (table walked by
   `0x020B4A7C`) compare the state counter +8 with small constants (`cmp #4`); find the handler
   that returns the new state by hooking the return of the handler call (`0x020B4AC4`).

10. **Not every move is velocity.** Scripted moves (climb over the edge, snap to a wall) add a
    per-step offset to the render position; watch the position components summed at `0x020743A4`
    to see which one moves, then watch that field.

11. **Not every table value is a speed.** T+0x2C is a dimensionless multiplier (x0.5 on slippery
    floors): halving it made the floor ramp /8. Check how a table value is used (multiply + `lsr #12`)
    before scaling it.

## To do
- See section 6 of `notes/windows_history.md`.
