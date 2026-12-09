# Spider-Man 3 at 60 fps

Internal ROM name `SPIDERMAN3DS`, game ID `AQ3E C38FB991`. Codes in `codes.txt`, tests in `tests/`.

## Current status
- **Fixed step** (confirmed): with the limiter off Spider-Man advances the same 460/step running, so the
  game runs at double speed. Physics must be rescaled as in WoS.
- Temporary ungated limiter code in `codes.txt` (`22134C74 00000000`). Baseline test `tests/run_right.json`
  fails as expected: patch 58.8 steps/s, x +108 %.
- Global step counter 0x02133CB8; player X 0x02134730 (= 0x0225B570).
- Next: find where the 460 run speed comes from (physics table or code constants), then jump/gravity.

## States (clean savestates, saved with cheats OFF)
| State | What it is |
|---|---|
| 1 | Tutorial start, standing on the street, control free. Up+Right = web-swing, Right = run |
| 2 | Tutorial, first thug next to Spider-Man (combat lesson text on screen) |
| 3 | Mid web-swing to the right (state 1 + Up 8f, Right from f10, saved at f32) |

## Engine
Fixed step: one game step per sync call, same per-step distance whatever the VBlank interval.
NitroSDK threads; idle halt at 0x020094FC. `OS_WaitVBlankIntr` = 0x020092E4, called from the sync
function 0x02048A38 (callsite 0x02048A80). After the VBlank wait, if enable (+0x10) is set it spins
`while (vcount < target)` (0x02048AB0-0x02048AB8) then sets `target = vcount + interval` (0x02048AC4-ACC).
Setter 0x02048B6C(r0): r0==1 clears +8/+0xC/+0x10 (limiter off); otherwise interval=r0, enable=1.
Setter callers: 0x02052D58 (r0=2), 0x02053FD4 (r0=2), 0x020567B0 (r0=1), 0x02056AD4 (r0=1).
Other callers of 0x02048A38 (main-loop candidates, unchecked): 0x0204422C, 0x02048508, 0x0204DF58,
0x020448D8, 0x02056648. Fixed vs variable step: unknown, no dt from the VBlank counter seen.

## Memory map
| Address | What it is | How it was found |
|---|---|---|
| 0x02134C64 | limiter block base (BSS, just past arm9.bin) | static + boot hooks |
| 0x02134C68 | VBlank counter, ++ at 0x0204899C | boot hook, 1191 at frame 1199 |
| 0x02134C6C | next allowed frame (target) | static |
| 0x02134C70 | interval in VBlanks | static |
| 0x02134C74 | limiter enable (byte), 0 during boot, 1 in gameplay | boot hook, gameplay states |
| 0x02133CB8 | global step counter (+1 per game step, BSS) | RAM diff: +10/20 frames at 30, +20 with limiter off |
| 0x02134730 | player X (s32), also at 0x0225B570 (heap object). Running = 460/step | RAM diff while holding Right, state 1 |
| 0x01FF80CC | main loop callsite of sync 0x02048A38 (ITCM, lr=0x01FF80D0) | on_exec in states 1-3 |

## Code caves (free memory in use)
| Address | Purpose | Patched site |
|---|---|---|

## To do
- [x] Find the frame limiter (static; confirm in gameplay)
- [x] Clean states (1-3)
- [x] Confirm 30 fps in gameplay
- [x] Fixed or variable step? Fixed.
- [ ] Run speed source (460/step)
- [ ] Which setter call (0x02052D58 or 0x02053FD4) enables it in gameplay; global step counter
- [x] Player X and step counter
- [ ] Web-swing test. User note: if Spider-Man is not high enough when swinging, he drops back to the
  ground without finishing the swing animation. A height threshold or timer like this must give the same
  result at 60 (swing from ground, swing after a jump; compare where it ends and whether it completes).

## Lessons for this game
<!-- Numbered. What was hard to find and must not be repeated. -->
1. The tutorial waits for touch actions (double-tap to web, swipes to attack); `Emu` has no touch helper,
   use `e.e.input.touch_set_pos(x, y)` / `touch_release()` (see `notes/strip.py`).
2. Only one `Emu` per Python process: creating a second one ends the process without an error.
   Reuse it with `load_state`.
