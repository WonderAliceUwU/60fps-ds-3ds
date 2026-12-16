# Super Mario 3D Land (3DS) at 60 fps

EUR v1.0, product CTR-P-AREP, title `0004000000053F00`, no update. ROM `roms/Super Mario 3D Land.3ds`
(fetched from the Retroid). The bench runs Azahar in New 3DS mode, as on the Retroid.

## Current status
- **2026-12-16: public release** `release/` (player page + `0004000000053F00/exefs/code.ips`, the real-60 build on the Retroid, sha256 76d22dce...). Refresh it with `notes/build_real.py release/0004000000053F00` after each verified fix, then `tools/codes.py export`. The interpolated port is not published.
- **2026-12-15, first pass.** The original runs at 30 fps everywhere measured (title 150/300 new
  top-screen images, 1-1 451/900). Game logic is fixed-step, one step per presented frame: forcing
  the frame interval to 1 gives 60 fps at **2x speed** (`patch60.py` v0, kept as a reference only).
- **Working 60 fps mod for EUR = a port of the community patch** by AlonBorodAHub
  (<https://github.com/AlonBorodAHub/mario-3d-land-60fps>, "native 60 FPS rendering preview" 0.2,
  USA Rev 1 only). Their design: the frame interval is forced to 1, the game's root update
  (logic) still runs on every other VBlank (30 Hz, original speed), and on the in-between VBlank
  the camera and the skinned models' bone matrices are drawn at the midpoint of the last two logic
  poses (plus input-trigger retention, stereo camera and a glove fix). Their code works in a work
  area past the end of bss (0x432000..0x473000), so the mod also needs an `exheader.bin` with bss
  0x3D684 -> 0x7E684.
- Port (`notes/port_ref.py`): EUR v1.0 text = USA Rev 1 text shifted **+8** (from at least
  0x129064 to the end of text), except **+4** at the 0x11ABF8 hook (EUR has one padding word
  before that function; a second extra word sits somewhere between 0x11ABFC and 0x129064). rodata/data/bss are at the same
  addresses (framework pointer 0x3E23E8, vtables 0x3D81BC / 0x3D9628 point to USA+8 code). Every
  record moves +8, the 0x11ABF8 hook moves +4, branches are re-encoded; every displaced
  instruction and every native callee the cave uses was checked against EUR code.
- **Measured on the bench (cold boot with the mod, `states/*_ref`):** title 300/300 new images;
  1-1 900/900 (original 451/900). Mario walking right covers exactly the same distance per VBlank
  (14 units per logic step, X -2300 -> -990.198 after 600 idle + 300 walking VBlanks, both) and
  after 900 VBlanks the screen matches the original: timer 475 in both, the Goomba in the same
  place. Mod frames: one of each two is pixel-identical to an original frame, the other is a new
  in-between image (mean diff 6.9 to the previous original image, 4.5 to the next, never a copy;
  Mario's pose and the bird visibly between). Jump: same positions (`ab.py`, 200 VBlanks).
  The whole route boot -> title -> new file -> intro cutscene -> World 1 map -> 1-1 runs with the
  mod using the same key script as the original.
- **Mod built, not installed:** `out/sm3dl/mod/0004000000053F00/` (`exefs/code.ips` sha256
  02bb708f..., `exheader.bin` ea8f5939...). Regenerate with
  `notes/port_ref.py out/sm3dl/ref/patch/code.ips out/sm3dl/mod/0004000000053F00` after cloning the
  reference repo to `out/sm3dl/ref` (its `patch/code.ips` sha256 6cdc3157... = their manifest).
  Copy the folder to `Azahar/load/mods/` on the Retroid; no cheat needed. Not pushed, not committed.
- **Distribution question (for the player):** the IPS is a port of someone else's patch (their
  repo assigns no license) and `exheader.bin` is generated from the ROM (the author deliberately
  ships only an installer that generates it). Ask the author / credit them before publishing;
  `game.json` has no `cheats` link yet and `codes.py export` was not run.
