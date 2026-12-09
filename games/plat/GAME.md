# Pokemon Platinum at 60 fps

Internal ROM name `POKEMON PL`, game ID `CPUE D074D1B3`. Codes in `codes.txt`, tests in `tests/`.
Source-level names come from the pret decompilation (github.com/pret/pokeplatinum, `src/main.c`,
`src/system.c`), which matches this ROM (US, CPUE) byte for byte.

## Current status
- **60 fps in the free overworld, 30 everywhere else** (2026-12-09). Gate cave `caves/gate.s` at the
  main loop's extra VBlank wait (0x02000DC4): 60 while FieldSystem.runningFieldMap is set **and no field
  task runs**; battles, menus/child apps and every overworld event (scripts, dialogue, cutscenes, warps,
  battle transition) keep their original 30 Hz timing, so fades, WaitTime and camera need no rescale.
  Measured: free town 60 steps/s, intro cutscene and starter choice 30, battle 30 (`notes/rate_trace.py`);
  boot with no save through title and the new-game intro dialogue: 30 the whole 65 s (`notes/boot_rate.py`).
  Dialogue text runs once per step, so at 30 steps/s it prints exactly as in the original.
- Rescaled while the gate flag (0x023DF0F0) is set, all measured against 30 fps:
  walking/running (in place at 0x02065988: `walk` OK 8.3 %, `run` OK 10.0 %), 2D sprite, billboard
  and looping 3D anims (`caves/anim.s`; player walk cycle identical, `notes/anim_probe.py`), animated map
  textures (overlay 5, patched by the gate through `caves/overlay.s`; same cycle, `notes/tex_probe.py`).
- Hooked but **never executed** in any state, boot or title (so unverified): Easy3DAnim_Update and
  Simple3D_UpdateAnim (`caves/anim3d.s`), and the ov5_021F17B8 scale-pulse rate. Find a scene that uses them.
- **Lake water fixed** (user report): texture frames last dur+1 steps (counter reset on the advancing
  step), so the 60 fps duration is 2*dur+1, not 2*dur (that was up to 33 % fast). Now every slot matches
  30 fps exactly in Lake Verity (state 5) and town (state 4): `notes/tex_probe.py original|patch <state>`
  prints frames per texture frame. Re-uploaded.
