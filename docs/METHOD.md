# Method: making a DS game run at 60 fps with AR codes

Distilled from Spider-Man: Web of Shadows (`games/wos/`). Read it all before starting a new game.

## 0. Big picture
Almost every "30 fps" DS game waits **2 VBlanks per game step**. Changing that to 1 makes the game
run at 60 but **at double speed**, because logic advances a fixed amount per step. The real work is
rescaling everything that depends on the step:

| Kind of value | At 60 fps | Why |
|---|---|---|
| Speed (distance per step) | ÷2 | each step lasts half as long |
| Acceleration / gravity (speed per step) | ÷4 | half as long, and speeds are already halved |
| Counters and timers (in steps) | ×2, or count down only on even steps | must last the same real time |
| Instant impulses (jump, knockback) | ÷2 | they are speeds |
| Animation clock steps | ÷2 | |
| Things already in real time | unchanged | |

Timers **do not rescale themselves**. Almost all leftover bugs at the end are of this kind.

If the game uses a **variable step** (delta time), touching the limiter is enough. Check this first:
it saves everything else.

## 1. Find the limiter
1. `rom.py info` for the memory map and overlays.
2. Look for the VBlank wait: usually a loop calling `OS_WaitVBlankIntr`/`SVC 0x05` (or `swi 0x50000`
   in Thumb) and comparing a counter with 1 or 2. In WoS it was `cmp r0,#2` at `0x020067BC`/`0x020067CC`.
3. Hook candidates with `on_exec` and run `test.py --only original` with `count`: the limiter runs
   30 times per second in the original.
4. Find a **global step counter** (G). It gives real fps (steps per 60 frames) and a parity source
   for timers.

## 2. Gated limiter
Not everything should run at 60. Menus, comics, pause or minigames with their own timing break.
WoS solution: a cave checks whether G advances in the main loop. If it does, 1 VBlank (60 fps). If it
has been stalled for 3 iterations, 2 VBlanks (original 30 fps).

## 3. Physics table
Many games keep a table of constants, sometimes **filled at runtime** (in WoS it was zero in
`arm9.bin`), which is why the codes rewrite it every frame. Classify each entry as speed, acceleration
or time before touching it. Measure to tell: per-step speed at 30 must be twice the one at 60.

Some constants are read **directly from code** (literal pools, `mov rX,#imm`): `rom.py find`.

## 4. Code caves
- Free memory: find a zeroed area that never changes during play, e.g. past the end of used RAM
  (WoS: `0x02370400`-`0x023706FF`). Confirm with `on_write` during a long session.
  Check it against the NitroSDK arena table at `0x023FFDA0` (9 lo pointers, then 9 hi): stay inside the
  unallocated top of `MAIN` (ARM9) and never in `MAIN_SUBPRIV` (ARM7, around 0x023F9000-0x023FF000). That
  area can be zero in DeSmuME and still be used by melonDS's ARM7 (Platinum: white screen at boot).
- If the emulator may boot through the DS firmware with cheats on, wrap each part in a guard condition
  (`game.json` "guard", see `tools/codes.py`).
- Pattern: replace one instruction with `bl cave`. The cave runs the original instruction plus the
  adjustment and returns with `bx lr`. If the original instruction uses `lr`, save it.
- Generate codes with `asm.py asm`. Never encode instructions by hand.
- When applying live, all codes go in the same frame. For one-off pokes: caves first, then the
  table, then code patches, or the game jumps into an empty cave.

## 5. Always measure, never assume
- Pass criterion: **same trajectory in real time** for original at 30 and patch at 60 (`test.py`).
- On this Mac DeSmuME may not reach 60 where the Retroid does. To validate physics use
  `"axis": "steps"` with `"counter"` and `"inputs_in_steps"`: it compares original step k with patched
  step 2k and does not depend on the emulator. Axis "time" is for checking felt speed.
- Up to ~15 % difference is input discretization. More than that is a bug.
- **Clean** states: saved with cheats off. A state saved with cheats already carries patches in RAM.
- Taps shorter than ~5 frames may not register. Key order matters.

## 5b. When the DS can't reach 60
The DS screen runs at 60 Hz: only 60 (1 VBlank per step), 30 (2) or 20 (3) fit. "40 fps" means
alternating 1 and 2; 90 or 120 do not exist on DS. If a scene is heavy and the patch hard-codes
"1 VBlank and physics ÷2", the game runs **slow**.

Recommended design for new games, **variable step**: the limiter counts how many VBlanks really
passed since the previous step (dt = 1, 2 or 3) and physics scale by dt instead of a fixed ÷2. If
there is time it runs at 60; if not it drops naturally without slowing the game down. Cost: scaling
by dt happens in caves (multiply instead of fixed table values), so decide it at the start, after
measuring real fps per scene (G steps per 60 frames).

## 6. Delivery
- `codes.txt` is the single source. `codes.py xml` updates the master XML with parts of 18 pairs.
  With `"blocks": true` in game.json, runs of 3+ consecutive 32-bit writes go out as AR block writes
  (type E), roughly halving the parts; melonDS supports them, `ds.py` emulates them.
- `codes.py export` (also run by `xml`) regenerates the public `cheats/<Game> (<Region>).md`
  (ready-to-copy parts with a short header) and `.xml` (melonDS import for that game only), plus the
  table in `README.md`. The short name of each "## Title" in `codes.txt` (text before the first ":" or
  "(") becomes the "What the code changes" list, so keep it readable for players. `game.json` holds
  `status`, `summary` and `known_issues`; set `status` to "done" once the player confirms the game on
  the Retroid.
- `retroid.py push-cheats` uploads it along with all the player's other cheats (melonDS keeps one XML).
- The player tests on the Retroid and reports what feels off. Each report becomes a test.

## 7. Typical mistakes (from WoS)
1. Halving something twice (in the table and in a cave). Measure per-step speed after each change.
2. An "enemies only" patch that also affects the hero or an already-scaled movement (knockback).
3. Removing an adjustment because it "looks doubled" and making something else run double ("ice").
4. Dumping table values at the wrong moment (before or after the pokes).
5. Mixing measurements taken on contaminated states.