- Not checked yet: World 1-2..1-5 and the castle, other enemies/effects/power-ups (Tanooki),
  2D/stereo off on the Retroid, real-time speed on the Retroid, the reference's own caveats
  (preview: not every level, effect and cutscene validated by its author). Non-skinned movers
  (platforms, coins) are probably drawn at the logic pose (only camera and bone matrices are
  interpolated): watch for 30 fps judder on those on the Retroid.
- **2026-12-16, "real 60" attempt (logic every VBlank at the original speed): prototype only,
  judged not viable for World 1 as a near-term mod.** (Superseded by Phase 1 below.)
  What was found:
  - No global dt or step scale: the frame interval `[fw+0x5C]` is read only by the frame wait;
    animations advance by a per-instance rate (1.0 per step for most, Mario's run 2.76, set by game
    logic); actor helpers take absolute per-step values (setVelocity 0x27A1D8, 83 callers;
    scaleVelocity 0x279E5C, 66; add-along-gravity 0x279E8C, 92; zeroVelocity 0x27A000, 142).
  - Mario physics is clean semi-implicit Euler per step: pos += vel (pos 0x17066458, vel
    0x1706647C in `w11`), walk 14/step reached at once, jump 29.5 (standing) / 33 (running) held
    for 5 steps with zero gravity, then gravity -3.8/step, fall cap -45. Air X acceleration ramps
    0.117 -> 14 over ~6 steps.
  - Mario's constants are a typed RAM table read through getters (vtable 0x3CAAB4: slot +off ->
    getter 0x32Axxx returning `[0x3EFAE4+x]` or `[0x3EFEE4+x]`; `ldr` getter = int, `vldr` = float).
    About 200 values (0x3EFAB8..0x3EFF40): speeds, accelerations, frictions (0.96, 0.93, 0.9..),
    frame counts. Read during a jump: +0x00 160, +0x08 40, +0x10 3.8 (gravity), +0x2C 1000,
    walk 14 (0x3EFB18), jump 29.5/33 (0x3EFB54/58), cap 45 (0x3EFB74), hold-phase gravity 0
    (0x3EFB90, read only while the hold lasts), 0.96/0.96 (0x3EFBB0/B4), ints 10 (0x3EFBAC), 7
    (0x3EFDD0). Some are copied into Mario's objects at level load (e.g. the hold limit via
    getter +0x78), so they must be patched in code.bin data, not at run time in a level.
  - Prototype `notes/real60.py` (v0 frame interval 1 + table: velocities x0.5, gravities x0.25):
    **walk matches exactly** (7/VBlank = 14/step), gravity and fall arc match per second. Still
    wrong: the jump hold lasts 5 VBlanks instead of 10 (the hold limit was not found: not
    0x3EFB5C, 0x3EFF38 nor the other int-5 entries; apex 82 units lower), air acceleration too
    fast, and everything outside Mario's table runs at 2x: level clock (479 on arrival instead of
    495), Goombas, platforms, anims, camera, effects, menus.
  - What a full real 60 needs: classify all ~200 Mario constants (velocity /2, acceleration /4,
    per-step multiplier sqrt, frame count x2, distances unchanged) plus the constants hard-coded
    in code (e.g. 20.0 at 0x18E280), a patch in the anim player (rate x0.5), in the actor helpers
    (add x0.5, scale sqrt), in the nerve/state step counters (every "step == n" and "step > n" of
    every actor), the level clock and every enemy, object and camera with its own constants.
    Each piece drifts on its own and has to be A/B'd. For World 1 alone that is Mario's whole move
    set + Goomba, Para-Goomba, Piranha Plant, Bullet Bill, coins, blocks, items, moving platforms,
    flagpole, camera, Boom Boom: weeks of work with visible drift risk; the interpolated mod
    already gives 60 rendered images at exact original logic.
