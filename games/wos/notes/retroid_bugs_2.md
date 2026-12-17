# Second round of Retroid reports (2026-12-16)

Four bugs reported by the player with melonDS savestates saved WITH the 60 fps cheats on.

## Bench states made from the melonDS states
melonDS `.mlN` savestates do not load in DeSmuME. `notes/melon_import.py` converts them:
it loads `states/nav.dst` (any clean in-game state works, even from another level), and at the first main-loop limiter call copies the
melonDS main RAM (below 0x023E0000) and DTCM over it, restores every address written by
`codes.txt` to the clean value (so the result is a cheats-off state), clears an in-flight geometry
DMA (0x0214C27C, 0x027E0AD0) and replaces the ARM9 "sound command reply" read (0x02101244) with
"ARM7 already finished everything": the ARM7 sound driver does not survive the transplant and the
ARM9 would block forever on the first sound. The bench runs without sound; game logic is intact
(G advances 15 steps per 30 frames at 30 fps).

    .venv/bin/python games/wos/notes/melon_import.py <file.mlN> games/wos/states/nav.dst games/wos/states/<name>.dst --clean games/wos/codes.txt

| State | From | Hero | What |
|---|---|---|---|
| `symwall.dst` | ml1 | `0x022A4D58` (x +0x148, y +0x14C, vx +0x18, vy +0x1C) | against the symbiote wall |
| `yoyo.dst` | ml2 | `0x022A4D58` | hanging point for the yoyo |
| `crate.dst` | ml3 | `0x022A1210` (black suit level; +0x148 is NOT x here) | in front of a crate (X picks up / throws) |
| `symfloor.dst` | ml1 of 2026-12-17 | `0x022A20D0` | symbiote floor (round 6) |
| `enemyjump.dst` | ml4 | `0x022A1210` (enemy `0x022AE684`) | an enemy chasing the hero; it jumps too high |

Caveats: frame 0 of a converted state still shows the base state's VRAM (one frame), the bottom
screen has garbage tiles, and the first step's dynamic values (speeds, timers) were produced by
the 60 fps patch: step counters hold values counted at 60 (the yoyo hang counter was 93; `yoyo.dst`
has it reset to 0). Start inputs a few steps in.

## Bug 1, symbiote wall climb: FIXED
Test `tests/symwall_jumps.json` (RIGHT held, B held 9 steps every 12). Max height over 300 steps:
original 553 000, old codes 1 032 000 (climbs to the top), new codes 562 000.
Cause: max air speed T+0x3C (`0x02134230`, 6144 originally) was halved twice. Fix 3.4 had set
the table to 6144 and applied `asr #1` in its readers (compares `020C9BE8`/`020C9C44`, entry cave
`023706A0`); the ramp halves it again through CT when it is a target. Later the back-jump fix set
the table to 3072, so every one of those readers got 1536. The real culprit of the back jump was
the only reader that used it raw: `020BF9E8` (back jump entry vx). Now: table back to 0x1800,
`020BF9E8` -> `bl 02370740` (cave: `ldr r0,[r1,#0x3c]; asr #1; bx lr`).
Also the two air-control ramp steps T+0x4C (`02134240`, 409) and T+0x98 (`0213428C`, 614) were
only halved by CA (÷2): now 205 and 307 in the table, so with CA they are ÷4. With both changes the
vx per step of the wall jump matches the original exactly (409/4 and 614/4 per step).

## Bug 2, yoyo: FIXED
Test `tests/yoyo.json` (`yoyo.dst` with the hang counter 0x022A6140 reset to 0, since the
saved 93 was counted at 60 fps; B held, RIGHT from step 110). Hero x, movement state and camera
offset match (max 9 %).
- Movement state of the web moves: `0x022A613C` (movement component `0x022A60B8` + 0x84), step
  counter +0x88 (`0x022A6140`). The state machine (0x020CDA90-0x020CF658, missed by Ghidra) has
  six step timers on that counter, all doubled: `020CE6B0` 100 -> 200 (hang before the yoyo,
  state 4 -> 1), `020CF110` 5 -> 10 (state 8 -> 0, start of the swing), `020CE2A8` and
  `020CE82C` 25 -> 50, `020CEC8C` 20 -> 40, `020CEF5C` 45 -> 90.
- State 1 -> 8 needs hero speed (max + 3/8 min of hero+0x18/+0x1C, 0x020D4398) >= T+0x19C
  (`02134390`, 3072). Hero speeds are halved, so the threshold is now 0x600. Its three readers
  (0x020CDD28, 0x020CE20C, 0x020CE5E4) all compare the same hero speed.
