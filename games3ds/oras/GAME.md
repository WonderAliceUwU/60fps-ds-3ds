# Pokemon Omega Ruby (3DS) at 60 fps

Title ID `000400000011C400` (Alpha Sapphire is `000400000011C500`), product `CTR-P-ECRA`
(one multi-region release), internal name `sango-1`. The player's copy on the Retroid is
**v1.0, no update installed** (no `0004000e/0011c400` folder in Azahar's sdmc), so every address here
is for v1.0. Community codes for v1.4 do not apply.

Emulator: Azahar on the Retroid Pocket Duo. ROM: `roms/Pokemon Omega Ruby.3ds` (decrypted CCI, temporary).
`code.bin` (decompressed ExeFS `.code`, sha1 `f0a00736...e165`) is extracted with
`games3ds/tools/ctr.py code` to `out/oras/code.bin`; it loads at 0x00100000
(file offset = address - 0x100000). Ghidra project/export in `out/oras/ghidra/` (regenerable).

User data on the Retroid:
- Save: `/sdcard/Azahar/sdmc/Nintendo 3DS/0.../0.../title/00040000/0011c400/data/00000001/main`.
  Backup taken 2026-12-09 before any work: a local backup
  (also has the cheats file).
- Cheats: `/sdcard/Azahar/cheats/000400000011C400.txt` already holds the player's "Sin contornos v1.0"
  (no outlines, Reshiban/Spooky). Keep it when adding anything.
- Mods: `/sdcard/Azahar/load/mods/000400000011C400/exefs/code.ips` (does not exist yet).

## Current status
- 2026-12-09, first session. **No real 60 fps patch yet, and none exists in the community.**
  The engine has a native 60 Hz mode (menus use it); field and battle request 30 Hz. In 30 Hz mode the
  per-VBlank function alternates update() and draw(); forcing 60 Hz runs update() every VBlank, so the
  whole game runs at 2x speed (Reshiban's well-known "60FPS" code does exactly this).
- Game logic is **fixed-step with no global delta time**. draw() has no animation step: the float it
  passes to 0x11CE44 is the stereoscopic 3D depth (3D slider value * sys+0x10, 0 when 3D is off).
  So a real 60 fps needs the DS method: run update() at 60 and rescale each system (player/NPC movement,
  nw::gfx skeletal anims, nw::lyt UI anims, effects, map anims, camera, script waits, text, timers),
  gated to the free overworld first, battles later (or throttled like Platinum's "Battles at 60").
- First candidate delivered for testing (not pushed): `cheats.txt` = the player's existing "Sin contornos"
  entry + two TEST entries that put the engine in 60 Hz mode (Reshiban's v1.0 address, rewritten with the
  D3 offset form). Purpose: measure on the Retroid (a) whether Azahar holds 60 fps in the field, cities,
  battles with 60 Hz rendering, and (b) which systems run at 2x (that list is the rescale work).
- 2026-12-09: **3DS test bench working** (`games3ds/tools/emu3ds.py`, Azahar libretro core 2127.1 in
  `out/azahar/`, usage in `docs/3DS.md`). Smoke test `games3ds/oras/notes/bench_smoke.py`: boots ORAS
  (no save, so it starts at the language menu), 600 frames in ~15 s (~40 fps, software renderer),
  state 7.2 MB xz (`states/bench.st.xz`, frame 600, language menu), reads `[0x08C650C1]` = 0 and
  `sys+0xC` = 2: the language menu runs in 60 Hz mode with no pending request, as expected (menus are
  60). Keys, data writes, state reload and deterministic replay checked.
- 2026-12-09: the player has no real save (the backup is 1 minute of play). They downloaded a
  "Story Clear, infinite Master Balls" save (OT "PG Plays", 8 badges, Pokedex 191, 25:26, at Route 101;
  kept at a local backup), installed in the bench's
  virtual SD. The opening cinematic crashed the software renderer; fixed with `swguard` (docs/3DS.md).
  **Overworld reached: `[0x08C650C1]` = 1 (30 Hz) on Route 101**, 0 in menus, as predicted.
- Bench states (`states/`, not in git; all with cheats off, Old 3DS, bench options):
  | State | Where |
  |---|---|
  | `lang.st` | no save: language menu (frame 600 after boot), flag 0 |
  | `intro.st` | no save: Spanish chosen, start of the opening cinematic, flag 1 |
  | `continue.st` | downloaded save: Continue screen (English menus, save language) |
  | `field.st` | downloaded save: standing on Route 101, overworld, flag 1 |
  Helpers: `notes/drive.py <state|boot> <out> "<KEYS*frames,...>"` (state + screenshot),
  `notes/bench_smoke.py`.
- 2026-12-09, first measurements (`notes/ab_60hz.py`: same state and keys, original vs flag forced
  to 0 every VBlank; rates measured only while the value changes). From `field.st`, walking right:
  | value | 30 Hz /VBlank | 60 Hz forced /VBlank | ratio |
  |---|---|---|---|
  | update counter 0x082B6CBC | 0.5 | 1.0 | 2.0 |
  | VBlank counter 0x08C3BEB4 | 1.0 | 1.0 | 1.0 |
  | player X 0x0824A864 | 1.29 (2.571 per update, a tile = 7 updates) | 2.571 | 2.0 |
  Confirms on the bench what Reshiban's code does: forcing 60 Hz doubles update() and player walking.
  Per-VBlank X trace at 30 Hz moves in pairs (2.57 every other VBlank); at 60 Hz every VBlank.
- The bench does NOT need to run at 60 fps in real time (it does ~15 fps on the field): like DS
  `"axis": "steps"`, correctness is per VBlank/per update; real smoothness is judged on the Retroid.
- 2026-12-10: **player field step found.** Field movement code is NOT in code.bin: it lives in a
  CRO mapped at 0x006F3000-0x00815000 (header magic "FIXD"; same host memory as a heap buffer,
  CRO 0x0076A000 == heap 0x080BB000 in `field.st`). The player moves tile by tile with a
  duration in updates, not with a velocity:
  - `StartMove(move, dir, dur, ...)` at **0x00775084** stores `dur` at move+0x10 (u16), counter=0 at
    move+0x12, start position at move+0x20. Each update the counter goes up and
    X = start + 18 * counter / dur (tile = 18 units), so the per-update step is 18/dur.
  - Each speed tier has a handler that picks `dur` and calls StartMove (27 call sites, list in the
    memory map). Walking: **0x00733690** (dur 7; 10 or 12 when two terrain/state checks at
    0x775220 / 0x775130 say so). Running: dur 4 (one of the 7/6/4 handlers, e.g. 0x733570).
  - The 18/7 float at 0x0076ACAC (switch at 0x0076A940 on motion id: velocity = dir * table[k]
    into move-model+0x40, e.g. 0x082C8070) is a stored velocity the position does NOT use:
    changing it changes +0x40 but not X.
  - Bench experiment `notes/step_60hz.py` (patch StartMove so it stores dur*2, under forced 60 Hz):
    | keys | 30 Hz orig | 60 Hz forced | 60 Hz + dur*2 |
    |---|---|---|---|
    | RIGHT (walk) | 1.31 /VBlank (dur 7) | 2.5714 (dur 7) | 1.2857 (dur 14) |
    | B+RIGHT (run) | 2.32 (dur 4) | 4.5 (dur 4) | 2.25 (dur 8) |
    Patched 60 Hz = exactly half a 30 Hz update step per VBlank (18/7/2, 4.5/2). The 30 Hz column
    reads a bit high (ratio 0.97-0.98) only because the measure window ends on a change and
    30 Hz moves every other VBlank.
  - Still 2x with the patch: the walk/run skeletal animation frame (floats 0..13 per two steps at
    0x08299568, 0x082B6CDC, 0x08D20738 go +1.0 per update), the turn-in-place motion (dur 2 does
    not go through StartMove), NPCs (their own handlers probably call the same StartMove: check),
    camera, etc.
- 2026-12-10 (same session, part 2): **first field 60 fps patch, `notes/patch60.py`**, gated on the
  60 Hz flag (does nothing at 30 Hz, so "hold R for 30" stays coherent):
  - Two caves in the zero padding at the end of code.bin's text segment (text ends 0x00579604,
    mapping ends 0x0057A000, executable): `CAVE_DUR` 0x00579610 and `CAVE_ANIM` 0x00579640.
  - StartMove hook 0x007750A0 `strh r2,[r4,#0x10]` -> `bl CAVE_DUR` (dur*2 when `[0x08C650C1]`==0).
  - Player skeletal animation: the controller frame at 0x08299568 advances by a step at +0xC
    (0x08299574) that the field code re-sets to 1.0 every update through nw::anim
    `SetStepFrame(anim, s0)` = code.bin **0x003C15C4** (stores anim+0x20, walks the +0xE0/+0xC0
    chain). Found by NOP-bisecting 3546 float stores. The field CRO calls it through an import
    thunk at 0x006F4E90 (`ldr pc,[pc,#-4]`, word 0x006F4E94 = 0x003C15C4, 12 CRO call sites);
    pointing that word at `CAVE_ANIM` (s0 *= 0.5 in 60 Hz) scales only field-CRO anims, not
    battle/menu ones (6 more callers in code.bin are untouched).
  - Field CRO address checked: 0x006F3000 both in `field.st` and after a fresh boot -> Continue ->
    field (StartMove found at 0x775084 both times). Not yet checked after battle/warp.
  - Bench (`notes/step_60hz.py 60`, per VBlank):
    | keys | 30 Hz orig | 30 Hz + patch | 60 Hz forced | 60 Hz + patch |
    |---|---|---|---|---|
    | walk: X / anim frame | 1.31 / 0.500 | same | 2.571 / 1.000 | 1.2857 / 0.500 |
    | run: X / anim frame | 2.32 / 0.484 | same | 4.5 / 1.000 | 2.25 / 0.500 |
    Patched 60 Hz: same speed as the original, the anim now advances in half frames (smoother).
  - Delivered as `cheats.txt` entry "60 fps field TEST v1.0 (walk/run + field anims), hold R for 30"
    (generated from `patch60.patches()`): writes the caves; writes each CRO hook only if the word
    still holds the original (so nothing is written when the CRO is not loaded); forces 60 Hz only
    while the StartMove hook is in place (field CRO loaded); R held = 30 Hz. **Not tested on the
    Retroid yet**; open question: whether Azahar's cheat engine invalidates JIT blocks for code it
    writes (if not, the hooks only work when the cheat is on before the field CRO first runs, e.g.
    enabled before loading the save).
- 2026-12-10: pushed to the Retroid (user asked): the downloaded save (`oras-save-downloaded/main`,
  8 badges, Route 101) replaced the 1-minute save (identical to the 2026-12-09 backup, md5 checked
  before overwriting; `.metadata` kept), and `cheats.txt` replaced
  `/sdcard/Azahar/cheats/000400000011C400.txt` (old one = backup, it keeps "Sin contornos").
- 2026-12-10, **user test on the Retroid** of the field TEST entry: walking and running with the
  D-pad are correct (normal speed, smooth). Still 2x: movement with the circle pad (analog), battles,
  wind/grass effects on the ground, NPCs, the sparkles at the bottom left (touch screen), the
  bottom-screen menus outside battle (PokeNav/touch UI), surfing.
  Correction from the player: battles are not 2x, they stay at **30 fps** (expected: the cheat only
  forces 60 Hz while the field CRO hook is in place, and nothing in battle is rescaled yet).
- 2026-12-10: **circle pad movement fixed** (third cave `CAVE_MOVE` in `patch60.py`). With the
  stick the player uses free movement (motion 0xFE, X += velocity, no tiles): velocity comes from
  the actor (getter 0x4DC500, actor+0x864), set by code.bin `MoveActor` **0x004DDBF8** whose s0 is
  the per-update speed (walk: 0x004E2A94, stick factor * 18/7 from literal 0x004E2B0C, clamped
  1.0..18/7; 19 callers, one per speed kind). Hook: its first `push` -> `b CAVE_MOVE` (s0 *= 0.5 in
  60 Hz). Bench now has circle pad input (`emu.stick = (x, y)`, -1..1). `step_60hz.py`:
  | keys | 30 Hz orig X / anim | 60 Hz forced | 60 Hz + patch |
  |---|---|---|---|
  | STICK walk | 1.312 / 0.500 | 2.571 / 1.0 | 1.286 / 0.500 |
  | B+STICK run | 2.315 / 0.484 | 4.486 / 1.0 | 2.246 / 0.500 |
  D-pad results unchanged. Not done: MoveActor's other floats (s1-s3: 0.2, 0.3/0.05, 0.8/1.0)
  look like per-update accel/turn rates; at 60 Hz they act twice as fast (only start/stop/turn
  feel). Cheat entry regenerated with `patch60.py --cheat` (renamed "... walk/run D-pad + stick,
  field anims ...", kept `*citra_enabled`) and pushed to the Retroid.
- Next, from the player's 2x list: NPCs, wind/grass ground effects, bottom-left sparkles and the
  touch-screen menus outside battle, surf. Then battles at 60 (they are 30 fps now).
- Next (old list, superseded by the player's report above): (1) user test on the Retroid: walking/running speed and smoothness, NPCs (probably also go
  through StartMove: check), what else still looks 2x (camera, water/flower map anims, effects,
  text, script waits, bike, surf, battles if the field CRO stays loaded in battle). (2) Bench: find
  the next 2x systems with the same method (find a per-update counter, NOP-bisect its writer).
  (3) Check the CRO address after battle/warp.

### Test plan for the player (Retroid, Azahar)
1. Copy `cheats.txt` to `/sdcard/Azahar/cheats/000400000011C400.txt` (replaces the file; it keeps
   "Sin contornos"). Backup of the old file in the backups folder.
2. Turn on the Azahar performance overlay (FPS + speed). Enable "TEST 60 Hz engine mode v1.0, hold R for 30".
3. Check and note FPS (does it reach 60?) and what looks 2x, holding R to compare with the original:
   - Free walking and running in a city (Littleroot/Slateport) and on a route with grass; the Mach Bike.
   - NPCs walking, water, flowers, weather (rain route 119/120 if reachable), camera.
   - Opening the menu (already 60 in the original), PokeNav, the bag.
   - A wild battle: intro, a move animation, HP bar, EXP bar, text speed, music sync.
   - A dialogue/cutscene and a door/warp transition.
   - Soaring (if unlocked): the heaviest 3D scene.
4. Report per scene: FPS shown, and "2x" / "normal" / "broken". Turn the TEST entry off afterwards and
   keep playing normally (the save is unaffected by the mode, but don't save inside weird states).

## Community work (searched 2026-12-09)
- **Reshiban's 60 fps codes** (github.com/Reshiban/60FPS-AR-CHEATS-3DS, OR/AS/X/Y/SM/USUM):
  v1.0 `28C650C1 00000000` (byte write 0 to the frame-mode flag), v1.4 `28C690A1 00000000`.
  Its own description: "Game runs faster". It only flips the engine to its native 60 Hz mode, so every
  update() runs once per VBlank instead of every other one: the **whole game runs at 2x speed**
  (walking, NPCs, battle animations, text, music tempo of jingles tied to events). Not a real fix.
- **Zetta_D, GBAtemp** "How to Change Game Speed Independently of FPS (Example with Pokemon ORAS)"
  (gbatemp.net/threads/680385, Mar 2026; plugin source github.com/David-Darras/sango-plugin): reverse
  engineered the per-frame function (AS v1.4 0x0010E34C; OR v1.0 0x0010E354, see below) and made a
  game-speed plugin that calls update() N times per frame. Speed-up tool, not a 60 fps fix. Plugin is
  AS v1.4 / X v1.5 only; Luma plugin loader (Azahar supports 3GX plugins on some builds).
- No community patch found that gives 60 fps at normal game speed in the overworld or in battles.
  Engine note (Zetta_D): menus (party, bag) already run at 60; field and battle request 30.

## Memory map (v1.0)
| Address | What |
|---|---|
| 0x00108A48 | `FrameSystem_Run(sys)`: applies a pending mode request (`sys+0xC`, 2 = none) into `sys+0xD`, resets the toggle `sys+0xE`, reconfigures display buffers (0x110F14 / 0x111008), then calls the frame function |
| 0x0010E354 | `RunEachFrame(sys)`: mode 1 (30 fps): toggle `sys+0xE`; update() on one VBlank, draw() on the other. Mode 0: update() + draw() every VBlank |
| 0x0010E3D0..0x10E52C | update() block (scene/proc manager, `sys+0x14`, `+0x18`, `+0x2C`, `+0x30`) |
| 0x0010E564..0x10E68C | draw() block, timed with `svc 0x28` (GetSystemTick); 16666/33333 us limits at 0x10E69C/0x10E6A0; skip-next-frame flag `sys+0x1C -> +0x1FE` |
| 0x0010E5FC | draw step float: `s16 * [sys+0x10]` passed to 0x0011CE44 (render/anim update with float step) |
| 0x08C650B4 | `sys` object at runtime (heap, from Reshiban's code: `sys+0xD` = 0x08C650C1). Confirmed on the bench: at the language menu `+0xC` = 2, `+0xD` = 0 (60 Hz) |
| 0x0824A864 | player X, f32 world units (18 per tile; tile centre = 18*tile+9). Copies at 0x082862C4, 0x082995EC, 0x082C86FC, 0x086F87E0 (field.st) |
| 0x082C8734 | player tile X, f32 (copy 0x08D1FFC8) |
| 0x082B6CBC | u32 counter +1 per update() (also 0x082B6E18, 0x082B6F74, 0x082B70B8, 0x082B70D0, 0x082B7214, 0x08C3EFA4) |
| 0x08C3BEB4 | u32 counter +1 per VBlank (also 0x08C3C280, 0x08C3C64C, 0x08C55E64...) |
| 0x00379EB4 | outline width floats (player's "Sin contornos" cheat) |
| 0x006F3000-0x00815000 | field CRO ("FIXD" header), runtime-loaded; alias of a heap buffer (0x0076A000 == 0x080BB000 in `field.st`). Calls into code.bin through thunks at 0x6F3xxx |
| 0x00775084 | `StartMove(move, dir, dur, r3, [sp]...)`: `strh dur,[move+0x10]` (0x7750A0), counter 0 at +0x12, +0x14/+0x16 from r3/stack, then copies start pos to +0x20 |
| 0x00733690 | walk handler: dur 7 (10 / 12 when 0x775220 / 0x775130 flags), calls StartMove at 0x7336E4. Sibling tier handlers call StartMove at 0x72F158, 0x733418..0x733DA4, 0x7385B8, 0x7386CC, 0x738CD0, 0x739428, 0x7394A4, 0x739E74, 0x73B1D4, 0x73B248, 0x73B338, 0x73BE08, 0x73D1F0, 0x73D51C, 0x73D568, 0x73DA5C (dur tiers 3/2/5 ... 0x37/0x2D/0x20) |
| 0x0076A940 | switch on motion id (0x74 = walk): velocity = dir * float table 0x0076AC94.. (3.375, 4.5, 9, 18, 3.6, 3, 18/7, 1.5, 9/7, 1.125, 0.5625, 6) into move-model+0x40. Not what moves X |
| 0x08D20804 | player move object (field.st): +0x8 u16 motion (0x13 walk, 0x65 idle), +0x10 u16 dur, +0x12 u16 counter, +0x20 f32[3] start pos |
| 0x082C8030 | player move-model (field.st): +0x40 f32[3] velocity (0x082C8070), +0x6CC X copy, +0x704 tile X |
| 0x08299568, 0x082B6CDC, 0x08D20738 | player walk animation frame floats (0..13, +1 per update). 0x08299568 is the master (nw::anim controller: frame, prev, +8 loop end 14, +0xC step 1.0 = anim+0x20 of an object at 0x08299548); the other two are copies |
| 0x003C15C4 | nw::anim `SetStepFrame(anim, float s0)`: anim+0x20 = step, then the +0xE0/+0xC0 chain. Callers: field CRO thunk 0x006F4E90 (12 sites) and code.bin 0x457948, 0x46FA88, 0x472D14, 0x4767BC, 0x477618, 0x477FF0 |
| 0x006F4E90 | field CRO import thunk to SetStepFrame (`ldr pc,[pc,#-4]` + word at 0x006F4E94) |
| 0x00579604-0x0057A000 | zero padding at the end of code.bin text (executable): patch caves (CAVE_DUR 0x579610, CAVE_ANIM 0x579640, CAVE_MOVE 0x579680; free from 0x5796A8) |
| 0x004DDBF8 | `MoveActor(actor, r1, r2, r3, s0 speed, s1, s2, s3, stack...)`: free movement of field actors, s0 = per-update speed. 19 callers 0x4DF240..0x4E320C (one per speed kind) |
| 0x004E2A94 | stick walk speed: s0 = factor * 18/7 (literal 0x004E2B0C), clamped 1.0..18/7, then MoveActor |
| 0x004DC500 | getter: actor+0x864 vector (velocity read by the CRO switch for motion 0xFE) |
| 0x00106848 | main loop: `FrameSystem_Run(sys)` (0x10684C), then 0x10D3DC (post-frame: per-display callbacks) |
| 0x00142350 | returns 1 when the 3D slider is up (`[x+0x80] > threshold`); drives the stereo depth float |
| 0x00110F14 | sets byte +0x14 on every display buffer (called with 1 for 30 Hz, 0 for 60 Hz) |
| 0x005C3280 / 0x005DC790 | typeinfo / vtable of `nw::anim::AnimFrameController` (RTTI present: NW4C `nw::gfx`, `nw::lyt`, `nw::anim`, `nw::snd`) |

## Lessons
- Azahar's `code.ips` patches the **decompressed** code.bin, offsets = address - 0x100000.
- The engine is fixed-step: game state advances once per update(), there is no global delta time.
- Community "60FPS" codes for 3DS Pokemon (X/Y/ORAS/SM/USUM) all flip the same engine mode flag and say
  "Game runs faster": treat them as speed-ups, not fixes.
- The float multiplied in draw() looked like a frame step but is the 3D depth; check `0x142350` style
  slider reads before assuming a float in the render path is time.
- `games3ds/tools/ctr.py` reads decrypted CCI, decompresses `.code` (BLZ) and diffs code.bin into IPS.
  Ghidra: `-processor ARM:LE:32:v6 -loader-baseAddr 0x00100000` on code.bin; the full export of
  ~5 MB takes well over 20 minutes, so start it in the background early.
- Field logic lives in a runtime-loaded CRO (0x006F3000..), not in code.bin: grep for constants
  in a RAM dump of 0x006F3000-0x00815000 too, not only in code.bin / Ghidra.
- Code patches DO work on the bench if written right after `load_state` in a fresh process (before
  the JIT ever compiled that block): `emu.run(1); emu.load_state(s); emu.write(code...)`. Writes
  after the block ran are ignored (JIT cache). Write CRO code through its heap alias. This gives a
  poor man's watchpoint: bisect candidate stores by NOPing half of them per process (~10 s each);
  found StartMove's `strh` among 164 candidates in 8 runs.
- Import thunks of a CRO (`ldr pc,[pc,#-4]` + target word) are a clean way to scale only the
  calls a module makes into code.bin: repoint the word at a cave.
- ARM11 is VFPv2: no `vmov.f32 sN, #imm`; load float constants with `vldr` from a literal. Assemble
  caves with `-mcpu=mpcore -mfpu=vfpv2` (tools/asm.py targets the DS arm946e-s).
- Don't name scratch scripts after stdlib modules (`bisect.py` broke `tempfile` imports).
- A float in RAM equal to the step (18/7 at move-model+0x40) was a decoy: always confirm by writing
  it. Grid movement here is "duration in updates" + lerp, so the knob is the duration.
- Bench RAM access goes through Azahar's page table found by scanning the process (the libretro memory
  and cheat APIs are stubs). Writing code pages does not reach compiled JIT blocks: use IPS for code.
- Azahar's software renderer crashes on ORAS's opening cinematic (unchecked texture reads); the bench
  survives it only thanks to `swguard`. Heavy 3D scenes run at ~8 fps on the bench: work from states.
