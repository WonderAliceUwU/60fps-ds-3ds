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
- 2026-12-10 (session 3): **NPCs.** New bench state `states/town.st` (Littleroot Town, 3 NPCs
  wandering, cheats off, made with `drive.py` from `field.st`: `B+DOWN*400,-*30` then
  `B+RIGHT*24,B+DOWN*300,-*20`). NPC tile walk positions (e.g. 0x08D1F544/0x08D1F54C,
  0x08D1EA9C, 0x08D2155C) move 18/7 per update: NPCs use StartMove too, and the existing
  CAVE_DUR already gives them 1.286 /VBlank at 60 Hz (bench, 400 VBlanks). What stays 2x is the
  **wander wait timer** (u16, -1 per update, reloaded with 16/32/48/64): 0x08D1F274, 0x08D1FD24,
  0x08D21D34 in `town.st` (one per NPC, 0xAB0 apart). Bench tools added: `notes/heap.py` (heap
  snapshots as numpy; keep scans short: 300 full snapshots = 4.4 GB filled the disk once) and
  `notes/nopbisect.py` (generic NOP-bisect with a test file).
  Writer of the wait timer: field CRO **0x007CEB38** (`ldrh [work+0xC]; sub 1; strh` at 0x7CEB6C;
  reload is elsewhere). Fix WAIT (bit 15 = half-done unit): bench 2.00 VBlanks per unit at 30 Hz
  orig, 1.00 forced 60, **2.00 with the patch**.
- 2026-12-10 (session 3): **`notes/rate2x.py`**: generic "what still runs at 2x" finder. Runs the same
  state 30 Hz orig vs 60 Hz + patch60, and per heap word compares change counts / summed |delta|;
  prints words at ~2x grouped by page. Expected leftovers: update counters, 0/1 double-buffer
  toggles (0x08C3EF60...), WAIT timers (count 2x because of the bit-15 toggle), stack (0x0FFFxxxx).
  Found and fixed with it (all in the new table-driven `patch60.py`):
  - FTIME: field CRO 0x0076C75C, looping anim clocks of a field object list (+= [r5+0x70]),
    e.g. 0x0824B6B0 (map/scene anims).
  - LYT: code.bin **0x0014D618** = the app's nw::lyt animation updater (frame += step at slot+0x1C,
    slots of 0x2C at [obj+0xA8], count [obj+0xAC]); objects with vtable 0x005DBBE0 =
    `nw::lyt::AnimTransformBasic` (frame at +0x10). This is the bottom-screen UI (AreaNav, sparkles).
    Global (menus use it too), hence the new gate below.
  - SKY: code.bin 0x0048BCEC, `xy_system::skybox::FloatCloud` layers (vtable 0x005E1298): two angles
    per layer (+8, +12) += speed s16 per update; the sky-dome matrices (0x086F9178, 0x086FB9C0...)
    follow them.
  - **New gate** (all caves): boosted = `[sys+0xD]==0 && [sys+0xF]==0`. sys+0xF is padding that the
    REQ hook (FrameSystem_Run 0x00108A9C, runs only when a mode request is pending) fills with
    `request ^ 1`, so a natively-60 Hz menu never gets halved. Default 0 = "asked for 30", which is
    right for bench states made in the field.
  - MOTF/MOTB/MOTC (in patch60, harmless, **no measurable effect yet**): proj::motion character
    `Update(float delta)` = code.bin 0x003BF9C4; import thunk words DllField 0x006F4ED4, DllBattle
    0x006F496C; code.bin caller 0x00477580. Halving delta changed nothing in battle_menu.
  - `patch60.apply(emu)` writes the patch into a bench emulator like the cheat does (CRO hooks only
    where the original word is there). Use it in every bench script: DllField and DllBattle both load
    at 0x006F3000, so blind CRO writes corrupt the other module.
  - Bench: Retroid was not reachable over adb at 02:00 (asleep); `cheats.txt` regenerated but NOT
    pushed yet.
- 2026-12-10 (session 3): **battles, first look.** New states (cheats off): `battle_intro.st` (wild
  Poochyena Lv2 on Route 101 just after the grass transition; made from `field.st` with
  `DOWN*42,LEFT*56`, then DOWN/UP in the grass) and `battle_menu.st` (+600 VBlanks, Fight/Bag/Run
  menu, idle anims). Battle modules: **DllBattle** CRO at 0x006F3000 (size 0x10A000, same base as
  DllField!) + DllBackGround at 0x00815000; heap alias CRO+0x07951000 (all CROs in one heap block).
  DllBattle's SetStepFrame thunk: 0x006F4CE8 (only 2 callers). rate2x on battle_menu (60 forced vs
  30): ~2900 float words at 2x (bone matrices of the two Pokemon, 0x083FA000-0x08443000). Their
  motion objects: vtable 0x005DEB70 `proj::motion::BaseMotionCharacter` at e.g. 0x083FF0BC (frame
  +0x14, prev +0x18, end +0x1C, step +0x20 = 1.0, frame +1 per update). The frame writer is NOT a
  vstr in code.bin 0x3A0000-0x3D0000 nor in DllBattle (NOP-bisect, test `frame changes in 12
  VBlanks`); full code.bin vstr bisect pending.