- **Optional extra "Battles at 60"** (2026-12-09, `caves/battle.s` + `caves/battlegate.s`, **uploaded to the Retroid 2026-12-09**, packed
  form: "60 FPS" 7 parts + "Battles at 60" 10 parts; waiting for the player's check):
  battles (BATTLE_STATE_MAIN with the battle_anim overlay 12 loaded) run at 60 when the extra writes its
  enable byte; in-battle bag/party menus, intro link sync and evolution stay at 30. Method: **throttle,
  not rescale**: every SysTask (except the VBlank-IRQ manager and a whitelist), Battle_Main, the SPL
  particle update, the Pokemon sprite anim tick, ExecScreenFade and SoundSystem_Tick run only on even
  steps with the 60 flag cleared, so all ~110 move-anim tasks, anim-script delays, text, gauges, waits,
  fades keep the original timing with no per-function work. Presses on skipped steps are carried to the
  next even step. Picture at 60: drawing every step, cell anims halved by the flag, particles drawn half a
  step ahead on even steps (position + velocity/2), the 4 Pokemon sprites drawn at the midpoint of their
  last two positions/scales (half a step of lag). Measured (`notes/battle_probe.py`, original vs patch in
  30 fps time): the rival battle (state 6, every turn, to the exit at t=5602) and a wild battle (state 7:
  intro, 4 moves incl. Pound/Withdraw/stat change, faint, EXP bar, exit at t=1452, presses on odd steps
  too) match **event for event** with a constant -0.5 step phase; with "Fast HP and EXP bars" too the bars
  are 2x. `notes/smooth.py`: during move anims and the intro the top screen changes on every step (only
  text printing still advances per original step, as it should). Overworld tests and boot unchanged.
  Size: compacted with AR block writes (type E, game.json "blocks": true, `codes.py pack`) and loops in
  the cave: main "60 FPS" 12 -> 7 parts, "Battles at 60" 20 -> 10 parts. melonDS (desktop and Android
  lib, same AREngine.cpp) writes E data in stored word order and skips its data lines inside false
  conditions; `ds.py` emulates it. All battle/overworld/boot checks re-run on the delivered (packed) form.
  Still at 30 Hz inside the 60 picture: things moved by tasks that are not Pokemon sprites or particles
  (healthbox slide/bob, ball throw OAM, BG scroll, emitter positions moved by tasks).
- **User report fixes (2026-12-09, uploaded to the Retroid 2026-12-09, waiting for the player's check)**:
  - Black pulsing on the thrown Poke Ball and on stat-change anims (Growl): move-anim tasks draw their own
    OAM sprite managers (`SpriteSystem_DrawSprites` 0x0200C7EC) only on the even steps they run, so the
    sprites vanished on odd steps. battle.s now hooks it: inside call30 the manager is recorded (RLIST
    0x023DFB60, 8 slots) and redrawn at the start of the odd step; `SpriteSystem_FreeSpriteManager`
    0x0200C8A0 drops freed ones. `notes/flicker.py` (A-B-A frames on the top screen): wild intro 26 -> 1,
    rival Withdraw/stat change 28 -> 0 (the 1 left is one frame of Piplup coming out of the ball).
  - Lake Verity water still 2x: not the texture frames but a **map prop SRT animation**
    (MapPropAnimationManager ov5_021D3F10, AdvanceFrame ov5_021D3EBC: +1 frame per step). `caves/mapprop.s`
    throttles the update to every other step while the flag is set (site ov5 0x021D1382 via a table linked
    from overlay.s). `notes/screen_diff.py 5 ...`: the water matches the original on every step (140/140).
  - Wall bump twice as often (found while checking the grass report): MovementAction_InitWalkOnSpot
    0x02065C64 stores duration+1 unscaled; `spot` in mapprop.s doubles it at 60. Bump SE now every 17 steps
    like the original. Tall grass: no step sound in the original either (only very tall grass, SEQ 1619).
  - Main folder now 212 codes, 9 parts. Battles re-measured on the delivered form: identical (-0.5).
  - **Pre-existing, found now**: walking/running at 60 takes 1 extra half step per tile (run 9 frames per
    tile instead of 8, walk 17 instead of 16, ~11 % / 6 % slow): the next action starts one step after the
    walk ends, and at 60 that step is only half as long, so the walks are doubled exactly but the gap is
    not. tests/run.json FAILs now (one tile short at the release frame) because the turn before the run is
    no longer 2x fast and does not hide it. Needs its own fix (e.g. duration 2*d-1 or skipping the gap).
  - Still 2x: the time-of-day light transition (~8 steps when the hour changes).
- Known small effect: a walk started at 60 that ends inside a task (trainer spots you) finishes that one
  tile at half speed.
- **Optional extra "Fast HP and EXP bars"** (user request, `caves/fastbars.s`, its own cheat via the new
  `## Optional:` group): battle tasks call Healthbox_DrawHPBar/DrawExpBar twice per step unless done.
  HP drains measured 17/11/11 frames -> 9/5/5 (`notes/bars_probe.py`); EXP not exercised yet.
  Uses conditional AR codes (type 5 + D2) on overlay 16: the bench (`ds.py`) and `codes.py` now support
  conditionals and optional extra cheats.
- **Delivered** to `master.xml` and uploaded to the Retroid (2026-12-09): folder "60 FPS" (8 parts) plus
  the extra "Fast HP and EXP bars" (2 parts). No address overlap with the player's other Platinum cheats
  (Widescreen 16:9, Widescreen con botones, Mystery Gift). First upload: **white screen at boot** on the
  Retroid. Likely cause: melonDS boots through the firmware with cheats already applied, so the code
  patches hit the firmware menu's RAM (DeSmuME direct-boots, so the bench never saw it). Fix: game.json
  "guard" wraps every delivered part in `52000DF8 F0096325` ... `D2000000` (main loop word, never
  patched); `notes/delivered.py boot|walk` checks the delivered codes. Still white with the guard.
  **Real cause found**: the caves were at 0x023FA000, inside the ARM7-private arena (OS arena table at
  0x023FFDA0: MAIN_SUBPRIV 0x027F9EEC-0x027FF000 = 0x023F9EEC-0x023FF000). DeSmuME left it zero, melonDS's
  ARM7 uses it. All caves moved to 0x023DF000-0x023DF3FF (top of the free MAIN arena 0x023B0ECC-0x023E0000,
  zero in every state and through a battle). All tests re-run OK. **Boots and works on the Retroid** (user).
- In-game save made from state 4 (Twinleaf Town, player "A", running shoes, starter) by
  `notes/make_save.py` (menu SAVE, battery export as raw .sav, 512 KB) and copied to the Retroid as
  `roms/nds/Pokemon Platinum.sav` (it was 0 bytes). Checked: a clean boot with it continues in Twinleaf. No Platinum save on the Retroid (`.sav` 0 bytes):
  states come from a new game in `play.py games/plat --travel` (F12 travel = 2x speed; undone on save).
- External projects compared below: ssrecomp is renderer interpolation; the cybervisi0n PC port is real
  60 fps logic with ~10 rescales, and its list of rescales was the starting map for this game.

## States (clean savestates, saved with cheats OFF)
| State | What it is |
|---|---|
| 1 | Intro cutscene (overworld, a field task running) |
| 2 | Professor's briefcase scene (overworld) |
| 3 | Just before the rival battle (task running); A-presses lead into the battle (~f120) |
| 4 | Twinleaf Town, free control, running shoes, tall grass to the north |
| 5 | Lake Verity entrance (lake water textures), from the player's in-game save on the Retroid (`notes/load_sav.py`) |
| 6 | Rival battle at "What will PIPLUP do?" (from state 3). Pound: A at t 0, 40, 60, 80 (30 fps steps) |
| 7 | Wild Starly encounter just triggered in the Lake Verity grass (from state 5): transition, intro, battle |

## Engine
Main loop (`NitroMain`, Thumb, 0x02000D90-0x02000E06; gSystem = r4 = 0x021BF67C):
```
ReadKeypadAndTouchpad ...
if (CommSys_Update()) {                         // 0x02000DA8
    RunApplication(); SysTaskManager_ExecuteTasks(main); (print)
    if (gSystem.frameCounter == 0) {            // 0x02000DC4 ldr [r4,#0x30]; 0x02000DC8 bne
        OS_WaitIrq(TRUE, OS_IE_V_BLANK);        // 0x02000DCE blx 0x020C12B4
        gSystem.vblankCounter++;                // +0x2C
    }
}
UpdateRTC; PlayTime_IncrementTimer; sub_020241CC; print tasks
OS_WaitIrq(TRUE, OS_IE_V_BLANK);                // 0x02000DEE
gSystem.vblankCounter++; gSystem.frameCounter = 0;   // 0x02000DF8 str r5,[r4,#0x30]
BrightnessController_Update; ExecScreenFade; vblankCallback; SoundSystem_Tick; postVBlank tasks
```
`gSystem.frameCounter` (+0x30) is incremented by the VBlank IRQ handler (`system.c`). So: if the step
finished inside one frame, wait one extra VBlank (30 fps); if it overran, don't (the game slows down, no
catch-up). Every application (overworld, battle, bag, party, Pokedex, Poketch, cutscenes) is run from
`RunApplication` in this same loop, so **all of the game is 30 Hz and fixed step**. Fades, brightness
and `SoundSystem_Tick` (sound fades, cries) also run once per step.

The community "gen 4 fps unlocker" (ITotalJustice, offsets by MeroMero) patches ROM offset 0x4DF8 =
0x02000DF8 `str r5,[r4,#0x30]` -> nop: frameCounter is never cleared, so the extra wait never happens.
Same effect as our code (plain 2x speed). Its other offsets (same instruction): Diamond/Pearl ROM 0x4DB0,
HeartGold/SoulSilver ROM 0x4E28 (0x02000DB0 / 0x02000E28), unverified for our dumps.

## Memory map
| Address | What it is | How it was found |
|---|---|---|
| 0x02000D90-0x02000E06 | `NitroMain` main loop (Thumb) | dis, matches pret `src/main.c` |
| 0x02000DC8 | `bne` that skips the extra VBlank wait; `E006` = always skip = 60 fps | dis + probe |
| 0x02000DF8 | `gSystem.frameCounter = 0` (once per step: hook here to count steps) | dis + probe |
| 0x020C12B4 | `OS_WaitIrq` | dis |
| 0x021BF67C | `gSystem` (+0x2C vblankCounter, +0x30 frameCounter) | r4 at 0x02000DF8 |
| 0x02101D20 | `sApplication` (+0xC current ApplicationManager) (literal at 0x02000EBC) | RunApplication 0x02000E54 |
| 0x0203CCCD | `ExecuteFieldProcesses` (field system app main, Thumb) | template.main of the top app |
| ApplicationManager | +0 template {init, main, exit, overlay}, +0x1C data | pret overlay_manager.h |
| FieldSystem | +0 processManager {parent, child}, +0x10 task (script/event), +0x68 runningFieldMap | pret + gate_probe.py |
| 0x0229F940 | FieldSystem in states 1-4 (heap, may move) | gate_probe.py |
| 0x022A1A58 | player z (fx32, 0x10000 per tile) in state 4 (MapObject, heap) | find_pos.py |
| 0x023DF0F0 | (cave) byte: 1 = this step runs at 60 (overworld) | gate.s |
| 0x02065980 | MovementAction_InitWalk (Thumb; r2 distance fx32, r3 duration), 28 callers | explorer agent |
| 0x02021E2C | Sprite_UpdateAnim (Thumb, r1 frames fx32) | explorer |
| 0x02021804 | billboard GetAndAdvanceAnim (Thumb, r1); caller Billboard_AdvanceAnim 0x02021368 | explorer |
| 0x020171CC / 0x02017204 | Easy3DAnim_UpdateLooped / Easy3DAnim_Update (Thumb, r1) | explorer |
| 0x02073AC0 | Simple3D_UpdateAnim (Thumb, r1; add at 0x02073ACC; push {r3-r6}, no lr) | explorer |
| ov5 0x021D5DEC | texture anim loop: counter [r5+0x16], duration byte at 0x021D5E0E, cmp at 0x021D5E12 | explorer |
| ov16 0x02262988 / 0x022629DC | Task_UpdateHPGauge / Task_UpdateExpGauge (SysTasks, call sites 0x022629AA / 0x02262A28) | explorer |
| ov16 0x022674F8 / 0x02267560 | Healthbox_DrawHPBar / DrawExpBar (r0 healthbox, -1 = done and final value applied) | explorer |
| ov16 0x02267EDC / 0x022680D8 | HealthBox_DrawGauge / UpdateGauge | explorer |
| ov5 0x021F18A0, 0x021F1C18 | `movs r0,#0x40` per-step rate (port halves to 0x20) | explorer |
| 0x0203D1BC / 0x020EA358 | ApplicationMain_Battle (`bl Battle_Main` at 0x0203D1BE) / gBattleApplicationTemplate | explorer |
| ApplicationManager | +0x10 execState, +0x14 procState (battle: 9 = BATTLE_STATE_MAIN), +0x18 args, +0x1C data, +0x24 child | explorer + probe |
| FieldSystem +0 | FieldProcessManager* {parent, child}: battle app = [[fs]+4] (field task stays set during battles) | probe |
| 0x0201CDD4 | SysTaskManager_ExecuteTasks (r5 = manager, callback call `ldr r1,[r0,#0x10]; blx r2` at 0x0201CDFC) | dis |
| 0x021BF67C | gSystem: +0x18 mainTaskMgr, +0x1C vBlankTaskMgr, +0x20 postVBlank, +0x24 printTaskMgr, +0x3C/0x40/0x48/0x4C pressed keys, +0x60 touchPressed | pret system.h |
| 0x02000D8C / 0x02000DFE / 0x02000E0C | main loop `bl` ReadKeypadAndTouchpad / ExecScreenFade / SoundSystem_Tick | dis |
| 0x02014638, 0x0201465C | ParticleSystem_Draw, its `blx SPLManager_Draw` (0x0209C5E0); ParticleSystem_Update via 0x020146CE | explorer |
| SPL | manager +4 activeEmitters.first; emitter +0 next, +8 particles.first, +0x14 children.first, +0x34 velocity; particle +0 next, +8 pos, +0x14 vel | pret lib/spl |
| 0x02007768 | PokemonSpriteManager_DrawSprites (sprites stride 0xAC, transforms +0x24: xCenter, +0x26 yCenter, +0x34/0x36 scale, +0x68 callback); anim tick call 0x020077FC | explorer + dis |
| ov16 0x0223CF48 | SysTask_DrawSprites (battle drawing task, whitelisted) | explorer |
| ov12 0x0221FC24 = 0x29007809 | battle_anim overlay loaded (unloaded in in-battle menus) | out/plat/ov012.bin |
| ov12 0x0221FC20 / 0x022204C4 | BattleAnimScript_WaitForDelay / Cmd_Delay (scriptDelay u8 at +0x8D) | explorer |
| 0x0201D97C / 0x02002328 | SysTask_RunTextPrinter / RenderText (delayCounter +0x2A) | explorer |
| ov5 0x021D3F10 / 0x021D3EBC | MapPropAnimationManager update (call at 0x021D1382) / MapPropAnimation_AdvanceFrame (lake water SRT anim) | ghidra + probe |
| 0x02065C64 | MovementAction_InitWalkOnSpot (duration+1 stored at 0x02065C76) | ghidra |
| 0x0200C7EC / 0x0200C8A0 | SpriteSystem_DrawSprites (SpriteList_Update 0x020219F8) / SpriteSystem_FreeSpriteManager | dis |
| 0x02005748 | Sound_PlayEffect (r0 seq: 1537 wall hit, 1619 very tall grass) | explorer |
| 0x023DF0F1-F3 | (cave) ENABLE countdown (extra writes 8), BFLAG (battle step at 60), STEP counter | battlegate.s |
More battle addresses (anim script, waits, fades, PokemonAnim): side-session notes `battle_addrs.md`.

## Code caves (free memory in use)
| Address | Purpose | Patched site |
|---|---|---|
| 0x023DF000-0x023DF053 | gate (`caves/gate.s`) | 0x02000DC4 Thumb blx |
| 0x023DF060-0x023DF0AF | anim halving entries (`caves/anim.s`): sprite 060, billboard 078, easy3d 094 | 0x02021E2E, 0x02021806, 0x020171CE |
| 0x023DF0F0 | 60 fps flag byte | |
| 0x023DF100-0x023DF1DF | `caves/overlay.s`: texture cave 100, ovpatch 11C (reached by `b` from the gate), table | ov5 0x021D5E0E (patched at runtime) |
| 0x023DF300-0x023DF337 | `caves/fastbars.s` (optional extra): hp 300, exp 308 | ov16 0x022629AA, 0x02262A28 (conditional codes) |
| 0x023DF200-0x023DF25B | `caves/anim3d.s`: Easy3DAnim_Update 200, Simple3D_UpdateAnim 228 | 0x02017204, 0x02073AC0 (ldr+bx entry hooks) |
| 0x023DF260-0x023DF2E7 | `caves/battlegate.s` (main codes, inert without the extra): battle check, BFLAG, STEP | `b` from gate.s |
| 0x023DF340-0x023DF3CF | `caves/mapprop.s` (main codes): map prop throttle 340, its ovpatch table 380 (linked from overlay.s, links on to 0x023DFC00), walk on spot 3B0 | ov5 0x021D1382 (table), 0x02065C76 |
| 0x023DF0F4 | map prop toggle byte (not written by codes) | |
| 0x023DFB60-0x023DFB7F | battle extra RLIST: sprite managers to redraw on odd steps (not written by codes) | |
| 0x023DF400-0x023DF41F | battle extra variables: saved presses, snapshot of BFLAG/STEP at step start (not written by codes) | |
| 0x023DF420-0x023DF937 | `caves/battle.s` (optional extra): fixed entry table 420-44C (444 sdraw, 448 sfree), call30, task, input, pdraw, msprite, WHITE list at the end | see build_battle.py |
| 0x023DFB00-0x023DFB47 | sprite interpolation variables (not written by codes) | |
| 0x023DFC00 | overlay patch table of the battle extra (linked from overlay.s, empty for now) | |
Free: the unallocated top of the ARM9 MAIN arena, 0x023B0ECC-0x023E0000 (arena table at 0x023FFDA0, lo/hi),
zero in states 1, 2, 4 and through a whole battle (`notes/free_ram.py`). **Not** 0x023F8A00-0x023FEFFF:
it is zero in DeSmuME but belongs to the ARM7 (MAIN_SUBPRIV arena).

## What runs per step and needs rescaling at 60
From the cybervisi0n PC port (`SIM_Config_prj_60FPSFixEnabled()` sites; pret names, CPUE addresses
still to find). Almost all are "advance by N frames" functions with one argument: halve it in a cave.
| pret function (file) | Port fix | Kind |
|---|---|---|
| `MovementAction_InitWalk` (unk_020655F4.c) | duration x2, distance /2 | overworld walking/running/cycling of every map object |
| `Sprite_UpdateAnim` (sprite.c) | frames >> 1 | every 2D cell animation (menus, battle, overworld UI) |
| `Easy3DAnim_UpdateLooped` (easy3d_object.c) | frameDelta >> 1 | looping 3D anims |
| `Simple3D_UpdateAnim` (simple3d.c) | frameDelta >> 1 | 3D model anims |
| `GetAndAdvanceAnim` (billboard.c) | numFrames >> 1 | overworld character sprites (billboards) |
| texture anim manager (overlay005/texture_resource_manager.c) | counter >> 1 | animated map textures (water, flowers) |
| ov5_021F17B8.c (two sites) | per-step rate /2 | an overworld effect |
| battle_display.c (trainer ball throw) | anim frame limit 3 -> 1 | battle intro |
| title_screen.c, choose_starter_app.c | various | title and starter choice |
The port does not touch: screen fades (`ExecScreenFade`, brightness), text printer delay (text speed),
HP/EXP bar drain, script `WaitTime`, camera moves in events, sound fades. Expect those at 2x; this is
why the plan gates 60 fps to the overworld first.

## Plan
1. States from the player (cheats off): see To do.
2. Measure the player's position per step walking/running at 30 and with the limiter (expect 2x).
3. Find the CPUE addresses of the functions above (`ghidra.py`, then match by structure/constants with
   the pret C; `MovementAction_InitWalk` is called from tables of movement actions in arm9).
4. ~~Gate~~ done: runningFieldMap and no field task (events stay at 30). Old note: events would run at 60, and so does
   the wild-battle transition (still runningFieldMap = 1): rescale their timers as found.
5. Overworld caves: walk (duration x2, distance /2), billboard anim, 3D anim, texture anim, field
   effects. Then scripts/events in the overworld (WaitTime, camera, fades) as reports come in.
6. ~~Battles at 60~~ done as a throttle (see Current status); remaining: smooth the remaining task-moved
   OAM (healthbox, ball throw), compact the codes, Retroid check. Original plan: Gate: also skip the extra wait while
   the battle app runs (field child = battle, or battle overlay 16 loaded) and set a second flag, so the
   anim caves halve there too. Universal fixes first: Sprite/3D anims (already flag-driven), battle anim
   script `BattleAnimScriptCmd_Delay` (battle_anim_system.c:832, one wait command for every move), the
   particle (SPL emitter) update, text printer delay, HP/EXP gauge (the fast-bars cave already exists:
   at 60 run it once per two steps), battle script waits. Then test common moves (Tackle, Ember, Water
   Gun, Growl/stat change, status) and fix their per-move anim tasks (~110 task starts in
   src/battle_anim/script_funcs_*.c) as they show up. Needs battle states: state 3 leads into the rival
   battle; ask the player for a wild battle and a trainer battle with several moves.
7. Later: same engine in SoulSilver (pokeheartgold) and Pearl (pokediamond); Black/White 2 is a different
   (gen 5) engine and needs its own study.

## External projects (2026-12-09)
- **ssrecomp** (ClickingMaster, SoulSilver; abandoned for pokeheartgold-single-screen; FullDex and other
  `pokemon-ds-widescreen` forks use the same idea): ARM9 statically recompiled to C++ on a patched
  melonDS 1.1. Its "60 FPS" is **interpolation in the 3D renderer**: it pairs the polygons of two
  consecutive 30 Hz frames and draws an in-between frame. Game logic stays at 30, 2D (text, menus,
  sprites) stays at 30, the picture is 1 frame late. Nothing reusable as AR codes (it lives in the
  emulator). FullDex's README shows a "60 FPS battles" cheat as a format example, but those lines are its
  built-in "Always Catch Pokemon" code (`92247612 00002801 ...`), not a frame-rate code.
- **cybervisi0n/pokeplatinum** (PC/console port on libntr): **real 60 fps logic**. Option `60Fps`
  skips the extra `OS_WaitIrq` in the main loop (exactly our 0x02000DC8), and `60FpsSpeedFix` halves the
  per-step advances listed above. Reusable: the *list of what to rescale* and the pret names, not code.
  Note: commit e1751e6af ("Simplify config calls", #58) dropped a `!` in `main.c`, so on its current main
  the 60Fps option adds the extra wait instead of removing it (30 steps with halved anims = slow motion).
- **Community**: gen 4 fps unlocker / PokeCommunity "remove the framerate limiter" / Pokemon Trash
  tutorial: all the same one-instruction patch, i.e. 2x game speed, no rescaling. No existing AR code
  for real 60 fps found for any DS Pokemon game.
- **SoulSilver ports (checked 2026-12-09): none has real 60 fps logic.** unowncollectables
  HGSS New 3DS port: its "60 fps field" is in-between 3D pictures in its own renderer (logic stays 30;
  `docs/archive/FPS60*.md` say running logic at 60 "would just make the game run twice as fast"), same
  method as the `pokeplatinum-3ds` port. WideMelon-60fps (drivegoescrazy): display doubling, logic 30.
  pokeheartgold-single-screen (ClickingMaster): no 60 fps. None translates to AR codes. Real 60 for
  SoulSilver = this game's method on pokeheartgold (same main loop, extra wait at ~0x02000E28).

## To do
- [ ] Walk/run cadence at 60: 1 extra half step per tile (run 9 frames instead of 8); tests/run.json FAILs on it
- [ ] Upload the flicker / lake / wall-bump fixes after the player's OK, then the player checks on the Retroid
- [x] Find the frame limiter
- [x] States 1-4
- [ ] Global step counter in RAM (or count hooks at 0x02000DF8 in tests)
- [x] CPUE addresses of the rescale functions
- [x] Easy3DAnim_Update, Simple3D_UpdateAnim hooks; overlay 5 patches with a load check
- [x] Overworld events: kept at 30 by the gate (task != 0)
- [ ] Verify Easy3DAnim_Update / Simple3D / scale-pulse in a scene that uses them
- [ ] Retroid check by the player (felt speed, heavy towns: Jubilife, Hearthome)
- [x] Optional fast HP/EXP bar code (user request); [x] check EXP gain (wild battle, state 7)
- [x] Optional "Battles at 60" (throttle + particle/sprite interpolation), measured on states 6, 7
- [x] Compact the codes: block writes (main 7 parts, battle extra 10)
- [x] Deliver battle extra (`codes.py xml` + push) [ ] Retroid check by the player

## Lessons for this game
1. Two `Emu` instances in one Python process: the second silently produces nothing. Run one mode per
   process (`limiter_probe.py original|patch`).
2. Travel mode (`game.json` "travel" + `play.py --travel`): the limiter code doubles the game speed, which
   is handy to reach scenes. play.py writes the "off" value back before saving a state so it stays clean.
3. `tools/asm.py` splits on `;` even inside `@` comments: never write `;` in cave comments.
4. The literal for `ldr rX,[pc,#imm]` in Thumb is at ((pc+4) & ~3) + imm: 0x02000E56 + #0x64 -> 0x02000EBC.
5. Thumb patch sites at addr % 4 == 2 need two 16-bit AR codes (type 1), not one 32-bit write.
6. Overlay code can't be patched with plain AR codes (other overlays load at the same address). The gate
   cave patches overlay 5 itself each step, only while the word is the original or patched one, and
   cleans/invalidates the cache lines. Flag-dependent entries switch back to the original at 30.
7. Functions that push no lr (push {r3-r6}) can't take a `bl` hook: use an 8-byte entry hook
   `ldr rX,[pc,#0]` + `bx rX` + literal, with rX a register the function sets later anyway.
8. Gating events (field task) to 30 removed the need to rescale fades, script waits and cameras.
9. An optional feature goes in its own `## Optional: <Name>.` group: codes.py makes it a separate cheat
   (outside the "enable all parts" set) and never cuts a part inside an open condition.
10. Code patches must not be written before the game is in RAM: melonDS may boot through the firmware
   with cheats on. Use game.json "guard" (a word of the game's own code that is never patched).
11. Pick cave memory from the game's OS arena table (0x023FFDA0: lo[9] then hi[9]; MAIN = ARM9 heap arena,
   MAIN_SUBPRIV = ARM7): use the unallocated top of MAIN (below its hi). "Zero in DeSmuME" is not enough:
   0x023FA000 was zero here but is ARM7 memory on melonDS (white screen at boot).
12. py-desmume exports the battery only as raw `.sav` (`backup.export_file("x.sav")`; `.dsv` fails). A
   Platinum in-game save takes ~1500 frames ("Saving a lot of data").
13. Frame counters that reset to 0 on the advancing step last dur+1 steps: at 60 use 2*dur+1, not 2*dur.
   Measure durations frame by frame, not with coarse samples (0.5 s sampling hid a 33 % error).
14. Battles: **throttle instead of rescale**. Running per-step logic only on even steps (with the 60 flag
   cleared) keeps every timer at its original speed at once; then make only the picture smooth
   (interpolate/extrapolate what is drawn). Hook point: the callback call in SysTaskManager_ExecuteTasks.
   Exclude the VBlank-IRQ task manager (real time) and the drawing task.
15. The main loop runs code after the gate (2nd printTaskMgr run, fades, sound): parity and flags the gate
   writes change mid-step, so snapshot them at the start of the step (input hook).
16. A per-step "enable" byte cleared by the cave fails: a step that overruns a frame can be followed by
   a gate in the same frame, before the cheat engine rewrites it. Write a countdown (8) instead.
17. Measure battles in "30 fps time" (step = 0.5 when the flag is set): independent of DeSmuME's speed,
   and event-for-event comparable with the original (`notes/battle_probe.py`).
18. Never let the AR codes write cave *variables* (the cheat engine rewrites them every frame).
19. melonDS cuts cheats over 18 lines: deliver runs of consecutive writes as AR block writes (type E,
   header + 2 words per line, about half the lines). Opt-in per game (game.json "blocks") because it
   changes the public files; the bench and `codes.py` handle it.
20. Throttling a task also throttles what it draws: OAM sprite managers drawn only inside throttled tasks
    vanish on odd steps (black pulsing). Find flicker with A-B-A frame detection (`notes/flicker.py`), not
    by looking at screenshots taken on whole steps.
21. "Something is still fast" in a scene: compare original and patch screens at the same 30 fps time
    (`notes/screen_diff.py`, one process per emulator: two `Emu` in one process crash) and hash a region
    per step. It found the lake's map prop anim that the texture-frame probe could not see.
22. Tests with a tolerance can hide systematic slowness (walk/run 1 half step per tile): check cadence
    (frames between action starts), not only the final position.