- **2026-12-16, real 60 Phase 1 (the player found the interpolated mod "does not feel good").**
  Global hooks in `patch60.build("real")` + Mario's table (`real60.py` VEL/ACC) + code.bin data,
  built by `notes/build_real.py` into `out/sm3dl/mod_real/0004000000053F00/exefs/code.ips` (rebuilt after the player's second test: sha256 ba9ceed9...)
  (no exheader; `out/sm3dl/mod` untouched). Convention: logic every VBlank; generic actor
  velocities keep their per-30 Hz-step units and the integrator moves by half of them; Mario's
  velocities are halved in the table (his own integrator 0x1311BC). Hooks (all A/B'd with
  `ab60.py`, original vs patched from the same moment, same input):
  - ANIM 0x2A370C + ANIM2 0x1D0AAC: both frame controllers advance rate x0.5 (Mario's run
    anim frame matches the original per VBlank).
  - ROOT 0x3187BC: VARS[0] (0x431800) += 1 per VBlank = parity for ODD gates.
  - CLOCK 0x3647C4: level clock stepped on even VBlanks only (timer object +0x18 = frames left,
    22 per displayed second). 1-1 entered with the patch arrives with 10879 (original 10883).
  - MOVE 0x1EBD30/54/70: the shared actor integrator 0x1EBCEC (trans += velocity, directly or via
    the collision move 0x1EAF34) gets a halved copy of the velocity (VARS+0x10).
  - VADDG 0x279EB8 (add-along-gravity, 95 callers) x0.5; VSCALE 0x279E64 (scaleVelocity, 76
    callers, friction 0<f<1) -> sqrt(f); ADDV 0x279AD8 (addVelocity, 44 callers) x0.5; WALK
    0x186334 (shared ground-walk helper's vmla accel) x0.5.
  - NERVE: actor state machines (NerveKeeper, step at +0xC, ++ at 0x2506B4 after each execute)
    now count VBlanks; the 11 accessors (`blx r1; ldr r0,[r0,#0xC]`: 0x1D3000 0x218558
    0x256B6C 0x25D6DC 0x26A930 0x279A00 0x279D28 0x27A610 0x27D630 0x27F354 0x27F524) see
    step>>1; equality tests (isFirstStep 0x27F514, isStep 0x279D14, isIntervalStep 0x256B5C)
    match only on even raw steps so they fire once.
  - JHOLD 0x18E23C: Mario's jump hold object (`[r4+8]`, limit 5, count; 0x18FD44(o, held))
    counts on even VBlanks only; release still ends it at once.
  - AIR 0x18E3CC/0x18E4AC/0x18E52C: Mario's air control (0x18E3A8: ramp
    f += (1-f)*t/[0x3EFB64]=30 with t = VBlanks airborne; accel = 14*f/[0x3EFB60]=4): divisors
    x4 (ramp) and x2 (accel).
  Measured against the original: **Goomba (walk, turn, charge) within ~3%** in position and
  velocity over 240 VBlanks, except the charge starting 8 VBlanks early (a delay of its own not
  yet found); **Mario walk identical, run identical (14 per 2 VBlanks), standing jump hold 10
  VBlanks exactly, apex -730.5 vs -722.9 (1%), running-jump apex -683.7 vs -674.8 (1.3%), fall
  cap 45 per step, air X ramp within 2%**; jumps react one VBlank earlier (input is read every
  VBlank). Level clock matches.
  **Full 1-1 A/B** (`ab60.py w11` vs `w11_r2`, 720 VBlanks: run, running jump, standing jump,
  run, running jump, stop): level clock ticks at the same rate (15 frames per 30 VBlanks),
  Mario's path matches within ~1% (final X 494.8 vs 483.7 after 720 VBlanks), same screen at the
  end (timer 479 both, Goombas in place). Frame dump (`frames60.py` + `cmpframes.py`, VBlanks
  400..723): **324/324 new top-screen images** (original 162/324). Visible drift: the coins that
  jump out of the river are at another point of their cycle (an actor timer not covered).
  **Cold boot with the IPS** (`route.py realmod _rm`, the original key script): boot -> title ->
  new file -> intro -> World 1 map -> 1-1 all reached (intro cutscene at the same point as the
  interpolated mod's run); in 1-1 the hooks and the scaled table are live (walk 7.0 in the
  table), timer 495 (10878 frames) on arrival, cadence 240/240.
  Not covered yet / per actor: particles and effects (0x2E5xxx..0x2EDxxx, own int life counters
  and vadd), per-VBlank input counters (0x173AC0: `[+0x58]` A-hold count,
  `[+0x5C]` a 0/1 message latch; checked, not a jump buffer, left as is), other Mario moves (long jump, crouch, wall, ground pound, Tanooki;
  constants outside VEL/ACC not classified: ~180 values), every actor's own int timers not
  going through the nerve accessors, enemies/objects with their own accel code (vmla 0x27CCA0
  has 77 direct callers), camera smoothing (per-step lerps need 1-sqrt(1-r)), moving platforms
  with their own speed/phase, menus and cutscenes.
- **2026-12-16, player test of real 60 #1** ("mucho más gustoso", but running with Y too fast and
  run-jumps huge, the jump off the tightrope too high, the river's fish and coins accelerated).
  Fixed and A/B'd (`ab60.py`, `frames_ab.py`):
  - Run (Y): run speed 22 (0x3EFB1C) and two more 22s (0x3EFB34/38) were not halved; the run ramp
    is v += 22/[0x3EFB30]=60 per step (0x1A42E8) and a run counter goes to [0x3EFB40]=15 with
    ratio count/[0x3EFB44]=3 (0x1A3AC0), threshold [0x3EFB24]=5 (0x1A4028): those ints x2. Run
    ramp and top speed now identical to the original (14 -> 22 per step over 48 VBlanks).
  - Tightrope jump: Mario's launch 0x224500 sets velocity = side*5 + up*48 (+18 when fast) from
    its literal pool 0x224850..58, in Mario's halved units -> 2.5/24/9. Apex -535 vs -523.8
    (was ~1236 units too high).
  - River: the water animation was already right; the Cheep-Cheep and the coin chain ride rails.
    Rail advance 0x260FC4 (coord += +-speed, 6 callers) now steps x0.5 (0x260FE0), and the rail
    mover 0x2694A4's end correction too (0x2694B0). Cheep-Cheep jumps now at the same VBlanks
    as the original (best-match diff <= 1.6 within +-3 VBlanks over 480 VBlanks).
  - Retroid states (`.cst`): the Retroid's Azahar now writes build "2127.1.1"; the bench core
    (2127.1) refuses them until the header's build hash (0x0C..0x1F) and version string
    (0x28..0x2F) are copied from a bench state. Copy kept as
    `out/sm3dl/cst/rope_mod60_v21271.cst` (slot 1: 1-1 by the tightrope, saved with the mod);
    `ab60.load` treats a `.cst` as "mod on" and builds the original side by writing every mod word
    back (table included). Not fixed yet: getting onto the tightrope plays 2x fast (~12 VBlanks
    instead of ~24).
- **2026-12-16, player test of real 60 #2** (Retroid slots 1-3, saved with the mod: checkpoint
  flag, tree, wall). Pulled to `out/sm3dl/cst/s0N.cst`, bench copies `s0N_b.cst` via
  `notes/cstfix.py`. Fixed and A/B'd:
  - Wall slide: gravity 2.4 (0x3EFC3C, read at 0x175190) x0.25, fall cap 32 (0x3EFC40) and side
    cap 10 (0x3EFC54) x0.5; wall jump side speed 15 (0x3EFC44) x0.5. Slide and wall-jump arc now
    track the original (apex 353 vs 374 after the slide, same horizontal distance).
  - Short hop (A released early, 0x18E26C): vy *= [0x3EFB68]=0.88 per step while vy > 20.0
    (literal 0x18E280) -> sqrt(0.88) and 10.0. Apex -820.5 vs -819.3 (was ~30 units higher).
  - Tree/pole 0x1779F8 jump-off: velocity = normalize(away + 3*up)*45 (0x177B58) -> 22.5; climb
    0x177BE8: height += 10.5/7.0 per step (0x177D70/74) -> x0.5 (identical climb); slide down
    0x177370: speed 17 (0x177508) *0.99 per step (0x177514) -> 8.5, sqrt(0.99) (within 0.25 units).
  - Tightrope sway [+0x134] *= 0.85 per step (0x2244FC) -> sqrt(0.85). Walking along the rope
    already ran at the original speed thanks to the rail fix (it advances through 0x260E68).
  - Checkpoint flag (slot 1, already raised in that state): the flag and scene match the original
    over 300 VBlanks idle; the touch sequence itself was not exercised.
  - Still open: getting onto the tightrope (~2x; Mario's position comes from the rope's matrix,
    0x2244A0), Goomba charge 8 VBlanks early.