- Camera controller `0x0207D4BC` (called from `0x0207C6C8`, camera object `0x022B2570`: value
  +0x128, velocity +0xD8, target +0x90 = hero+0x50, accel A +0x9C, gain B +0xA0): per step
  v += ±A, capped at d·B, plus v += d·min(A,B)/0x5000, value += v. Nothing was scaled.
  Caves: `0207D534` -> `02370780` (A ÷4, dithered with G so A=2 still averages 0.5),
  `0207D544` -> `02370760` (B ÷2), `0207D5D4` -> `02370770` (spring constant ÷4).

## Bug 3, crate: FIXED
Test `tests/crate_throw.json` (X at step 3 picks up, X at step 20 throws). Crate `0x022A8458`:
x +0x58, y +0x5C, vx +0x174, vy +0x178, parameter row pointer +0x108 (`0x02139798`, shared by
thrown props). Pickup, wind-up, flight and landing match; the release is half a step early.
- Flight: gravity row+0x24 (`021397BC`) 922 -> 230, drag row+0x2C (`021397C4`) 123 -> 31,
  launch velocity halved: `0206FCEC` -> cave `02370800` (vx, vy ÷2 after 0x0206FC24-0x0206FCE8).
- Pickup: 10-step interpolation, countdown crate+0x20C set at `0206E5C0` (10 -> 20) and divisor
  D at `0206F16C` (0xA000 -> 0x14000) and `0206F14C` (0x14000 -> 0x28000, the 0x200 case).
- Throw wind-up: hero carry/throw component `0x022A3D14`, substate counter +8 incremented every
  step by the generic state machine (0x02077790, not touched). The throw function (0x020C6C58)
  reads it at `020C6E4C` (switch over cases 0-5) -> cave `02370820` (counter/2 on even counts,
  100 = default case on odd counts, so each case runs once), and at `020C6C88`/`020C6CD4`
  (compares with 3 and 5) -> cave `02370840` (counter/2).

## Bug 4, enemy jumps too high: FIXED
Test `tests/enemy_jump.json` (idle hero; enemy `0x022AE684`, vtable 0x021301D0, x +0xE0,
y +0xE4, vx +0x18, vy +0x1C). The enemy chases, jumps at the same step and lands on the same
ledge (y 82045); old codes: it went to y 123000 (ceiling).
- Jump impulse: FUN_02098268 reads [this+0x48]+0x24 (0x3800) at `02098314` -> cave `023707B0`
  (÷2). Gravity was already right (230).
- AI countdown: brain object (vtable 0x0213299C, +8 = enemy) countdown +0x7C, set to 10 or 90,
  decremented at `02090B30` (subgt), `0209201C`, `02092134` -> cave `023707C0` (decrement,
  then add back 1 on odd G: it only counts on even steps). Without it the enemy stopped chasing
  and jumped 5 steps early and missed the ledge.

## Round 2 (second Retroid check of 16ff08e)
The player reported a camera regression, the yoyo impulse and the symbiote wall again.

### Intro camera zoomed in (regression): FIXED
State `states/intro.dst` (cold boot from `title.dst` through the opening comic, made by script,
cheats off), test `tests/intro_web.json` (camera object `0x022B25B4`, value +0x128 = `0x022B26DC`).
In this scene the controller `0x0207D4BC` gets A=8, B=32, so the spring term
d*FX_Div(min(A,B), 0x5000) uses a constant of 1. The cave at `0207D5D4` divided that constant by
4 and truncated it to 0: the camera barely moved and stayed close to Spider-Man. Now the
constant is left alone and the product is divided instead: `0207D5D4` restored (`EB01F499`),
`0207D5FC` -> cave `02370770` (`asr r1,r1,#2; adds r1,r2,r1; bx lr`, flags kept for the `bpl`
after it). The yoyo camera test still passes (9.2 %).

### Intro scene ran ahead: camera track nodes (partly FIXED)
The scripted camera of the intro is a path object (class at 0x02075718, here `0x022B2808`) whose
node duration +0x1C (steps, from the node data) is decremented at `02075A8C`. It ran at double
speed, so every camera event came about 2x early. `02075A8C` -> `bl 023707C0` (the enemy AI
cave: decrement only on even G). `intro_web.json`: 45 % -> 1.8 %. The camera and the hero now
match the original by step.
NOT fixed: the three shadows (symbiotes) that cross the screen still move about 2x fast. They are
not path objects of this class (0x022A8E94/0x022A97F4/0x022AA154 are, but they are static). They
appear about step 184 of `intro.dst` (original).