- 2026-12-10 (session 3): **skeletal animation frame advance found: code.bin 0x003AE5F4**
  (full code.bin vstr NOP-bisect, 9815 candidates, ~25 min with 3 crash chains): frame(+0x14) =
  frame + step(+0x20) every update for every proj::motion animation (player, NPCs, battle Pokemon
  and trainers), then SetFrame 0x0054EA14/0x0054EDCC (`vstr s0,[r0,#0x10]` at 0x0054EB4C). Hook
  **STEP** halves the step used for the add; it replaces the old ANIM hook (field SetStepFrame thunk,
  which would now double-halve). Bench: field walk/run/stick unchanged (anim 0.500 /VBlank at
  60+patch = 30 Hz orig); `battle_menu` rate2x: 5143 of 5401 active floats now ~1x (was ~2900 at 2x).
- 2026-12-10 (session 3): new state `battle_turn.st` (from battle_menu: FIGHT, RIGHT, A = Flash;
  ~900 VBlanks at 30 Hz: Flash anim, "accuracy fell", Poochyena attacks, HP 102->101, back to the
  menu). rate2x over 400 VBlanks: ~980 floats still at 1.6-2.4x: the **battle sequence** (waits,
  text, HP bar, camera moves, move effects/particles) still runs 2x, which also shifts which
  Pokemon anim plays when. That is the next battle job (see "Next").
- 2026-12-10 (session 3) cheat state: `cheats.txt` regenerated (`patch60.py --cheat --battle`):
  "60 fps field TEST v1.0 (walk, NPCs, anims, sky, touch UI), hold R for 30" (`*citra_enabled`)
  with hooks REQ, MOVE, LYT, SKY, MOTC, STEP (code.bin) and DUR, WAIT, FTIME, MOTF, MOTB (CRO,
  conditional), plus a new disabled entry "TEST battles at 60 v1.0 (WIP, needs the field entry on)"
  that forces 60 Hz while DllBattle's MOTB thunk is patched. **Not pushed** (Retroid offline over
  adb all night). Not tested on the Retroid: LYT/SKY/STEP/WAIT/FTIME/REQ.