- Next: the player tries `out/sm3dl/mod_real` (copy the folder to `Azahar/load/mods/`, replacing
  the interpolated one) on the Retroid in 1-1; then per-actor fixes for what drifts (Goomba
  charge delay, getting onto the tightrope, particles), Mario's other moves (long jump, crouch, ground
  pound, wall jump, Tanooki) and 1-2..1-5 + castle, each A/B'd with `ab60.py`.

## Memory map (EUR v1.0)
| Address | What |
|---|---|
| 0x1CEE50 | framework frame wait (vtable slot 0x3D67A0, vtable 0x3D6724): presents when VBlanks since last present >= `[this+0x5C]` |
| `[0x3E23E8]` | framework object (title: 0x15916840); `+0x5C` frame interval (2 = 30 fps), `+0x8C` VBlank count at the last present. Only 0x1CEEB4 reads `+0x5C` (no delta time) |
| 0x41D0F4 / 0x41D0F8 | GX VBlank counter / count at the last wait (written by 0x107258 / 0x10729C) |
| 0x24A89C | GetVSyncCount(0x402) |
| 0x3187BC | root update (USA 0x3187B4): the reference skips it on odd VBlanks |
| 0x425A38 | counter +1 per root call (30/s original, 60/s with the mod's frame loop; logic still 30) |
| 0x3A1784..0x3A1FDC | ported reference cave (text padding after 0x3A1784) |
| 0x432000.. / 0x433000.. | reference work area / pose cache (needs the exheader bss change) |
| 0x431800 | real-60 VARS: +0 VBlank parity counter (ROOT), +0x10 / +0x20 halved-vector buffers |
| 0x1311BC | Mario's own integrator (pos += vel); pos 0x17066458, vel 0x1706647C in `w11` |
| 0x1EBCEC | shared actor integrator (pose +4 trans, +0x28 velocity; collision move 0x1EAF34) |
| 0x2506B4 | NerveKeeper step++ (`[nk+0xC]`), after `blx` of the current nerve |
| 0x18E23C / 0x18FD44 | Mario jump hold: object `[r4+8]` {limit 5, count, flag}; 0x32C7B0 = still holding |
| 0x18E3A8 | Mario air control: ramp `[r4+0x44]`, ints 30 (0x3EFB64) and 4 (0x3EFB60) |
| 0x176AB8 via 0x3647C4 | level clock decrement (object +0x18 frames left, 22 per second) |
| 0x16FA26E4 | Mario X, logic copy (1-1 from `w11`; heap, same in `w11_ref`). Bone copy 0x17066DEC |

## States (`states/`, not in git, cheats off)
Original (unpatched boot, save dir `out/sm3dl/save`): `welcome` (cold boot + 1800), `title`
(Press A), `w1map` (World 1 map after the new-file intro), `w11` (1-1 start, timer 495).
Mod (`*_ref`, cold boot with the ported mod, save dir `out/sm3dl/refmod`): `title_ref`, `intro_ref`,
`w1map_ref`, `w11_ref`.
Real-60: `w11_r2` (from `w1map` with `real60.py` and the full `patch60.build("real")`, Mario's
table scaled before 1-1 loaded; `ab60.py`/`frames60.py` don't rescale `*_r2`); `w11g` (original,
`w11` + 300 VBlanks walking right, Goomba area). `w11_real` is the older v0-code prototype state
(obsolete). Cold boot with the real-60 IPS: `*_rm` (save dir `out/sm3dl/realmod`). **`*_ref` states only load with the mod** (bss is larger), and the original
states don't run the mod (code pages come from the state; use `sm.make_patched` for plain code
patches like v0).

