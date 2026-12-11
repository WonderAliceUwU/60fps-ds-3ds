# Inazuma Eleven 1-2-3 (3DS) at 60 fps

Title ID `00040000000BB800`, product `CTR-P-AETJ`, internal name `BOLT123` (Level-5, 2012; the player's
copy is the Japanese game with a Spanish fan translation). One cartridge holds IE1, IE2 (both
versions) and IE3 (three versions), picked from a hexagon menu on the bottom screen.

Emulator: Azahar on the Retroid Pocket Duo, **New 3DS mode**. ROM: `roms/Inazuma Eleven 1-2-3.3ds`
(temporary copy, 2.2 GB). `code.bin` (extracted with `games3ds/tools/ctr.py code`) loads at
0x00100000: text 0x100000 (0x158FB0), rodata 0x259000, data 0x299000, bss 0x2B39A8-0x42F59C (the rest of that last page, 0x42F5A0-0x430000, is mapped and unused: flags and bench buffers go there).
Ghidra export in `out/ie123/ghidra/` (`-processor ARM:LE:32:v6 -loader-baseAddr 0x00100000`, ~5 min,
only 4379 functions found and `refs.tsv` empty: disassemble with capstone when needed).

User data on the Retroid:
- Save: `/sdcard/Azahar/sdmc/Nintendo 3DS/0.../0.../title/00040000/000bb800/data/00000001/`
  (`ina1_save.dat` = IE1, Ep. 10, 13 h; `ina2B_save.dat` = IE2 early; `Menu.sav`).
  Backup taken 2026-12-11 before any work: a local backup.
- Azahar states: `/sdcard/Azahar/states/00040000000BB800.NN.cst`. **They load on the bench as is**
  (same format and Azahar version 2127.1) when the bench runs in New 3DS mode. Copies in
  `out/ie123/cst/`: 01 = VS screen Raimon-Zeus, 08/09/10 = FF final vs Zeus (2nd half/extra time).
- No cheats file and no mod for this title yet.