### Yoyo, first impulse: not reproduced
`tests/yoyo_descend.json` (hold B to hang, a short DOWN to drop along the web, then RIGHT) and
`tests/yoyo.json` match the original per step (x 3.7 %, y a half-step offset at the drop), and
the hang/yoyo screenshots are identical. `yoyo.dst` starts already hanging, so the start of the
yoyo itself is not covered: a melonDS state saved just before the yoyo starts is needed.

### Symbiote wall still too high: FIXED
The sweep of jump rhythms (RIGHT held, B held H steps every P) found it: with long holds (P=16,
H=12) the patch reached y 981000 against 540000. Two table values of the wall-jump code were not
scaled:
- The jump off a wall sets vy at `0x020C04A8` from T+0x8C (0x3999, already 0x1CCD) or, for the
  second jump of a chain (`0x02060434` returns 0), from **T+0x78** (`0213426C`, 0x2000): now
  0x1000. Only reader.
- Wall-jump apex window (`0x020BFBD4` and its twin `0x020BFD6C`, states 0xF/0x12): if
  T+0x28 <= vy <= T+0x34 then vy = T+0x74. T+0x28 was halved (0x1600) but **T+0x34**
  (`02134228`, 0x3000) and **T+0x74** (`02134268`, 0xC00) were not, so a fresh wall jump fell in
  the window at once and got 0xC00 per step (2x the original). Now 0x1800 and 0x600.
Max height over 240 steps, original / patch: P16 H12 540/552, P6 H3 540/526, P8 H4 472/474,
P12 H9 553/562, P20 H15 556/559, P24 H20 559/562, P10 H7 540/544, P32 H28 540/553 (thousands).
New test `tests/symwall_long.json` (P16 H12). With the old values the 8/4 rhythm even reached a
collectible on a ledge that the original never reaches.

## Round 3 (states of the player, check of 2653007)
States `ceiling.dst` (ml1: on the ceiling before the yoyo, hang counter reset to 0),
`yoyodone.dst` (ml2: yoyo already done; it starts falling in both versions, nothing to compare)
and `wallrun.dst` (ml3: in front of a wall), converted with `melon_import.py --clean`.

### Yoyo from the ceiling: FIXED
Test `tests/yoyo_ceiling.json` (B held from step 5, DOWN 15 steps to lower on the web, RIGHT).
- Yoyo drop: the rope grows by `0x0205FD28` (timeline step already 0x800) while the web state
  counter is <= 5 (`020C1614 cmp #5`). Now 11: the drop reaches the same height (180499).
- First swing impulse: `0x020C0C3C` sets vx = T+0xD4 << 1 (`021342C8`, 0x1000, only reader).
  Now 0x800: the first step is 3933 per patch step (original 8059 per step); before it was
  double and threw Spider-Man back onto the ceiling. Later swings have ~5 % more amplitude and
  drift 2-4 steps in phase (tolerance 0.25 over the first swing).

### Web zip and wall run: FIXED (small timing offsets left)
Tests `tests/wallrun.json` (short jump, hold LEFT+UP+A: web zip to the wall, run up it, climb
over the edge) and `tests/webzip_up.json` (short jump, hold UP+A: web zip to the ceiling).
Hero action state = component `0x022A60B8` +0x14 (`0x022A60CC`), its step counter +8.
States: 15 jump, 30 shoot web, 31 zip, 10 wall run, 8 wall crawl, 7 climb over the edge.
- Zip speed: T+0x64 (`02134258`, 0x5000, rotated to the web direction at `0x020C1DA4`) -> 0x2800.
- Web target search (state 30): done when the counter passes `020C7524 cmp #2` -> 7 (round 4, see below), and state 30
  gives up after `020B7B68 cmp #4` -> 9 (both together, or the search never runs). Bit 0 of
  component+0x64 = target found.
- Wall run start: vy = |zip speed|/2 clamped to [T+0x18, T+0xC] (`0x020BF1D8`): `0213420C`
  0x2666 -> 0x1333, `02134200` 0x3000 -> 0x1800 (only readers).
- Wall run gravity: per-state gravity switch `0x020B1F40` (vtable+0x64 of the physics object);
  case `0x020B2024` reads T+0x278 (`0213446C`, 0x199) -> 0x66 (acceleration /4).