- 2026-12-10 (session 4, cut short by the usage limit): **battle acceptance test `notes/turnlen.py`**
  (turn length in VBlanks from `battle_turn.st`, "back at the command menu" = 9 indicator words
  equal to their battle_menu values). Result: **30 Hz orig 871, 60 forced 449, 60 + patch60 478**:
  the patch barely helps in battle, the sequence is still ~1.8x. Retroid still offline over adb
  (cheats.txt NOT pushed). Findings:
  - DllBattle has RTTI. Vtables (runtime): BtlvSeqSys 0x007D8168, BattleMainProc 0x007D85AC,
    BattleViewSystem 0x007D87BC, BtlvUiMsgWin 0x007D82A0, BtlvGaugeSelf 0x007D8324, BtlvUiGauge
    0x007D817C, BtlvParticle 0x007D81D8, gfl::math::TransLiner<f> 0x007D90A0 (also CurveFast/Slow/
    SFS/Sin, TransVec*). Instances in battle_turn.st: ViewSys 0x083F83C0, SeqSys 0x084727E4,
    UiGauge 0x0852FEFC, MsgWin 0x08530050, GaugeSelf 0x08554A00, Particle 0x085793B8 (hits in
    0x08044000-0x0814E000 are the CRO's own heap alias).
  - Task work blocks around 0x08553500 hold per-update int counters (e.g. 0x08553664 +1 per update
    from VBlank 164; 0x085537B8 1..15 with a 0..1 float lerp at 0x085537AC). Its writer: NOP-bisect
    of 520 "add rX,rX,#1; str" candidates (`notes/battle_inc_cands.txt`, test `notes/t_battle_cnt.py`,
    `CHUNK=48 nopbisect.py battle_turn.st ... 200`) was started and stopped before finishing.
  - DllBattle MOTB thunk 0x006F4968 has one caller, 0x00756DA0 (battle motion update).
  - Full DllBattle disassembly: `objdump -D -b binary -m arm --adjust-vma=0x6F3000
    out/oras/battle_cro.bin` (regenerable, `out/oras/battle_cro.dis`).
  - Plan: (a) find the battle task manager (caller of the task updates) and decide between
    halving each system (Trans* interpolators, seqeditor frame, MsgWin text, gauge) or throttling
    task updates to even VBlanks; (b) re-measure with turnlen.py until 60+patch ~ 871.
- **Next** (in order): (1) push `cheats.txt` when `adb devices` shows the Retroid and Azahar is not
  running, ask the player to test field (NPC pauses, touch-screen sparkles/menus, clouds, NPC/player
  anims, surf) and, optionally, the battle TEST entry. (2) Battle sequence at 2x: find the battle
  CRO's per-update waits/counters on `battle_turn.st` (heap scan for u16/u32 countdowns and
  frame counters while text/HP bar/camera run, then NOP-bisect DllBattle stores; DllBattle code
  dump: read 0x006F3000+0x10A000 page by page, unmapped pages are zero). Measure a whole turn's
  length in VBlanks (30 orig vs 60+patch) as the acceptance test. (3) Leftovers seen by rate2x in
  the field: `0x082997C8` u16 random countdown (86/79/60..., near the player's
  H3dResMaterialAnim; probably eye blink; not a strh writer), `0x08D21EAC` (NPC area, 7.6/27),
  `0x0860E6B8` (u32, accelerating). (4) Surf: no bench state yet (Route 103 water north of
  Oldale is the nearest); wait for the player's report first, STEP/DUR/MOVE may already cover it.
  (5) MoveActor's accel/turn floats (s1-s3) if start/stop feels fast.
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
| 0x00579604-0x0057A000 | zero padding at the end of code.bin text (executable): patch caves, laid out by `patch60.layout()` from 0x579610 (16-byte aligned, in HOOKS order) |
| 0x08C650C3 | sys+0xF: unused padding; the patch's REQ hook stores `request ^ 1` there (0 = the game asked for 30 Hz) |
| 0x00108A9C | FrameSystem_Run `mov r0,#2` (only runs when a mode request is pending): REQ hook |
| 0x003AE5F4 | proj::motion anim frame advance: frame(+0x14) += step(+0x20) (`vldr s2,[r0,#32]` at 0x3AE618 = STEP hook), then SetFrame 0x0054EA14 / 0x0054EDCC (`vstr s0,[r0,#16]` 0x54EB4C) |
| 0x003BF9C4 | proj::motion character `Update(float delta)`; thunk words DllField 0x006F4ED4, DllBattle 0x006F496C; code.bin caller 0x00477580 |
| 0x005DEB70 | vtable `proj::motion::BaseMotionCharacter` |
| 0x0014D618 | app nw::lyt anim updater: per slot (0x2C, array [obj+0xA8], count [obj+0xAC]) frame += step [slot+0x1C]; LYT hook 0x0014D688 |
| 0x005DBBE0 | vtable `nw::lyt::AnimTransformBasic` (frame at +0x10) |
| 0x0048BCEC | skybox / FloatCloud layer update: angles +8/+12 += s16; SKY hook 0x0048BD60. Vtable `xy_system::skybox::FloatCloud` 0x005E1298 |
| 0x0076C75C | DllField: looping anim clocks of a field object list ([r5+0x6C][i] += [r5+0x70]); FTIME hook 0x0076C760 |
| 0x007CEB38 | DllField move-code wait command: u16 timer at work+0xC, -1 per update; WAIT hook 0x007CEB60 |
| 0x006F3000 (battle) | DllBattle CRO (size 0x10A000) at the same base as DllField; DllBackGround at 0x00815000 (0x9000). Heap alias in battle_menu: +0x07951000 |
| 0x006F4CE8 | DllBattle import thunk to SetStepFrame (2 callers) |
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
- **rate2x first, bisect second.** `notes/rate2x.py <state>` lists what is still 2x after the
  patch in ~3 min; pick a value, `notes/trace.py` it, peek around it for a vtable (RTTI names are
  in code.bin: `w(vt-4)` -> type info, `+4` -> mangled name), then NOP-bisect its writer with
  `notes/nopbisect.py` (chunks of 48-160 run 3 in parallel; crashing chunks are split and
  reported; a 75 s timeout catches guests that crash into an exception loop).
- A guest that crashes after a bad NOP logs an exception dump per instruction: `azahar.log` once
  reached 126 GB and filled the disk. `emu3ds` now caps it at 20 MB. Never keep many full heap
  snapshots either (each is ~15 MB; 300 of them = 4.4 GB).
- Look for the step at its consumer, not at its setter: the player anim step is re-set every
  update by SetStepFrame, but every motion anim goes through one adder (0x3AE5F4). Halving a
  consumer that everyone uses (with the boost gate) fixed thousands of battle values at once.
- Both DllField and DllBattle load at 0x006F3000: CRO hooks must check the original word (the cheat
  does with type 5; bench scripts must use `patch60.apply`).
- Azahar's software renderer crashes on ORAS's opening cinematic (unchecked texture reads); the bench
  survives it only thanks to `swguard`. Heavy 3D scenes run at ~8 fps on the bench: work from states.