## Current status
- **Where it stands (2026-12-11, end of session 2)**: patch v0 = IE1 field at 60 fps at the
  original speed (walking, followers, idle, dialogs, random encounters), gated: matches, menus,
  IE2 and IE3 stay at the original 30. Built as an Azahar mod (`notes/build_mod.py`), verified on
  the bench by booting with the mod (`notes/modboot.py`: all words load, 59/60 new images in the
  field). **Pushed to the Retroid and confirmed by the player (2026-12-11)**: open field, dialogs,
  entering buildings, talking to people all perfect at 60; matches and menus at 30 (expected, gated).
  Menus are a candidate next step after the matches (same `patch60.py` and cave space, so not in
  parallel with the match work). Details under "second session".
  Session 3 (2026-12-11, matches, part 1): **cave space solved** (`patch60.POOL` 0x231154-0x235B1C, corrected to 0x23116C in session 4,
  18.9 KB of proven-dead code.bin; `layout()` spills caves there when the text padding is full) and
  the match engine mapped (ball, players, timers, clock, touch input). No match patch yet; the built
  mod is byte-identical to v0. Details under "third session".
  Session 4 (2026-12-11, matches, part 2): **IE1 live match play at 60 on the bench** (mod v1).
  Not a DS-style rescale: the match logic still runs once per 2 VBlanks exactly as the original (AI,
  RNG, clock, duels, touch: original vs patched logic state identical frame by frame,
  `notes/matchab.py`), and the passes in between only render, with ball, players and camera shown
  at the midpoint of the last two logic updates (the renderer draws from the newest replay-ring
  entry). Bench: 60/60 new images per second in live play; duels, special moves, kick-offs stay 30.
  Mod rebuilt (`IE_MATCH60=0` rebuilds v0 byte for byte). Not yet tried on the Retroid. Details under
  "fourth session".
  IE2 field (2026-12-11, side session): **IE1 field fix ported to IE2** (`notes/ie2_field.py`, both
  IE2 versions share `ina_main2.cro`). Bench (`states/ie2field.st`): 60/60 new images per second
  walking, walk 304 vs 308 per VBlank (-1.3 %, same as IE1). Encounter timers subtract the engine
  delta like IE1 (code read, not measured: no encounters at Raimon's entrance); dialog text not
  measured (no NPC in reach). In the mod (`build_mod.py` writes `romfs/cro/ina_main2.cro` too).
  Pushed to the Retroid as `out/ie123/mod_v0_ie2/` = the confirmed v0 mod + patched ina_main2.cro
  (FIELD hook to v0's cave 0x258FCC; no match/cutscene work), so the player can test IE2. Cold boot of
  that mod reached the IE1 field fine; the IE2 field was not reached in the cold boot (menu picked IE1),
  only on the bench. User check pending. Details under "IE2 field".
- **Next steps** (one per session):
  1. Done: user tested v0 on the Retroid (field perfect). Menus run at 30 (field update stops).
  2. Open issue: field event in `loaded.st` (press A every 45 VBlanks from frame 20): after the
     dialog closes (~205 in both builds) the team gathers at the clubhouse door and vanishes at
     ~305 in the original but ~275 patched. Probably a script wait or fade counted in updates; no
     1-per-update counter was found in heap/bss/linear heap (check halfword fields of the script
     VM, or watch the NPC visibility flag). Story events on the field likely all have this.
  3. Matches, IE1: **live play done on the bench (session 4)**, not by rescaling (see "fourth
     session"). Left: (a) **user check on the Retroid** (smoothness of players/ball/camera, touch
     drag feel, duels); (b) duels, special-move cutscenes, kick-offs, throw-ins, goal scenes still
     run at 30 (gated: only the live-play branch sets FLAG); the same "logic at 30 + interpolate the
     replay-ring entry" idea could cover them only where the screen is drawn from the ring; 3D
     cutscene anims step inside the logic (delta forced to 2), so they would need their own work;
     (c) the pitch scroll moves in uneven 3/1 px steps per VBlank (camera is whole pixels, the pitch
     scrolls ~4/3 px per camera px): a sub-pixel camera would need the BG scroll path (0xAB51F0,
     0xAC18B4) to take a fractional camera.
  4. Special-move cutscenes: see 3b.
  5. IE2 field: done on the bench (see "IE2 field"); left: user check on the Retroid (walking,
     dialog text speed, random encounters outdoors). IE2 matches/menus stay 30 (gated).
     IE3 (`ina_main3ogre.cro`): same route as IE2 (instruction patterns of the IE1 sites, own map
     address from `notes/cros.py`).
- 2026-12-11, first session. Bench set up, no patch yet.
- **Bench**: `notes/ie.py` `make_emu(state, new3ds=True)` (savedir `out/ie123/save` with the player's
  save installed; Old 3DS mode fails `kernel/memory.cpp` assertion on the player's .cst states). Runs
  ~250 fps in the field. The software renderer does **not draw the player models in matches** (names,
  pitch, ball and HUD only); field characters and the 3D special-move cutscenes do render.
- **Measured pacing** (per-VBlank framebuffer changes, `notes/pace.py`; 1 = new image):
  | Scene | Top screen | Bottom screen | swap counter 0x2B3B00 |
  |---|---|---|---|
  | Overworld, walking (`walk.st`, Old 3DS) | map, rarely | **30 fps** (1010...) | +2 every 2 VBlanks |
  | Match, live play (`duel1.st`) | HUD, rarely | ~45-51/60 changes | +2 every 2 VBlanks |
  | Special-move cutscene (top screen 3D) | **30 fps** (1010...) | black | +2 every 2 VBlanks |
- **The game loop is 30 Hz everywhere**, not only in cutscenes: VBlank counter `0x2B3AFC` (+1 per
  VBlank), `0x2B3B00` / `0x2DB410` = VBlank count at the last buffer swap (+2 every 2 VBlanks), and
  `0x14AE5A8C` (linear heap) a logic update counter, +1 every 2 VBlanks in both play and cutscene.
  Display list pointers 0x2A0BB4/0x2A0BF4/... and flags 0x2B3AF4/0x2B3AF8 flip every 2 VBlanks.
- In the cutscene, animation frames advance **2.0 per update** (floats at 0x1569D420, ints at
  0x1563E4E4 in that state), others 0.5: the assets are authored in 60 fps units and the engine
  steps 2 per 30 Hz update. A 60 Hz loop would need step 1 (good sign: no interpolation needed).
- Dead ends: `cSysFPS` (RTTI "7cSysFPS", vtable 0x292068, object at heap 0x08DB9C60) is a static
  stats object; `0x330C24` is 1 in play / 2 in cutscene but forcing it to 1 changes nothing.
  0x3AC04C is the cutscene camera matrix (written by the lookAt builder at 0x148B3C, every frame).
- **Frame loop found** (code.bin, sb = 0x2DB23C):
  - `0x15C464` frame driver: spins until `nngxGetVSyncCount(0x402)` (0x1BFC84) differs from
    `[sb+0x1D4]`, calls the frame `0x14FF30`, stores the new count; also counts down a halfword at
    `[0x2DB23C+0xE8]` and when it goes negative sets `[sb+0x1E4]` = 0.
  - `0x14FF30` frame: toggles parity `[sb+0xFC]` (0x2DB338, via 0x15875C), presents the previous
    buffers (`0x104480`, skipped when `[sb+0x1E4]` == 0x402), ..., then **`bl nngxWaitVSync(0x402)`
    at 0x14FF74 unless `[sb+0x1E4]` == 0x402**. That second wait is what makes everything 30 fps.
  - `nngxWaitVSync` = 0x1BF950, GX state base 0x2B39A8 (+0x154 top VBlank count = 0x2B3AFC, +0x158
    = 0x2B3B00); interrupt callbacks at 0x10EE24/0x10EE68.
  - `[sb+0x1E4]` (0x2DB420) is always 0 in play and cutscenes. Forcing 0x402 is NOT a 60 Hz mode:
    it also skips presenting (0x104480) and the image stays at 30.
- **NOP at 0x14FF74 (`E320F000`) = 60 fps everywhere, at 2x speed** (measured on the overworld:
  every VBlank a new image and a swap; after 30 frames the team is where the original is after 60).
  Game logic is fixed-step, so a real 60 needs the DS-style rescale, or a gate that only drops the
  wait during cutscenes and halves the cutscene steps (cutscene anims step 2.0 per update in 60 fps
  units, so 1.0 per update at 60 is the natural value).
- Live match play is **30 fps too**: `notes/matchdiff.py duel1.st 16 60` shows the whole pitch
  (bottom screen) redrawn only on swap VBlanks; the extra "changes" counted earlier were a single
  pixel at (359,0). So the whole game is 30 fps; the player had felt it as fluid.
- **2026-12-11, user decision: make the WHOLE game 60 fps** (overworld, matches, cutscenes), not only
  the special-move cutscenes. Be careful with:
  - random encounter logic (encounter chance / step counters must not double; same rate per
    distance walked and per real second as the original),
  - controlling the players inside matches (touch/stylus input, response). The player says vanilla
    controls never felt 100% responsive; check whether input is read once per update and whether
    any input timer/window counts in updates (it must last the same real time at 60).
- Plan for the next session:
  1. Base: NOP `0x14FF74` (or a gated cave: drop the wait only in scenes already rescaled, keep 30
     elsewhere, like WoS's gated limiter). Delivery as an Azahar mod (`code.ips`, see ORAS
     `notes/build_mod.py`) since code.bin hooks don't work as plain Gateway cheats on the JIT.
  2. Find where the engine steps time: cutscene anims step 2.0 per update in 60 fps units, so there
     is likely a global "frames per update" (2) somewhere; if one value drives anims, camera and
     movement, setting it to 1 may fix most systems at once (check this FIRST, before per-system work).
  3. Per system, measure with the bench (`axis: steps` idea: original update k vs patched update 2k):
     overworld walk/run, NPCs, encounter counter, match player/ball movement, match clock, AI,
     duel timing windows, cutscenes, menus/text, sound sync.
  4. Code that lives in CROs (0xAF58DC wrote a cutscene anim int): list loaded CROs like ORAS.

- **2026-12-11, second session (60 fps work).**
  - **Each game is a CRO**: romfs `/cro/ina_main1.cro` (IE1, 0x202000), `ina_main2.cro` (IE2),
    `ina_main3ogre.cro` (IE3), `ina_menu.cro` (hexagon menu). Loaded IE1 maps at **0x00A89000**
    (header magic "FIXD", code 0xA89180+0x1B2E80), same address in Old/New 3DS states. It is the DS
    game ported (NNS names, `fx32` 20.12 fixed point everywhere, DS paths `/data_iz/...`). IE2/IE3
    need their own patches. `notes/cros.py <state>` lists loaded CROs; `notes/cdis.py` disassembles
    code.bin and a dump of ina_main1 (`out/ie123/ina_main1.mem`, made from `auto/00300.st`).
  - **Engine delta**: `ina_main1` main loop (0xC18B70..) stores `[0x08609B80]` = VBlanks since the
    last update (`nngxGetVSyncCount` via thunk 0xA8A980). Normally 2, 3-6 on load hitches. At
    0xC18BDC: `if delta <= 1` it calls the old DS `OS_WaitVBlankIntr` (thunk 0xA892A8 -> code.bin
    0x14A8AC = `bx lr`, a stub) and sets delta += 1. So with the NOP at 0x14FF74 delta is still 2:
    that is the 2x speed. **Patch 0xC18BE4 `bhi` -> `b` (0x8A00003D -> 0xEA00003D)** lets delta be 1.
  - Systems that scale by delta are already right at 60 with delta 1: the 3D anim players
    (0xB3F598 / 0xA8EB3C / 0xC177BC `frame += speed * steps`, steps = delta), cutscene anims.
  - Most game logic is **fixed-step per update** (the DS code). Some systems have their own
    "steps" value: the field system stores `[field+0x1888] = delta > 0 ? 2 : 0` at 0xAD90FC
    (`movgt r0,#2`), and walking speed = `[obj+0x9C] * steps`, capped by (distance to the
    look-ahead target - 0x11) at 0xAD87FC. Patch: 0xAD90FC `movgt r0,#1` (0xC3A00001) and the cap
    halved (0xAD87FC `cmp r6,r0,asr #1` = 0xE15600C0, 0xAD8800 `movgt r6,r0,asr #1` = 0xC1A060C0).
    Measured (`walk.st`, RIGHT then UP, `notes/trace.py`): player 304 per VBlank vs 308 original
    (-1.3 %); the start ramp (+100..320 per update) is still 2x faster (a few frames).
  - The match engine is fixed-step: per-update counters 0x8622C60/0x8622D24/0x8622D28 (+1) and
    0x8639EE0 (+12) run 2x with the patch.
  - 50 places in ina_main1 load the delta address (literal 0x08609B80): candidates for the other
    "steps" values.
  - Cave space: code.bin text has only 0x50 bytes of padding (0x258FB0-0x259000); no zero runs in
    text or ina_main1. Today's caves use 0x34 of it. More caves will need dead code or a bigger CRO.
  - **Patch v0 = gated limiter** (`notes/patch60.py`, single source; `apply(emu)` for the bench):
    GATE hook at 0x14FF74 skips the second VSync wait while FLAG (0x42F5A0, free bss tail) > 0 and
    decrements it; the FIELD cave (0xAD90FC `blgt`, from the CRO into code.bin) sets steps = 1 and
    FLAG = 2. So the IE1 field (walking, idle, dialogs on the field) runs at 60 and everything else
    (matches, menus, IE2/IE3, loading) keeps the original 30 by itself. Measured: field 60/60 new
    images per second (`notes/pace60.py walk.st 120 RIGHT --old`); `zeus_play.st` match counters
    identical to the original frame by frame.
  - **Random encounters are already real time**: CSubPlayScreenEncount (0xB93780, object e.g.
    0x15646FD0 in walk.st) keeps two timers `[+0xE0]` (roll timer, reset to
    `RPG_ENCOUNT_TIME*2` or random) and `[+0xE4]` (`RPG_ENCOUNT_TIME*30`), both decremented by the
    engine delta `[0x08609B80]` (x2/x4 with some abilities) while walking; when +0xE0 < 0 it rolls
    `rand(100) < rate`. With delta = 1 at 60 they drop 1 per VBlank in both builds (measured,
    `trace.py walk.st ... 0x156470B0 0x156470B4`): same rate per second and per distance. No patch.
  - Field dialog text prints at the same speed (5 chars per 10 VBlanks in both); the patched box
    starts ~4 VBlanks earlier (input read every VBlank).
  - Followers walk on a distance-based position trail (0xB4CF94, ring of 96 at field+0x13C0, index
    at 0x149C0F6C): fine at 60.
  - Mod: `notes/build_mod.py [--push]` writes `out/ie123/mod/00040000000BB800/` (exefs/code.ips +
    romfs/cro/ina_main1.cro). `notes/modboot.py "<drive script>" [state]` boots it in
    `out/ie123/modtest/save` and reports whether each patched word is in RAM: all words load
    (code.ips and the romfs CRO override both work).
  - Bench tools added: `notes/ab.py` (original vs patched sheet, default patch `ab.P60`),
    `notes/trace.py` (original vs patched RAM words per frame, key ranges "KEY@a-b;..."),
    `notes/hook.py callers <state> <skip> <func> <frames> [reg]` (LR + register logger cave in
    the text padding, buffer at 0x415E00), `notes/watchk.py` (watchpoint with held keys),
    `notes/findpos.py` (monotonic words while walking).

- **2026-12-11, third session (matches, part 1: cave space and match map).**
  - Cave space: `notes/deadcode.py` lists functions (push-prologue, extended back over leaf preambles
    that fall into them) with no branch/adr/pointer reference from code.bin, ina_main1 (relocated
    dump + runtime data segment 0x86097A0) or static.crs exports (1129 code.bin functions are exported
    to the CROs by name, so they are never dead). ina_main1 has almost none (0x31C bytes): the first
    scan without the preamble rule found 233 "dead" functions, 70 of which ran. code.bin: 110.
    `notes/execwatch.py` (from a state) and `notes/execboot.py` (from power-on, A every 60 frames:
    reaches the IE3 new-game name entry) turn every candidate's first word into `bl TRAP` (TRAP at
    0x258FF0 stores LR at 0x42FF00 and spins) and loop until clean. Hits are in
    `out/ie123/exec_hits2*.txt` (25 code.bin functions ran: boot, menu, field). Clean runs: boot to
    IE3 name entry (2400 frames), menu, walk/loaded/t2/enc (Old 3DS), match0/match1, zeus_play,
    zeus_ko, duel1, duel2, auto/00300 + 00900 (cutscenes), auto/03000. Biggest surviving block:
    **0x231154-0x235B1C (0x49C8 bytes)** = `patch60.POOL`. **Wrong start, fixed in session 4:
    0x231154-0x23116B is the literal pool of the live function before it (loaded by 0x230D80..0x230EB4,
    runs at boot); POOL is 0x23116C-0x235B1C.** The preamble rule extended the first dead function
    back over that pool; bench tests from states never ran that function, the mod boot crashed. Bench check: all current caves moved to
    POOL still give the field 60 swaps per 60 VBlanks with FLAG = 2.
  - Match map (zeus_play.st): match process 0xB84FCC -> 0xB7B3AC (state byte [proc+0xC]; live play
    = 0xB7BAB4 branch: 0xB37768 manager update, 0xA97B80, 0xB63894). Manager object 0x0862210C is
    huge (fields past +0x15593). Ball = 0x863AD60 (update 0xA9F2E4, a manager method; r4 = ball;
    ball physics controller at [manager+0xB3C] with vtable methods +0x18..+0x28; +0x28 = setter
    0xC19798 that copies pos to prev at +0xC; 0xC19258 clamps to the pitch). Positions fx32 x, y,
    height at +0, +4, +8. Players follow at stride 0x188 (timer list in "Next steps" 3c).
  - Counter scan (±1 per update, 20 updates of zeus_play, 0x8600000-0x8660000): 3 match counters
    and ~18 per-player halfwords/words; per-player ones share code sites, so the timer patch count
    is probably tens of sites, not hundreds.

- **2026-12-11, fourth session (matches, part 2: IE1 live play at 60).**
  - Why not the planned rescale: the match is a whole DS soccer engine (22 players with steering,
    accel, turn blending, AI rolls per update, sprite anims, timers, touch path following, duels).
    Halving speeds would change AI/RNG rates and every "updates until X" prediction. Instead
    (like `fof`): **logic at 30, render at 60 with interpolation**.
  - Match process update 0xB84FCC: `bl 0xB7B3AC` (all match logic) at 0xB84FF4, then render pass
    0xB79FA4 (sprite manager 0xB383B8, ring readers, camera -> BG), then, only if the logic returned
    nonzero, tail call 0xA9B890 (more per-update player logic). 0xB85718, 0xB4DD38, 0xB7B0E8, 0xB7BD30
    also run every pass; no RAM in 0x8600000-0x8660000 changes on skipped passes (`notes/skipchg.py`).
  - **The renderer draws from the replay ring** (0xB63894 records every update; manager 0x0862210C:
    +0xC1C newest index, +0xC18 count (max 90), +0xC20 replay offset; ball records 0x2C bytes at
    +0xEF4 (+0 x, +4 y, +8 height, +0xC/+0x10 = ball+0x18/+0x1C, +0x14 = ball+0x30 height copy,
    +0x22 spin u16, ...), player records 0x28 bytes at +0x1E6C + (index*22 + i)*0x28 = copy of
    player+0xC0..+0xE8; flags 8 bytes at +0xC24). Readers every pass: 0xB58608 (x110 = 22 x 5),
    0xAC1058/0xAC10B4/0xAC10DC (x22), 0xAC11xx (ball sprite path 0xAC0B30 -> camera 0xB58C68).
    Ball entry for display: 0xB668BC(mgr, 1).
  - Camera: **0x08609BA8 / 0x08609BAC** (ints, pixels; screen = (world fx32 >> 12) - camera), written by
    the logic at 0xAC6ED0 (end of 0xB7B3AC). The pitch scroll follows it at ~4/3 px per px.
  - Players: 22 objects from the list at [manager+0xB40]+8 (0x863ADC0 + k*0x188, one gap), the ball
    0x863AD60 is not in that list. Fields: +0xC0 x, +0xC4 y, +0xC8 height, +0xCC/+0xD0 sprite anim
    counter/frame (fx32, -= step per call of 0xAE9F94), +0xD8 facing u16, +0xDB dir 0-7, +0xDE kind,
    +0xF8 speed, +0xFC state u16, +0x100 timer. Movement: 0xAB0328 -> 0xA94E18 (speed toward
    0xAA392C target, accel >= 0x266/0x1000 of max 0xB6A370, heading blended with sin/cos table
    0x27B822, new pos = old + speed*sin/cos at 0xA95680).
  - Sprite anims (0xB383B8, from the render pass with r1 = "logic ran") step by [obj+0xFC] = engine
    delta when the logic ran, else 0 (0xB38408/0xB38460): at 60 they must get the flag on skipped
    passes too (SPRITES hook) or they run at half speed. They now advance 1 per VBlank; frames with an
    odd duration end 1 VBlank earlier than the original's 2-step rounding (authored 60 fps timing).
  - Input: keys/touch are read and dispatched to handler objects inside the main loop
    (0xC17E40-0xC1808C, skipped natively when r4 != 0), before the delta (0xC18B80). Dispatching on
    every pass made the logic see touches/presses 1 update earlier or differently; skipping that
    block on passes whose logic will be skipped (INPUT) makes the logic's input identical.
  - **Patch (patch60.py, MATCH60, default on)**, all in IE1:
    - MATCH 0xB7BB24 (nop at the end of the live-play branch): FLAG = 2 (this scene runs at 60).
    - LOGIC 0xB84FF4: ACC (0x42F5A4) += delta; < 2 -> skip the logic (return 0, SKIP 0x42F5A8 = 1);
      else run 0xB7B3AC with the delta seen as 2, then if the real delta was 1 and a ring entry was
      recorded: newest ring entry (ball x/y/h/h2/spin, players x/y/h/facing) and camera = midpoint
      of the last two updates, true values in SAVE (0x42FA10, layout `S_*` in patch60). Positions
      that jump 64+ px between updates are not interpolated. NEXT (0x42F5AC) = 1 when live play ran.
    - PASS 0xC18B80 (each main-loop pass, before the delta): put the true values back (so midpoints
      never stay on screen when the match process stops, and never reach the logic).
    - INPUT 0xC17E68 (`cmp r4, #0`): skip reading/dispatching input when NEXT is set (and clear it).
    - SPRITES 0xB7A030: the sprite manager's "logic ran" argument |= SKIP.
    - Display order: run pass = midpoint(k-1, k), skipped pass = k: everything moves every VBlank,
      one VBlank behind the logic. Pitch scroll steps are uneven (3/1 px) because the camera is
      whole pixels.
  - Validation (bench): VALIDATION

- **IE2 field (side session, 2026-12-11).** `ina_main2.cro` maps at **0x009EC000** (size 0x29F000,
  so it overlaps IE1's 0xA89000 range: IE1 words must never be written into an IE2 state or CRO and
  vice versa; `ie2_field.apply()` writes only patch60's code.bin words plus the IE2 words). Same DS
  engine; the IE1 sites were found in the CRO file by exact instruction sequences:
  main-loop clamp `ldr r0,[r5]; cmp r0,#1; bhi` at **0xBF3DE0** (delta word **0x08566468**), field
  update `movgt r0,#2` at **0xA4366C** (steps at field+0x18E8, IE1 +0x1888), walk cap
  `cmp r6,r0; movgt r6,r0` after `sub r0,#0x11; cmp r0,#0x11` at **0xA432B4/0xA432B8** (IE1 shape)
  and a second IE2-only walk path at **0xA42A50/0xA42A54** (same steps word; both halved). The FIELD
  hook is a `blgt` from ina_main2 to the existing code.bin FIELD cave (0x258FCC): no new cave space.
  Encounter timers (+0xE0/+0xE4, IE2 code 0xB376AC..0xB377B0) subtract `[0x08566468]` like IE1.
  Player x/y in `ie2field.st`: 0x149C4A40 / 0x149C4A48 (fx32).
  `notes/ie2_field.py pace <state> <n> <keys> [--old] [--orig]` = pace60 for IE2.

## States (`states/`, not in git, cheats off)
| State | Where |
|---|---|
| `boot1500.st`, `menu.st` | Old 3DS: opening / game selection menu |
| `loaded.st`, `t2.st`, `walk.st` | Old 3DS: IE1 overworld, clubhouse area (`walk.st` near Raimon's field) |
| `enc.st`, `match0.st`, `match1.st` | Old 3DS: random encounter "Pies ligeros" (pre-match / kick-off) |
| `zeus_ko.st`, `zeus_play.st` | New 3DS: from `.09.cst`, extra-time kick-off / just started |
| `duel1.st`, `duel2.st` | New 3DS: duel Axel vs Ares (command prompt) |
| `ie2field.st` | Old 3DS: IE2 (Ventisca) field, Raimon's entrance, from `menu.st` + the player's IE2 save |

Code patches on the bench: `notes/patchpace.py <state> <n> <keys> 0xADDR=0xWORD [--old] [--shot tag]`
writes them right after load_state (before the JIT compiles them).
`out/ie123/auto/00300.st` (tackle "Entrada tormenta" cutscene starts ~60 frames in) and `00900.st`
(shot "Disparo con rebotes" ~40 frames in) come from `notes/autoplay.py duel1.st 6000`.

## Tools (notes/)
- `drive.py <state|boot> <out|-> "<KEYS*n,mash:K:n,touch:X:Y*n>" [shot_every]` (env OLD3DS=1 for
  the Old 3DS states). Touch coordinates are bottom-screen pixels (320x240).
- `encounter.py` random-walk until the screen changes; `autoplay.py` lets a match run tapping the
  left command button every 90 frames and saves a state every 300 frames.
- `deadcode.py [code|m1]` static dead-code candidates; `execwatch.py <state> <n> <keys|tap>` /
  `execboot.py <n> [--a-every N]` runtime traps on them (`sweep()` loops until clean).
- Matches (session 4): `matchab.py <state> <frames> "<a-b:touch:X:Y[:X2:Y2];a-b:KEYS>"` original vs
  patched match logic state (counters, ball, 22 players, camera) frame by frame, `SHOW=<col>` prints a
  column; `pacetap.py <state> <frames>` new images per second while the match plays itself;
  `skipchg.py <state> <from> <to>` RAM changed on skipped passes; `ramcmp.py <state> <frames>` whole
  RAM range original vs patched; `mscan.py <state> <updates>` per-update counters grouped by player;
  `corr.py <state> <addr> [n] [--tol t]` RAM words that follow a value linearly (render copies).
  `IE_MATCH60=0` in the environment = patch v0 (field only) for every tool and `build_mod.py`.
- `pace.py <state> <n>` per-frame change pattern of both screens; `force.py` same with a word
  forced; `diff12.py dump|cmp` snapshots of bss + heap + linear heap; `watch.py` debug-core
  watchpoint; `fpsobj.py` cSysFPS dump.

## Lessons
- IE 1-2-3 is three DS games ported as CROs over a small code.bin "DS platform" layer. The DS
  `OS_WaitVBlankIntr` became a stub (code.bin 0x14A8AC `bx lr`), so the old "delta <= 1 -> wait and
  add 1" in the main loop no longer waits: it only fakes delta = 2. Look for that kind of leftover
  before assuming a frame limiter is gone.
- Hook-logging caves (`notes/hook.py callers`) answer "who calls this with what" in one run; the
  debug-core watchpoint's `lr` is often stale for leaf stores, the cave's LR never is.
- A `bl` from a CRO into a code.bin cave works (same as ORAS), and patched CRO files in
  `load/mods/<tid>/romfs/cro/` are picked up by Azahar.
- `findpos.py`-style scans (monotonic words while walking) found the player in one run; then a
  watchpoint and three disassemblies led to the field's own "steps" multiplier.
- Don't import another game's `notes/` modules (ORAS `build_mod` imports its own `patch60`, which
  then shadows this game's): copy the helper instead.
- `emu3ds` cached the first code page as `code-<tid>.page` reading the title ID from 0x118 of the CCI
  (always zero), so every game shared ORAS's page and the page-table search failed. Fixed: NCSD media
  ID at 0x108.
- Random encounters only happen outdoors (user tip): `encounter.py` found one in ~2700 frames.
- The AI plays matches by itself; Zeus shoots and tackles with special moves, so cutscene states can
  come from `autoplay.py` without driving the touch screen.
- "Unreferenced" is not "dead": in ina_main1 most such functions are entered through a short leaf
  preamble before their `push` (callers branch to the preamble), and code.bin functions are reached
  by name through static.crs exports. Extend functions back to the previous return and include the
  export table, then prove at runtime with traps from power-on (states miss boot-only code).
- Instruction fetches are not seen by the debug core's memory watchpoints; to prove code never runs,
  trap the entry words (`bl TRAP`, LR logged) and re-run excluding hits.
- A fixed-step DS game whose renderer reads a per-update snapshot (here the replay ring) can go to 60
  without touching the logic: run the logic every 2 VBlanks, and on the passes in between only
  render, with the snapshot's positions set to the midpoint of the last two (restored before
  anything else runs). Logic stays bit-identical to the original, so A/B tests are exact.
- To find what the renderer reads: skip the logic on alternate passes, then watch reads (debug core)
  of the logic objects on a skipped pass: nothing read them, the ring was read 443 times.
- Everything that runs per main-loop pass outside the logic must be checked: here input dispatch
  (made presses land an update early) and the sprite manager's "logic ran" flag (anims at half speed).
- A "dead" block must not start right after a live function's return: what follows `pop {..pc}` is
  usually that function's literal pool. Check every `ldr [pc, #]` target from outside the block
  (session 4: the first 0x18 bytes of POOL were live constants, the mod crashed at boot) and always
  boot the built mod (`modboot.py`), bench `apply()` from states does not exercise boot code.
- Porting between the IE CROs: exact instruction sequences of 2-3 words (with literal offsets and
  branch targets left out) find the same sites in another game's CRO in seconds; then read the
  map address from a state (`cros.py`) before writing words, because the CROs overlap in memory.
- Don't put ";" in cave comments: `hook.assemble` splits lines on ";" (use "," or "@" only).