## Tools (notes/)
- `sm.py`: `make_emu(state, save=...)` (New 3DS, own save dir), `cadence`, `assemble`, `write_ips`,
  `make_patched` (write code words right after load_state).
- `route.py <save> <suffix> [last] [resume-from]`: cold boot -> title -> intro -> map -> 1-1 with
  checkpoint states (~5 min original, ~16 min with the mod).
- `nav.py <state> <name[!]> "<steps>"`: drive with keys, screenshots, optional state save.
- `ab.py <state> <save> "<steps>"`: per VBlank Mario X, new top image, step counter (A/B).
- `dumpframes.py`, `smooth.py`: frame dumps / per-VBlank image change while walking.
- `port_ref.py`: USA -> EUR port of the reference patch + exheader. `patch60.py`: v0 (2x speed).
- `patch60.py`: `build("real")` = every real-60 hook (see Current status); `build_real.py` adds
  Mario's table to code.bin data and writes `out/sm3dl/mod_real/.../exefs/code.ips`.
- `ab60.py <st> "<steps>" <every> addr[:i]...`: original vs patched side by side (same input;
  `S=x,y+KEYS:n` = stick and keys together; `REAL_STATE=w11_r2`). `frames60.py` /
  `cmpframes.py`: frame dumps and the best-match diff + montage. `actors.py`: pose objects.