- Wall run duration: handler `0x020BAEF8` ends it when the counter passes 4: `020BAF04`,
  `020BAF38`, `020BAF50`, `020BAFC8` cmp #4 -> #9.
Round 3 left a few offsets: the zip started ~1 step early, the wall run ended below the edge and
crawled, and the climb over the edge ran 2x fast. All fixed in round 4.

## Round 4 (wall run follow-up)
- **Climb over the edge 2x fast.** Not velocity: the hero position gets an offset (render object
  `[hero+0x30]` = `0x022A4E5C`, +0x2E0/+0x2E4) that `0x02071338` moves towards a target by
  (target - offset) / n each step, with n = signed byte +0x2F0 counting down. n is set by the
  generic "smooth position over n steps" routine `0x02073098` (5th argument, read as
  `ldrsb [sp,#0x68]` at `0x0207325C` and `0x02073278`). Hero callers: `0x020BF240` (snap onto the
  wall when the run starts), `0x020BE524` (climb over the edge), `0x020BE978` (yoyo), all n = 4.
  Caves `02370860` / `02370870` return n*2 in both places: n is doubled for every caller.
- **Wall run ended too early and crawled.** The run handler `0x020BACA8` (state 10) ends the run
  with state 8 (crawl) when hero vy < T+0x20 (`02134214`, 0x1800, compare at `0x020BB118`). vy is
  halved, so the threshold was hit at half the speed: now 0xC00 (only reader seen).
- **Zip one step early.** In the original the target search (step 9), the transition handler
  (step 10) and the state change (step 11) each cost one step; in the patch each costs half.
  The search now waits one extra full step (`020C7524 cmp #7`): the vertical zip matches the
  original step by step (snap to the ceiling at step 20 in both) and the wall run is 0.5 step late.
  Side effect: if the first search misses, the patch retries for 1 step before the state-30 timeout
  (`020B7B68 cmp #9`) instead of 2.
Tests: `webzip_up` 7.6 % (default tolerance again), `wallrun` 13.5 % / 10.6 %.

## Round 5: dodge (R) at double speed: FIXED
The dodge is action state 53 (0x35), handler `0x020B5774`. It stays in the state while the counter
+8 is <= 8 (`020B5A48 cmp r1,#8`) and allows cancelling once it passes 8 (`020B5958 cmp r0,#8`).
Both -> 17: the dodge lasts 9 steps (steps 4-12) as in the original; before, 4.5. Test
`tests/dodge.json` (count `dodge_steps`: original 9, patch 18). L did nothing in the tutorial state.

## Round 6: symbiote floor (run, slide, jump): FIXED
State `symfloor.dst` (ml1 of 2026-12-17: the whole floor is symbiote; hero `0x022A20D0`, x
`0x022A2218`, y `0x022A221C`, vx `0x022A20E8`, vy `0x022A20EC`, action state `0x022A3444`).
melonDS saved it while the OS idle thread ran (`0x020FFA28`, stack in main RAM): the plain
transplant crashed at the next thread switch. `melon_import.py` now detects a stack outside DTCM
and resumes with the melonDS ARM9 registers.
- Running: on slippery surfaces (`0x0206074C` true) the ramp step is multiplied by T+0x2C
  (`02134220`, 0x800 = x0.5, at `0x020C9B10`) before cave CA halves it. The table had it halved to
  0x400 as if it were a speed: acceleration and braking were /8 instead of /4 (Spider-Man took
  twice as long to speed up and slid twice as far). Back to 0x800 (only reader).
- Jump from the floor: impulse, gravity and arc already matched (peak +3.5 %).
Tests `tests/symfloor_run.json` (1.2 %) and `tests/symfloor_jump.json` (x 1.8 %, y 10.2 %).

## Helper scripts (games/wos/notes/)
- `melon_import.py`: melonDS state -> clean DeSmuME bench state (see above).
- `fastvals.py` + `fastcmp.py`: record a RAM range every game step in both versions and list the
  words that evolve faster with the patch (patch step 2k vs original step k). This found the
  camera and the yoyo state in one run.
- `trace.py <test> <original|patch> <N> addr[:type]...`: values per original step.
- `who.py <test> <addr> <original|patch> [N]`: writers of an address (PC, LR, r0-r7).
- `reads.py <state> 0 "<[(frames, keys)...]>" addr...`: readers of an address (PC, LR).
- `grid.py <test> <out.png> s1,s2,...`: screenshots, original (top row) vs patch (bottom row).