- `tabreads.py <state|.cst> "<pre>" "<steps>"`: which Mario-table entries an action reads (read
  watch on the table; lr = caller). `callers.py`: who called a helper right before a watched
  write (debug hook stores lr). `ratescan.py`: every float's change over N VBlanks, original vs
  patched (ratio ~2 = still at 2x). `findvel3.py`: an actor's velocity from its position change.
  `frames_ab.py <state|.cst> <n> <tag> ["<steps>"]`: frame dumps of both sides.
- `real60.py`: real-60 prototype (v0 + Mario table rescale); `findvel.py`, `findframe.py`,
  `findhold.py`: probes for velocities, per-step counters and the jump hold.
- `watch.py`, `counters.py`, `findobj.py`, `findpos.py`, `cdis.py`, `cad.py`, `ctr.py`,
  `trace.py`, `mont.py`, `boot.py`, `bootmod.py`: probes used to find the above.

## Lessons
- Look for a constants table before chasing physics code: a run of floats/ints in data next to
  known values (walk speed, jump power) plus a vtable of one-line getters gives types for free.
- Constants copied into objects at level load don't change when edited inside a level state:
  apply them before the level loads (or in code.bin data).
- Before porting another region's patch, compare known instruction words at its hook sites:
  here EUR v1.0 and USA Rev 1 are the same build with text shifted by 4-8 bytes and identical
  data, so a mechanical port (shift + re-encode branches) was enough.
- Azahar grows the code buffer by the exheader's bss before applying `code.ips`, so an IPS can
  write past code.bin into new bss if `exheader.bin` enlarges it (otherwise the whole IPS fails).
- A mod that changes the exheader needs its own cold-boot states; the bench `route.py` makes them.
- Real 60 on a fixed-step engine: hook the shared pieces first (anim players, the actor
  integrator, add/scale velocity helpers, the state-machine step accessors, the clock), then A/B
  one actor at a time with the same input from the same state. The Goomba matched after the
  shared hooks alone; Mario needed three specific sites (jump hold, air control, his table).
- Hard-coded speeds live in literal pools right after each state function: list the `vldr [pc]`
  floats of the function's neighbourhood and look for the per-step value you measured.
- `frames_ab.py` steps the input lazily: `tabreads_steps.steps()` sets `emu.stick` while it is
  iterated, so never `list()` it first.
- An actor whose position isn't driven by velocity may ride a rail: look for the rail advance
  (coord += speed) before hunting per-actor code; one hook fixed the fish and the coin chain.
- A Retroid `.cst` from a newer Azahar build loads on the bench once the header's build hash and
  version string are copied from a bench state (same serialization within 2127.1.x).
- To find who calls a table getter, read-watch the table: getters are leaves (`bx lr`), so the
  watch's lr is the caller in game code.
- The nerve step accessors all share `blx r1; ldr r0,[r0,#0xC]` after getNerveKeeper: one
  pattern search found all 11.
- The counter scan (`counters.py`: u32 in data/bss growing +1 per VBlank) + a read watchpoint on
  it found the frame wait in two runs.
