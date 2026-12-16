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
- Spanish translation (github.com/luishidalgoa/inazuma-eleven-123-spanish), **selective by the
  player's choice: Spanish text and subtitled in-game cutscenes, Japanese voices and Japanese
  openings**. The .3ds on the Retroid has an older one baked in (v3.0/v3.1 CROs; its archive.fa = that
  version with the `op00*` openings Japanese). Since 2026-12-15 **v3.2 is layered on top as a mod**:
  `notes/translation.py <japanese.3ds> <pack-1.0>` applies only archive.fa, the 4 CROs and
  `import/sItxInazuma1.itx` (no `sound/` files = no dub) and puts the Japanese `movie/op00*.moflex` and
  `movie/txt/op00*.dat` back inside archive.fa, plus the Japanese `movie/logo_l5.moflex` (v3.2's adds
  a translation notice + credits screen after the logo, ~10 s; the player asked to drop them) (Level-5 "B123" container, parser in that script);
  output `out/ie123/translation/romfs/`, pushed once with `--push` into `load/mods/<tid>/romfs/`.
  `build_mod.py` takes ina_main1/2.cro from that layer when it exists (all patched words matched v3.2
  unchanged), `--push` no longer deletes the whole mod folder (only `exefs/` and our files), and
  `install()` links the layer for bench boots. Needs the untranslated Japanese decrypted dump
  (player's, kept outside the repo) and `xdelta3` (brew). Pre-v3.2 mod kept in `out/ie123/mod_pre_v32/`.
  Pushed 2026-12-15 (bench cold boot: all mod words, 60/60 swaps, Spanish text); player check pending.
  **Boot opening (2026-12-15)**: the first opening is `movie/OP.moflex` (plays by itself after the
  Level-5 logo, ~VBlank 900 of a cold boot; identical in v3.2 and the Japanese dump). Its song credits are not
  in the video: they are the bottom-screen picture `menu/data_replace/title_movie_bg/ie99_title_movie_bg_b01.lzs`,
  which v3.2 (and v3.1 on the Retroid's ROM, byte-identical) redraws in Spanish ("Tema del opening, «¡Qué
  bien!»"). Japanese vs Spanish picture compared (`out/ie123/abshot/op_title_bg_before_after.png`, VBlank 1000):
  **the player chose to keep it Spanish**, so it is not in KEEP_JP (the video is the same file either way).
  `translation.py <jp.3ds> --keep-jp` re-applies the KEEP_JP files to the existing layer in place (no pack
  needed, the font fix untouched, idempotent). Other v3.2 changes left translated on purpose: the
  credits roll `menu/data_replace/staff_credit/*`, `menu/title.arc`, in-game cutscene `.dat` subtitles.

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
  Session 5 (2026-12-11, special-move cutscenes): **IE1 special-move 3D cutscenes at real 60 Hz logic**
  on top of the field-only build (`IE_MATCH60=0`, the one on the Retroid). No interpolation: the
  Event3D screen's managers step by the engine delta; the patch only opens the gate while the
  special move's animation plays, and keeps the match clock at 1 tick per 2 VBlanks. Loading stays
  at 30 (it advances per main-loop pass). Bench: 60/60 images, picture matching the original within
  2 VBlanks, clock identical during the 60 part; total length 5-10 VBlanks shorter (of ~380-430)
  because of exit drift in the event scripts. Live play, field unchanged. Mod built, cold boot passes.
  The MATCH60 midpoint mode is dropped (black screen at cold boot, POOL). Details under "fifth session".
  Session 6 (2026-12-11, live play at real 60 Hz, in progress): **cave space inside ina_main1** by packing
  functions in place (`notes/compact.py`, no POOL); **LIVE60**: the match logic runs every VBlank in live
  play with the clock, per-player timers and movement (players, ball) rescaled; bench: clock identical,
  ball path identical for ~85 VBlanks, players' distance per second within 1 % over 4 s. RNG rolls and a
  few counters still per update (2x). Cold boot reaches a random-encounter match. **LIVE60 tested on
  device 2026-12-12 (build 00:51): boots and plays well** ("que gusto es jugar así"). Fallback build
  without LIVE60: `out/ie123/mod_safe`.
  Details under "sixth session".
  Session 7 (2026-12-12): **IE1 duels at real 60 Hz** (DUEL, R_B4DD38) and **AI decision rate fixed** (THINK,
  replaces the 6b R_AABFE4 gate and the [mgr+0xB54] 10 -> 20 word). Bench: duel intro 13 vs 14 VBlanks, prompt
  at 60/60, special-move path (prompt -> state 5 -> Event3D) within 2 VBlanks; AI thinks identical to the
  original for the first 240 VBlanks. Cold boot to an encounter mini-match passes. **IE2 matches not started**:
  no IE2 match state on the bench at first; later the same day bench IE2 match states were made from a new
  save and the IE2 match engine was mapped (hand-over in "seventh session, part 2"). Not pushed (the parent session
  pushes), nothing committed. Details under "seventh session".
  Session 8 (2026-12-13): **IE2 matches at real 60 Hz** (`notes/ie2_match.py`, in the mod): live play, duels and
  special-move cutscenes, port of LIVE/DUEL/DEC/TICK/TAIL/banners/THINK/DEC_SITES/STEP2/EVENT3D with caves in
  ina_main2 freed by `compact.py` (CRO 2). Bench (`ie2_duel.st`): clock identical, players walked 10.0 vs 10.4 px
  in 120 VBlanks, position gap 0.3 px; duel phases within 1 VBlank, prompt at 60; Event3D at 60 and 7 VBlanks
  shorter (same exit drift as IE1). Cold boot of the built mod to an IE2 encounter: all 1897 ina_main2 words
  "mod", 1050 match updates at 60 Hz, 60/60 swaps. Not pushed, not committed. Details under "eighth session".
  Session 9 (2026-12-13): **IE2 goal celebration fixed** (player report): end countdown of the states that share
  the live branch now subtracts DEC, in IE2 and IE1. Details under "ninth session".
  Session 10 (2026-12-13): **IE1 and IE2 menus at 60** (pause menu, its submenus, team/special-move/item/save...
  screens): hook on the adventure screen-manager dispatcher with a whitelist of main-screen vtables; menu
  animations already step by the engine delta. **Button auto-repeat made real-time** (it counted updates: 2x at 60).
  Title screens, the hexagon game selector and the pre-match/pre-duel scenes are NOT done (analysis and hand-over
  in "tenth session"). Mod built, cold boots checked. Not pushed, not committed.
  Session 11 (2026-12-13): **hexagon game selector and IE1/IE2 title screens at 60** (HEX60 code.bin, TITLE60 in
  patch60.py / ie2_match.py): bench 1:1 with the original timelines, 2x images/swaps; mod rebuilt, cold boots IE1
  and IE2 checked (see "eleventh session"). Pre-match/pre-duel scenes mapped, left at 30 (nothing visible to gain in
  the dialog; the panel/banner/buttons need a LIVE-style port: "eleventh session, part 2"). Not committed.
  Session 12 (2026-12-14, player report after playing IE2 at 60): **story-event pacing fixed** (IE2 and IE1):
  (1) event walkers whose first step slid along an obstacle were taken as "stuck" and their scripted walk ended at
  once (the team stood still, then the script hid them: "too far apart", "team suddenly disappears"): the actor move
  check compares a per-update step length, now doubled at 60 (IE2 0xAE34D8, IE1 0xB4D5C8); (2) the screen fader steps
  once per update, so every fade in the field/story scenes ran 2x: FADE60 skips it on odd VBlanks while the engine
  delta is 1 (hooks TFADE + AFADE in both games). IE2 pre-match stadium flyover and goal shot now at 60 (CAM3D:
  EVENT3D gate keyed on the camera anim), its conversation stays at 30; story script VM at 30 Hz with a doubled delta
  in both games (VM30: scenes no longer run ahead of the original, except map loads and the message window opening); the special-move clash left open. Mod
  built, cold-booted (IE1, IE2) and pushed to the Retroid; not committed. Details in "twelfth session".
  Session 13 (2026-12-15): **regression fixed**: IE2 special moves froze between animations (VM30 stepped the match's
  special-move script at 30); VM30 now applies only in the adventure phase. Details in "thirteenth session".
  Duel text (2026-12-15, side session): **duel panel names and condition text fit** with the v3.2 translation (its
  known defect "el duelo sigue recortando los nombres"), IE1 and IE2: TEXTW (proportional advance for Latin text in
  fixed-pitch boxes) + NAMEK (small font for the two team names). Bench before/after on `enc.st` (IE1) and
  `out/ie123/ie2_enc.st` (IE2). Pushed 2026-12-15 20:58 (md5 checked). **IE1 fixed with the v3.2 CROs** (cold boot
  to a duel: "Magos del machaque" fits). **IE2 NOT fixed with v3.2**: v3.2 rewrote IE2's layout loop (its own caves),
  so TEXTW's site is never reached; the IE2 hooks are inert there (bench fix only on the old v3.1 CRO). Next: redo
  IE2 on the v3.2 code. Details in "duel text". Player check of IE1 pending.
  **IE2 duel text with v3.2 fixed (2026-12-15, second side session)**: v3.2's text mode draws each glyph at its
  absolute x/y while the panel draws every glyph's sprite slot at its grid origin (+10 px per letter, names past 14
  glyphs one line down). CELL/GAP/CONDK + PANEL in `ie2_match.py`, only for the panel's three calls. Bench
  `ie2modenc.st`: "Raimon", "Los Plantaplanchas" on one line, "¡Mete el primer gol!" with natural spacing. Details in
  "duel text", "IE2 v3.2 fix".
  **Status/pause-menu letter gaps (player report 2026-12-15 22:00), measured 2026-12-16**: the screenshots are IE2; the
  gaps come from v3.2's font data (word-piece ligature glyphs with blank columns inside, fixed cells and wrong charW for
  its codes >= 0x88, digit left bearings), not from the mod's layout code. No code change kept. **Font fix done
  2026-12-16 outside the repo** (`../ie123-traduccion-fixes/`, README "Sesión 3"; `fixfonts.py` -> `bcfnt.respace`):
  pixel-only, FONT12 only. It squeezes the inner holes of v3.2's word pieces and centres the fullwidth '1'. That fixes
  the menu labels and "219P"/"1746P"; "Sis tema" (a gap between two pieces) and the status names ("Mar k", FONT8
  layout) are left as they are. archive.fa is rewritten but not yet on the Retroid.
  **Follow-up 2026-12-16 (code, not built/pushed)**: FLOOR hook (IE2 0xA1FC50/0xA1FC68, IE1 0xAB856C/0xAB8584, `bl`
  over the two `vcvt.s32.f32` of the slot-relative draw position, FPSCR RMode toward minus infinity for one `vcvtr`)
  levels "Arietes Maníacos" (the glyphs past slot 14 no longer land 1 px lower) and evens 1 px jitter where v3.2
  text runs past its slots (`out/ie123/abshot/ie2v32_status_floor.png`: IE2 before/after, IE1 with the patch).
  LIGW tried again with v3.2's FONT8 widths and bearings made Latin-like (`bcfnt.fix_widths`, not wired in
  fixfonts.py): "Kevin"/"Tod" right, "Jack" still "Ja dk" (`ie2v32_status_ligw_try2.png`); hook left commented out,
  so the names stay as v3.2 has them. "Sis tema": three font variants tried (piece advance = ink end, = ink end + 1,
  ink centred in the advance); none fixes it without breaking "Inventario"/"Estrategias": the menu writer's x is not
  a plain sum of charW. Left as is. IE2 title-menu aliasing (player report, 2026-12-16): not a font and not v3.2: a 1-bit-alpha picture
  (`btn_font` texture in `inazuma2/data_iz/a_title/title_b.arc`), identical in v3.1. Redrawn smooth outside the repo
  (`../ie123-traduccion-fixes/`, README "Sesión 4", `tools/titlemenu.py`). Details in "duel text", "Player
  report 2026-12-15 22:00".
- **Next steps** (one per session):
  0. **User test on the Retroid, 2026-12-13** (mod pushed 2026-12-13 09:51: IE1 complete + IE2 matches):
     - IE2 matches look and play fine (live play, duels, special moves).
     - **Bug, IE2: the celebration after a goal ran too fast. FIXED on the bench in session 9** (see "ninth
       session"): state 0x2B shares the live branch and ends on a per-update countdown [proc+0x10]; now DEC.
       State: `out/ie123/cst/ie2_celebration_mod60.cst` (Retroid slot 02), saved with the mod active (A/B method
       in "ninth session"). Player check of the new build on the Retroid pending; IE1 got the same fix, unmeasured.
     - At 30 (not done yet, recorded for later):
       IE1 pause menu; IE1 and IE2 dialogs and scenes before a match or duel; IE2 menus other than the pause
       menu. **The IE2 pause menu already runs at 60** (unlike IE1's), which is a lead for the IE1 pause menu.
       **Session 10**: IE1/IE2 menus done (player check pending). Still at 30: pre-match/pre-duel scenes, the IE1/IE2
       title screens and the hexagon game selector (player asked for these two too, 2026-12-13). Next sessions,
       one each, from the hand-over in "tenth session".
     **After session 8**: the player tries IE2 matches on the Retroid (live play feel, duels, special moves).
     Open in IE2: ball object not found for the A/B (`matchab.py` IE2 columns have no ball), IE2 clock 0x8593A88
     stays 0 in the "first goal" mini-match (no clock there, same in the original), walked +4 % vs IE1's ~1 %
     (not chased), `compact_check.py` not ported to IE2 (the A/B and the cold boot exercise the packed functions).
     **After session 7**: (a) the player tries duels and the AI feel on the Retroid (build from `build_mod.py`);
     (b) IE2 matches and duels: states and the first address map are ready ("seventh session, part 2",
     hand-over table): port LIVE60/DUEL/THINK/R_B4DD38 to ina_main2 in a fresh session; (c) open in IE1:
     touch drag / command-tap windows, goal-replay length (see 6b), duel result latency (2 updates after the
     touch release, now 2 VBlanks instead of 4).
  1. Done: user tested v0 on the Retroid (field perfect). Menus run at 30 (field update stops).
  2. Open issue: field event in `loaded.st` (press A every 45 VBlanks from frame 20): after the
     dialog closes (~205 in both builds) the team gathers at the clubhouse door and vanishes at
     ~305 in the original but ~275 patched. Probably a script wait or fade counted in updates; no
     1-per-update counter was found in heap/bss/linear heap (check halfword fields of the script
     VM, or watch the NPC visibility flag). Story events on the field likely all have this.
     **Session 12: it was the screen fader (one step per update, 2x at 60). With FADE60 the fade-out/in run at the
     original pace (0x20 per 2 VBlanks in both) and the map images come 8-13 VBlanks early instead of 29 (input read
     one VBlank earlier + the dialog close).**
  3. Matches, IE1: **live play done on the bench (session 4)**, not by rescaling (see "fourth
     session"). Left: (a) **user check on the Retroid** (smoothness of players/ball/camera, touch
     drag feel, duels); (b) duels, special-move cutscenes, kick-offs, throw-ins, goal scenes still
     run at 30 (gated: only the live-play branch sets FLAG); the same "logic at 30 + interpolate the
     replay-ring entry" idea could cover them only where the screen is drawn from the ring; 3D
     cutscene anims step inside the logic (delta forced to 2), so they would need their own work;
     (c) the pitch scroll moves in uneven 3/1 px steps per VBlank (camera is whole pixels, the pitch
     scrolls ~4/3 px per camera px): a sub-pixel camera would need the BG scroll path (0xAB51F0,
     0xAC18B4) to take a fractional camera.
  4. Special-move cutscenes: done on the bench (session 5), user check on the Retroid pending.
     Residual: total length 5-10 VBlanks short. The third event script context (0x1563E880, frame
     counter +0x164 by delta, per-command timer +0x168) drifts 2-5 frames ahead and moves to its
     next command ([+0x11C]) earlier, and the script releases the anim (0xACC0F4 from the command at
     0xAE0280) ~8 VBlanks early in `auto/00900.st`. Likely sub-update rounding of waits (`[rec+0x10]
     -= [ctx+0x174]`, 0xADFB10) and the start phase; not a 2x counter.
  5. IE2 field: done on the bench (see "IE2 field"); left: user check on the Retroid (walking,
     dialog text speed, random encounters outdoors). IE2 matches/menus stay 30 (gated).
     IE3 (`ina_main3ogre.cro`): same route as IE2 (instruction patterns of the IE1 sites, own map
     address from `notes/cros.py`).
  6. Next target for real 60: match live play. The match logic 0xB7B3AC is fixed-step (per-update
     counters 0x8622C60/D24/D28, players and ball move a fixed step per update, AI rolls per update),
     so real 60 means a DS-style rescale of speeds, timers and AI rates (see third/fourth sessions).
     **Hand-over for that session (from session 5):** order agreed with the parent session:
     (1) new cave space first. PAD is full (GATE+FIELD+EVENT3D, IE2 reuses FIELD at GATE+0x18);
     POOL black-screened at cold boot. Either prove a candidate never executed AND never read (exec
     traps `execboot.py`/`execwatch.py` + debug-core read watch on the whole range) across cold boot,
     field, a match, a cutscene, with a cold boot that reaches a match; or free space inside
     ina_main1.cro by rewriting functions in place more compactly (the romfs CRO is replaced
     wholesale, so no dead-code proof is needed; EVENT3D shows the method: leftover `nop`s from the
     port, tail call -> `bl` + existing epilogue, answers in flags). (2) rescale live play step by
     step (movement, ball, clock 0xB37C80 + per-update counters, timers, AI rolls, touch/input
     windows), each measured with `matchab.py` against the original (`axis: steps` idea: original
     update k vs patched update 2k). (3) after each stable step: cold boot (`modboot.py
     "mash:A:3600" <st>`; a boot that reaches a match is still to be scripted), GAME.md, report; no
     push, no commit. The Event3D EVENT3D cave already alternates FLAG 2/3; live play will need its
     own FLAG setter (the old MATCH hook site 0xB7BB24 nop).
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

- **2026-12-11, fifth session (special-move 3D cutscenes at real 60, on top of v0 = `IE_MATCH60=0`).**
  - The cutscene is the screen `iz1_CMainPlayScreenEvent3D` (vtable 0xC33E80, update = slot +0x1C
    0xB8E0A4). The match logic does NOT run during it (match counters frozen). Its managers
    (0x86098E0, 0x8609900, anim manager [0x86098C0] via 0xB3F598, 0x8609920, 0x86099A0) all step by
    the engine delta, so the 3D anims, camera and effects are right at 60 with delta 1 (forced FLAG: the
    picture matched the original frame for frame, only shifted).
  - Per-update things found: (1) the match clock tick 0xB37C80 (clock 0x8639EE0 += [mgr+0xB50] = 12,
    countdowns, [mgr+0xBD8]--) is the tail of the update; (2) loading: anim entries (0x1C bytes at
    [[0x86098C0]+0xC], state +0xD: 1 loading, 2 loaded, 3 playing) and then the anim resource itself
    (bound into the player at entry[+0x10]+0x910 by 0xB55A60/0xB51818 ~12 updates after state 3) are
    polled once per main-loop pass, so at 60 loading ends in half the VBlanks (cutscene 20 VBlanks early).
  - Patch (patch60 `REWRITES["EVENT3D"]` + cave `event3d` = GATE + 0x2C): the update's tail
    0xB8E158-0xB8E1A8 (3 nops in it) is rewritten in place; it reads the speed of anim entry 0's player
    ([[[0x86098C0]+0xC]+0x10]+0x948, 0 until bound). Only when nonzero: FLAG alternates 2/3 (parity) and
    the clock tick runs every other update. GATE, FIELD and EVENT3D share one cave + literal: PAD is full.
  - Measured (`notes/cut.py`, `cutcmp.py`, `cutanim.py`): `auto/00300.st` "Entrada tormenta": loading
    identical, animation 60/60 matching the original image within 2 VBlanks, clock identical during
    the 60 part; ends ~5 VBlanks early. `auto/00900.st` "Disparo con rebotes": same, clock identical
    to frame 540, but the Event3D exit tail after the anim is ~10 VBlanks shorter (open, "Next steps" 4).
  - Bench: cutscene frames render ~3 fps in software; run long measurements in the background.
    Cold boot with the mod: `modboot.py "mash:A:3600" <out.st>` reaches the IE1 field (all words "mod").

- **2026-12-11, sixth session (IE1 live play at real 60 Hz, LIVE60; in progress).**
  - **Cave space inside ina_main1** (`notes/compact.py`): the port left 8475 `nop` words in ina_main1 text
    (~34 KB). `compact(lo, hi)` packs a function in place: nops dropped, b/bl/blx/adr/ldr-literal/vldr
    re-encoded; literal pools, words the CRO loader relocates (they differ between `ina_main1.cro` and the
    loaded dump) and jump tables stay put; addresses referenced from outside (branches, pointers, e.g.
    `ldr pc, [pc, r0, lsl #2]` switch tables) are anchors; a run is packed only if it ends in an
    unconditional terminator, so the freed words at its end are never reached. ~1000 functions, 0x385C
    bytes, but scattered: ~107 blocks of >= 32 bytes, the biggest 0xB8. `patch60.layout()` puts a cave
    hooked from ina_main1 in the smallest block that fits (never in a function that has a hook or word
    patch) and `patches()` adds that function's packed words. Checked (`notes/compact_check.py`, all ~1000
    functions packed at once): field identical, matches/duels identical except one CPU-time counter word
    (0x2B7FB0, fewer instructions run). Note: the CRO is an alias of a heap buffer (0x8659000 = 0xA89000),
    so RAM compares must skip 0x8659000-0x881D000.
  - Ghidra export of ina_main1 (5907 functions; function starts from push prologues and bl targets, created
    by `notes/MakeFuncs.java`): `out/ie123/ghidra_m1/fn/<ADDR>.c`, regenerated by `notes/ghidra_m1.py` (~5 min).
  - Cold boot into a match: `modboot.py "mash:A:3600,enc:20000,mash:A:2400,touch:160:217*8,-*400,mash:A:400,tap:50:220:600"`
    (field, random encounter after ~850 VBlanks, "Empezar" on the prep screen, a short encounter mini-match
    that ends in ~450 VBlanks with the taps). Reports words and match updates at 60. Result with the
    final session-6 mod: every word "mod", encounter after 846 VBlanks, 919 match updates all at 60 Hz,
    back on the field at 59-60 swaps per 60 VBlanks (~11 min on the bench).
  - Regressions (session 6 build): IE1 field 60/60 (`pace60.py walk.st`), IE2 field 60/60, duel prompt
    `duel1.st` stays 30, special-move cutscene identical, live play 60/60 new images (`pacetap.py`).
  - LIVE60 (`patch60.py`, env `IE_LIVE60`, default on; `IE_MATCH60` midpoint mode now default off): the
    match logic runs every VBlank in live play. LIVE cave (one CRO block, 0x58 bytes): at 0xB7BB24 (end of
    the live-play branch) FLAG = 2 and LPAR (0x42F5A4) flips; DEC entry at 0xB7B3C4 (first call of every
    0xB7B3AC update) sets DEC (0x42F5A8) = 1 if FLAG is 0 (30 Hz) else LPAR, so DEC is 1 on exactly one
    update per 2 VBlanks; TICK entry at 0xB7B424 runs the clock tick 0xB37C80 only when DEC is 1 (clock
    0x8639EE0 identical to the original per VBlank). **Per-update timers**: `DEC_SITES` turns `sub rX, rY, #1`
    into `bl<cond>` a 5-word cave `ldr ip, =DEC; ldr ip, [ip]; sub rX, rY, ip; bx lr` (flags kept): player
    +0x100 (0xA93CBC) and +0x108 (0xA952A4). TAIL: the tail call `b 0xA9B890` at 0xB8505C (per-player
    countdowns +0xFE, +0xD2/+0xD4, +0x104, +0x106, +0x118, +0x102, +0x10A) only on DEC updates.
    [mgr+0xB54] threshold 10 -> 20 (0xB37B6C).
  - **Movement (step 1)**: one value scales every player's max speed: `LOGIC_MOVE_STEP` mgr+0x155E4 (0xE00,
    stored at 0xAB0974), and the ball's dt mgr+0x155E8 (0x166, 0xAB09D0; the ball controller
    [mgr+0xB3C] keeps a copy at +8 and adds it to the ball's time +0x44; ball position and height are
    closed-form in that time, so gravity and arcs stay right). The DEC cave keeps the originals in SCALE
    (0x42F5B0/B4, first value seen at a 30 Hz update) and writes them halved on 60 Hz updates, original on
    30 Hz ones (so kick-offs, duels etc. keep the original steps). **Step 2** (`IE_LIVE_STEP2`, default on,
    static word patches): accel 0x266 -> 0x133 (literals 0xAA3A94, 0xA957A4), braking 0x7B -> 0x3D
    (0xAA98C4), sharp turn speed x0.75 -> x0.875 and heading 0x71C -> 0x390 per update (0xA955B0..C8),
    rolling ball decel 0x800 -> 0x400 (0xC196C8), ball spin >>5 -> >>6 (0xC1978C), AI cycle mgr+0x15594
    31 -> 62 updates (0xAA1E8C). These static ones also apply to the few match states that stay at 30.
  - Measured (`live.py zeus_play.st 240`, original vs LIVE60 at the same VBlank): clock identical; ball
    x/y/height **identical** for the first ~85 VBlanks (then the play diverges); mean distance walked by
    the 22 players 113.6 vs 114.3 px after 240 VBlanks (step 1 only: 117.1; no rescale: ~1.75x). Players
    run ~10 % ahead in the first 70 VBlanks (start ramp, not found yet). Special-move cutscene
    (`cut.py auto/00300.st 300 450 --patch`) frame pattern identical with and without LIVE60.
  - **Session 6b (after the first Retroid push)**: more DEC_SITES: stamina counter (0xA957F4), state-9
    phase +0x115 (0xAA24A8), mgr+0x15572 timeout (0xB378A4), dribble phase (0xA975FC). **RNG**: the
    gameplay RNG 0xB6BCAC is NOT rolled every update: ~120 rolls per 1200 VBlanks, event-driven
    (`notes/rngcount.py <state> <frames> [--patch] [--func addr]`, LR logger in POOL, bench only). The
    biggest source is the per-update decision 0xAABFE4 (rand(100) + rand(30) in 0xAA9A20), tried every
    update by the player-state handler 0xA9A028 while player+0x17C & 0x40: `DEC_CALLS` skips the call
    (returns 0 = "not now", the original's failed-roll path) on non-DEC updates. Rolls in zeus_play
    1200 VBlanks: original 35, LIVE60 without the gate 222, with it 61; zeus_ko 32 / 110. The rest of the
    gap is time spent in that state: 0xA9A028 runs 346 vs 127 times (2.7x, 2x expected) in zeus_ko, so
    something that ends that state still counts per update (next lead: what clears +0x17C & 0x40,
    0xA93D38, or the state change 0xB6D564 from 0xA9A028; watchpoint on player+0x17C).
    "Start-run excess" is not a scale error: at constant speed the steps match exactly (1.8 px per 2
    VBlanks vs 0.9 per VBlank); after ~35 VBlanks players take different decisions (stop vs keep running).
    Not done: touch drag / command taps (no updates-counted window found statically; needs a player's
    feel on the Retroid); goal replay length (the ring is 90 entries recorded every update and is also
    the renderer's source, so 3 s needs a bigger ring or 2-update entries: not cheap).
    Checks of the 6b build (`build_mod.py`, 2026-12-12): cold boot to an encounter mini-match, every word
    "mod", 906 match updates all at 60 Hz, back on the field; IE1 field 60/60, IE2 field 60/60, live play
    60/60 (`pacetap.py zeus_play.st`), duel prompt `duel1.st` still 30 (gated). `live.py zeus_play.st 240`:
    walked 113.1 vs 114.3, ball 382 vs 369, clock identical.
  - **Hand-over (next session)**, plan agreed (2026-12-12):
    1. IE1: the 0xA9A028-state time (lead above), then **duels at 60**: the duel prompt / duel animations
       (`duel1.st`, `duel2.st`) are a different match state and stay at 30 (no FLAG). Same recipe: find the
       duel state's update in 0xB7B3AC (state byte [proc+0xC]), set FLAG there with a LIVE-like cave, check
       which of its timers/anims step by the engine delta (fine at 60) and which per update (DEC sites),
       measure original vs patched with a matchab/live-style A/B, then cold boot (`modboot.py` script above:
       the encounter mini-match starts with a duel prompt "Toca el icono para regatear").
    2. IE2 matches and duels (`ina_main2.cro`, maps at 0x9EC000, overlaps IE1): port the IE1 sites by exact
       instruction sequences (see "IE2 field" and Lessons), with their own DEC/LIVE caves; compact.py and
       cdis need an ina_main2 dump (`out/ie123/ina_main2.cro` exists; the loaded dump and the relocated-word
       check must come from an IE2 state, e.g. `ie2field.st`). The IE2 save has no random duels yet:
       advance the story on the bench with an input script on a **copy** of the save in `out/` (never the
       user's files) until a match or duel; if that costs too much, write down what is needed.
  - Static catalogue of the remaining per-update sites (explorer agent, not all verified at runtime):
    `notes/live_catalogue.md` (RNG 0xB6BCAC rolls per update, stamina +0x94 0xA957EC, phase +0x115
    0xAA24A8, mgr+0x15572 timeout 0xB378A0, dribble phase 0xA975F8, 0xB7BD30/0xB7B0E8 counters).
  - `notes/live.py <state> <frames>`: original vs LIVE60 at the same VBlank (counters, clock, camera, ball,
    mean distance walked by the players and by the ball).

- **2026-12-12, seventh session (IE1 duels at 60, AI decision rate; IE2 matches blocked on a state).**
  - **Duels** are state 11 of the match process (0xB84FCC object, 0x15647F58 in duel1/duel2/zeus/auto states;
    [proc+0xC] state, [+0xD] sub): sub 10/11 = intro with the "Roba el balon!" banner, sub 12 = command prompt
    (0xB7E4F4 waits for both commands, then 0xA9D5A0 resolves the duel once), sub 14/15 = special-move setup;
    then state 5 (Event3D loading, ~20 VBlanks, stays at 30 like the cutscene loading) and state 0 (Event3D
    cutscene, already at 60 by EVENT3D). A plain duel goes 11/12 -> 4 (live play) directly. State 4 = live play.
    [vtable+0x5C] = 0xB53CFC is "screen fade running" (0x8645540 fade table), not a duel flag.
  - **DUEL** (LIVE_HOOKS): at 0xB7B4D4 (`ldrb r0, [r4, #0xd]`, head of state 11's sub switch) FLAG = 2 and LPAR
    flips, like LIVE. The duel's only per-update timer was the banner: **R_B4DD38** (DEC_CALLS) runs
    0xB4DD38(0x8614AF0) = 2D banner/text layer manager (48 entries of 0x48 at +0x24: delay +8, move timer +0x34
    with velocity +0x38/+0x3C, lifetime +0xA, anim +7, all per update; found with a watchpoint on the entry's
    +0x34, decrement at 0xB4DF40) on DEC updates only, from the match process (0xB8500C), every state.
    Banners keep 30 Hz steps (fine, 2D overlay).
    `notes/duelab.py <state> <frames> "<script>"` (phases original vs patched, new images per phase):
    duel1.st with taps every 90: intro 11/10+11/11 = 14 VBlanks original, 13 patched (was 7 before R_B4DD38);
    prompt 60/60 new images; the prompt ends 2 updates after the touch release in both (4 vs 2 VBlanks: faster
    response, no timed window in the prompt). `auto/00300.st` (Zeus "Entrada tormenta"): prompt -> state 5 at
    70 vs 68, state 5 21 vs 19 VBlanks, Event3D at 60. Axel has 3 PT in duel1/duel2, so the player's own
    special-move duel was not driven (tapping the lightning icon at (160,218) opens the list, "Robo rapido"
    at (70,218) answers "No tienes suficientes PT").
  - **AI decision rate (the 6b lead)**: the 0xA9A028 state is not a timer. The manager update 0xB37768 has an
    AI "think" section 0xB37AF0-0xB37B94: the priority player [mgr+0xB4D] or, round robin from [mgr+0xB4C], the
    first player with the re-think flag +0x117 runs 0xA93058 -> 0xA93178 (next action; 0xA9A028 -> 0xAABFE4 for
    the CPU team). **One decision per update**, so at 60 Hz teams decided twice as often. 0xAABFE4 is not only a
    roll (pass/shot/dribble choices, states 0x1A/0x1B); skipping it (6b R_AABFE4) made players re-think on the
    next update (143 re-entries 1 VBlank apart, rolls still 87 vs 32 in zeus_ko). **THINK** (LIVE_HOOKS, at
    0xB37AF0 `add r7, r4, #0xB00`): the whole section runs on DEC updates only; [mgr+0xB54] (priority think
    every 10 counted updates) then counts DEC updates, so 0xB37B6C goes back to the original 10. +0x117 is
    only cleared by the state setter 0xB6D564, so no request is lost, only delayed <= 1 VBlank (= the
    original's 2-VBlank quantization). Measured (0xA93178 calls, cumulative): zeus_play original 11/25/40/55/
    85/111 at 30/60/90/120/180/240 VBlanks, patched 11/25/40/55/85/112; zeus_ko identical to 120, 60 vs 57 at
    180, then the matches diverge (zeus_ko 480: 157 vs 94, a stoppage in the patched run). 0xAABFE4 rolls in
    zeus_ko 1200 VBlanks: original 32, LIVE60 6b 87, now 23. `live.py zeus_play.st 240`: ball identical to ~120,
    walked 114.3 vs 106.6 px (6b: 113.1 vs 114.3; the play diverges after ~120).
    Tools: `notes/statedur.py <state> <frames>` (episodes and mean length of each player state +0xFC, both
    builds), call/transition loggers as in `rngcount.py` (LR logger in POOL, bench only).
    Possession changes reset a whole team to state 2 (0xA9D338 from 0xB693C8): a different number of them
    between builds is play divergence, not a rate error.
  - Cold boot (`modboot.py` encounter script of session 6): every word "mod", encounter after 846 VBlanks,
    461 match updates all at 60 Hz (this time a "score a goal" mini-match, lost 0-1 at 14:34, after the duel
    prompt "Toca el balon para regatear"), back on the field at 59 swaps per 60 VBlanks.
  - Regressions (session 7 build): IE1 field 60/60 (`pace60.py walk.st 120 UP --old`), IE2 field 60/60, live play
    60/60 for 5/5 s (`pacetap.py zeus_play.st 300`); `duelab.py auto/00300.st 450`: Event3D 333 VBlanks at
    ~60 new images; back to state 1 at 420 vs 436 in the original = 4 VBlanks from the duel/state-5 path plus
    the known Event3D exit drift (next steps 4).
  - **IE2 matches: not started, blocked on a state.** `encounter.py` random walk from `ie2field.st` for 15000
    VBlanks: no encounter (scratch state `out/ie123/ie2enc.st`). Advancing the IE2 story on the bench by
    script (navigation + dialogs) was judged too costly. `notes/port2.py` (exact instruction patterns without
    the port's nops; `FUZZY=1` also drops immediates) finds only some IE1 match sites in ina_main2: R_B4DD38
    -> 0xB25FA4, T_STAM -> 0xB02510, T_DRIB -> 0x9FAB18, rolling-ball words -> 0xBF49D0/0xBF4A94, AI cycle
    0xAA1E8C -> 0xA07190, THINK -> 0xAC7C8C (fuzzy), main loop -> 0xBF3DE0 (fuzzy, = the known IE2 site).
    The rest of IE2's match engine is recompiled with other struct offsets and registers: each site needs a
    manual port (match process, state switch, DEC/LIVE/TICK/TAIL, player timers, movement words) plus cave
    space in ina_main2 (compact.py on an IE2 dump). **States needed (Azahar .cst from the Retroid, IE2, cheats
    off, the mod's IE2 field build is fine):** (1) live play just after a kick-off, (2) a duel command prompt
    (ideally one where the player's character has enough TP for a special move), (3) a moment right before a
    special-move cutscene; a random encounter or any story match works. Copy them to `out/ie123/cst/`.

- **2026-12-12, seventh session, part 2: IE2 unblocked, bench states made; HAND-OVER for the IE2 match port.**
  - The player advanced IE2 until random encounters fire; bench copy of that save: `out/ie123/save_ie2_1212/`
    (same layout as `out/ie123/save`). **`IE_SAVEDIR=save_ie2_1212`** makes `ie.make_emu` (and so drive.py,
    encounter.py, autoplay.py, every tool) use it. Never use the player's own files.
  - Path to the IE2 field (New 3DS, deterministic): `drive.py boot` "mash:A:1100,-*100" (credits), then A
    pulses until the hexagon menu (`states/ie2_menu.st` = menu shown), touch IE2 Ventisca Eterna at (265,60)
    twice ("touch:265:60*6,-*60,touch:265:60*6"), "mash:A:2400" -> Raimon's entrance (`out/ie123/ie2_f1.st`);
    `encounter.py` (now make_emu-based) found an encounter after 3935 VBlanks; "mash:A:2400,touch:160:217*8,
    -*400" (Empezar) -> `states/ie2_ko.st`. A cold boot of the mod to the IE2 field still has to be scripted
    in `modboot.py` from these steps (its `mash` pulses at i%20<2 like drive.py).
  - Bench states (New 3DS, cheats off, IE2 encounter mini-match "Mete el primer gol", Raimon vs "Los Virtuosos
    del Gol"): `ie2_ko.st` = live play right after the kick-off (state 4); `ie2_duel.st` (autoplay frame 300
    from ie2_ko, taps (50,220) every 90 VBlanks with phase (300+f)%90 < 6) = live play, then from frame ~125
    a duel (state 11 sub 10/11/12), state 5 at ~160, Event3D special-move cutscene ~180-343, back to 4.
    `out/ie123/auto2/` has more autoplay states every 300 VBlanks (cutscenes near 1050, 2100, 2700, 3200).
  - **IE2 match engine = same design as IE1** (state byte [proc+0xC], sub [proc+0xD], same state numbers:
    4 live play, 11 duel with sub 10/11/12, 5 Event3D loading, 0 Event3D, 1 after it). Map so far
    (ina_main2 as loaded, dumped to `out/ie123/ina_main2.mem` 0x9EC000-0xC38000; **`CRO=2 cdis.py`**
    disassembles it; `hook.callers` must also run with CRO=2, it copies the hooked word from cdis):
    | IE1 | IE2 | what |
    |---|---|---|
    | 0xB84FCC | **0xB25F64** | match process (r0 = proc, 0x15656858 in ie2_ko/ie2_duel) |
    | 0xB7B3AC | **0xAA6200** | match logic (called at 0xB25F8C) |
    | 0xB7B3C4 `bl 0xB824B8` | **0xAA621C** `bl 0xB20774` | first call of every update: DEC entry |
    | 0xB7B424 `bl 0xB37C80` | **0xAA627C** `bl 0xB05D78` | clock tick (live play only): TICK |
    | 0x0862210C | **0x0857FAF8** | match manager (MGR) |
    | 0x8639EE0 / 0x86398E0 | 0x8593A88 / 0x8593968 | match flags (+0x1A, +0x6E) / (+0x60) |
    | 0xB8500C `bl 0xB4DD38(0x8614AF0)` | **0xB25FA4** `bl 0xAE4ED0(0x8571DF0)` | banner manager: R_B4DD38 |
    | 0xB37AF0 | 0xAC7C8C (fuzzy port2) | AI think section: THINK (verify) |
    | state switch 0xB7B428 | 0xAA6280: `sub r0,#4; ldrlo pc` table at 0xAA62A4 | state 4 -> **0xAA66D0** (live, also 0x23/0x29/0x2B/0x3C), 5 -> 0xAA68E0, 11 -> **0xAA6358** (`bl 0xB21A94`, duel: DUEL hook), default 0xAA697C |
    | TAIL 0xB8505C (`b 0xA9B890` per-player countdowns) | not in 0xB25F64's tail: the IE2 process ends with `b 0xB05F10(MGR, 1)` when state 4; find the countdown function (+0xFE etc.) by watchpoint |
    Other port2 hits: T_STAM -> 0xB02510, T_DRIB -> 0x9FAB18, rolling ball 0xBF49D0/0xBF4A94, AI cycle
    0xA07190, main loop 0xBF3DE0 (known). Still to find: LIVE site (end of the live branch at 0xAA66D0..),
    T_P100/T_P108/T_P115/T_M572, the movement step words (mgr+0x155E4/E8 in IE1: look for the same 0xE00/0x166
    constants stored by IE2's match init), STEP2 words, EVENT3D for IE2's Event3D screen. Cave space: run
    `compact.py` on ina_main2 (needs the IE2 dump and the IE2 file `out/ie123/ina_main2.cro`), or reuse
    code.bin caves where hooks can `bl` far (CRO -> code.bin works). FLAG/LPAR/DEC/SCALE in code.bin bss are
    shared (only one game runs at a time). Method and checks as in IE1 (duelab.py, live.py/matchab.py need
    IE2 addresses: MGR, player table [MGR+0xB40]? verify, ball 0x863AD60 -> find in IE2).

- **2026-12-13, eighth session: IE2 matches at real 60 Hz (live play, duels, special-move cutscenes).**
  - `notes/ie2_match.py` (default on, `IE_IE2MATCH=0` leaves it out; `build_mod.py` adds its words to
    ina_main2.cro; `apply(emu)` on the bench writes patch60's code.bin part + ie2_field + the match words; the word
    lists are cached in `out/ie123/ie2_match.{cro,bench}.json`, keyed by the sources' mtimes). Same design as IE1;
    FLAG/LPAR/DEC shared in code.bin bss, IE2's original steps kept in SCALE2 = FLAG + 0x18.
  - IE2 sites (IE1 -> IE2): LIVE 0xB7BB24 -> **0xAA6750** (nop at the end of the live branch; the same cave is the
    DUEL entry at **0xAA6358** `mov r0, r4` before `bl 0xB21A94` = the whole state 11, so it ends with `mov r0, r4`);
    DEC 0xAA621C (`bl 0xB20774`); TICK 0xAA627C (`bl 0xB05D78`); TAIL **0xB25FFC** `b 0xB05F10(mgr, 1)` (IE2's
    per-player countdowns, called only in state 4); banners 0xB25FA4 -> 0xAE4ED0; THINK **0xAC7C8C** (skip to
    0xAC7D30; priority mgr+0xB8D, round robin +0xB8C, counter +0xB94 vs 10 at 0xAC7D08). Move step **mgr+0x11904**
    (0xE00), ball dt **mgr+0x11908** (0x166), ball controller **[mgr+0xB7C]** (+8 = dt copy, +4 = ball object
    0x859E268). DEC_SITES: T_P100 0x9F71CC (`subgt r0, r3, #1`, [[p+0xEC]+0x20]), T_P108 0x9F8B84, T_STAM 0xB02510,
    T_P115 0xA0782C, T_M572 0xAC795C (mgr+0x1187C), T_DRIB 0x9FAB18. STEP2 words: accel literals 0xA09190 /
    0x9F90A8, braking 0xA0F6D8, sharp turn 0x9F8E00-0x9F8E18 (register r1), rolling ball 0xBF49D0/0xBF4A94, AI
    cycle 0xA07190. EVENT3D: iz2_CMainPlayScreenEvent3D update 0xB2F82C (vtable 0xC16E8C), tail 0xB2F8E0-0xB2F930
    rewritten like IE1 (r5 = 0x08566188 anim manager, same +0xC/+0x10/+0x948 chain: speed nonzero ~VBlank 260-332
    of ie2_duel.st), `bl` to patch60's EVENT3D cave in code.bin. Static site search by an explorer agent (table in
    the session notes), checked by disassembly.
  - IE2 match structs: mgr offsets are IE1 + 0x40 around 0xB40-0xBA0 (player table **[mgr+0xB80]**, players at
    [t+8+4i], 0 for empty slots: the encounter mini-matches are 4 v 4). The player struct (0xFC bytes,
    0x8594DE8 + 0xFC*i, by 0xB1871C) keeps its data in sub-structs: [p+0xE8] = 0x20-byte entries, **x/y at +0/+4**,
    anim timer +0xC, anim frame +0x10 (the anim step 0xA580C4 subtracts the engine delta [obj+0xFC], fine at 60);
    [p+0xEC] holds the timers. Clock 0x8593A88 (0 and frozen in "Mete el primer gol").
  - Cave space: `compact.py` now takes CRO 2 (`compact.load(2)`, regions start at each `push {.., lr}`, no Ghidra
    export needed; data segment 0x8566068+0x3664 dumped to `out/ie123/ina_main2_data.mem` from ie2_ko.st): 138
    functions, 0x1CC8 bytes free, the largest block 0xC8. ina_main2 has `ldr pc, [pc, rX, lsl #2]` jump tables
    (IE1 used `add pc`); compact refuses those regions (reads pc).
  - Tools: `matchab.py`/`live.py`/`duelab.py` take `IE_GAME=2` (with `IE_SAVEDIR=save_ie2_1212`; duelab
    `--proc 0x15656858`): IE2 columns clk = mgr+0xB94, 9ee0 = clock 0x8593A88, players as above, no ball/camera.
    `modboot.py --ie2` = cold boot with a copy of save_ie2_1212 (script in its docstring), checks every IE2 word.
  - Measured (`live.py ie2_duel.st 120 "60-65:touch:50:220"`): clock identical on even VBlanks (patched ticks 1
    VBlank earlier on odd ones: DEC phase), walked 10.0 vs 10.4 px, gap 0.3 px. `duelab.py ie2_duel.st 420` (taps
    every 90 at the autoplay phase): live 1-123 both (bottom 122 vs 62 new images), duel 11/10-12 within 1 VBlank,
    prompt 21 VBlanks both (21 vs 10 new images), state 5 18 vs 20, Event3D 151 vs 158 VBlanks (75 vs 45 new top
    images), back to live at 336 vs 347.
  - Checks: cold boot of the built mod to an IE2 encounter (`modboot.py --ie2`): all 1897 ina_main2 words "mod",
    encounter after 1035 VBlanks, 1050 match updates at 60 Hz, 60/60 swaps at the end. IE2 field 120/120 new
    bottom images in 120 VBlanks with the match words on. IE1 regression (same mod): cold boot to an encounter, all
    1848 IE1/code.bin words "mod", encounter after 846 VBlanks (as in session 7), 922 match updates at 60 Hz, back on
    the field at 59 swaps per 60 VBlanks.
  - Note: the bench takes minutes per tool start when the word lists are not cached (now cached); a 0xFC/+0x30
    "state" that looked like 2x was another player's anim frame (0x20-byte entries), not a rate bug.

- **2026-12-13, ninth session: IE2 goal celebration too fast (player report) fixed.**
  - Scene: after a goal, the match process goes Event3D (state 0, the "GOAL 1-0" 3D scene) -> 1 -> 5 -> **0x2B**
    (celebration, bottom screen) -> 5 -> 0x65 -> result screen. State 0x2B (like 0x23/0x29/0x3C) goes through the
    live branch of 0xAA6200, so LIVE set FLAG and it ran at 60 Hz updates. It ends on a countdown **[proc+0x10]**
    with `sub r0, r0, #1` per update in 0xB217DC (state dispatch: 0x23 -> 0xB21818, 0x29/0x2B -> 0xB219F0; the end
    writes state 5 at 0xB21A40, found by a watchpoint on proc+0xC). Fix: both are DEC_SITES (`T_PR10A`/`T_PR10B`)
    in ie2_match.py. IE1 has the same function at **0xB83048** (0xB83080, 0xB83234): same two DEC_SITES in patch60.
  - A/B from the player's mod-on state (`ie2_celebration_mod60.cst`): "orig" = load, write back the original of
    every word of the **old** word list (copy of `out/ie123/ie2_match.bench.json` taken before the edit), restore
    mgr+0x11904/0x11908 from SCALE2, FLAG = 0; "mod" = the same, then `ie2_match.apply`. Script kept in the session
    scratchpad only (pattern is short, rewrite it). Results (VBlanks): state 0x2B 74 orig / **73** fixed / 45
    before the fix; new bottom images in it 38 / 65. Event3D part 200 vs 188 (the known exit drift, session 5).
  - Cold boot of the rebuilt mod to an IE2 encounter: all 2148 ina_main2 words "mod", encounter after 1035
    VBlanks, 994 match updates at 60 Hz; last 60 VBlanks 51 swaps (60 in session 8, the match had gone elsewhere
    by then; not chased). IE1 cold boot (`"mash:A:3600,enc:20000,mash:A:2400,touch:160:217*8,-*400,mash:A:400,tap:50:220:600"`; without the
    Empezar touch it stays on the field): every word "mod" incl. 0xB83080/0xB83234, encounter after 4937 VBlanks, 950
    match updates at 60 Hz, 60/60 swaps.
  - Not measured: IE1 celebration (no IE1 bench state near a goal) and state 0x23/0x3C (what they are is unknown:
    probably kick-off/throw-in/half-time waits).

- **2026-12-13, tenth session: IE1/IE2 menus at 60; auto-repeat real-time; title, hexagon and pre-match analysed.**
  - **Why IE2's pause menu was at 60 and IE1's not.** The main loop (IE1 0xC1815C) calls, for each phase manager in
    its list, `mgr->vt[0x1C](0 = main screen, 1 = sub screen)`. Managers seen: 0x8615F64 and 0x8615EEC (always) and
    the phase manager: adventure 0x15646F20 (vt 0xC33FEC, dispatcher **0xB926BC**: runs [mgr+0x2C] main /
    [mgr+0x30] sub screen, `vt+0x18` then `vt+0x1C`), play 0x15647EE0 (vt 0xC32B38) in matches, a title manager on
    the title screen. In the field the sub screen is CSubAdventureScreen (the field: its FIELD hook sets FLAG); the
    pause menu replaces it with CSubAdventureScreenCmdMenu and the field update stops, so FLAG runs out. In IE2 the
    field keeps updating under the pause menu, so FIELD kept the gate open there. Full-screen menus (team change =
    CMainMenuScreenCharaSelect, etc.) replace the main screen ([mgr+0x2C]) instead of CMainAdventureScreenMap.
  - Class names: every screen class has a GetName stub `add r0, pc, #0; bx lr` followed by "iz1_C..."; the vtable
    pointer in objects is the address of the GetName slot (literal pointing at the stub). Event3D's update is at
    vt+0x1C (session 5 calls that slot "+0x1C" from 0xC33E84).
  - **Fix (MENU60, `IE_MENU60=0` turns it off)**: HOOKS["ADV"] at the dispatcher entry (IE1 0xB926BC, IE2 0xB3624C,
    same bytes; `cmp r1, #0` -> `b cave`, the cave repeats it and branches back): FLAG = 2 when the main screen's
    vtable is in a table: CMainAdventureScreenMap (field, pause menu, submenus) and the CMainMenuScreen* classes
    (ADV_VT1 in patch60.py, ADV_VT2 in ie2_match.py; wireless/tournament/movie screens left out). Story 3D scenes
    and mini-games of the adventure phase are not listed and stay at 30 as before. Vtable slots in the CRO cannot be
    patched: relocations rewrite them at load.
  - Measured (`menucmp.py`, first VBlank of each image orig/patched; `period.py`):
    | Scene | Result |
    |---|---|
    | IE1 pause menu open/close, submenu, Plantilla > Cambios, back (`walk.st`) | FLAG 2 every VBlank; slide/transition frames 1:1 (e.g. 275/275 ... 339/339 while scrolling the team list); each load after a press ends ~10 VBlanks sooner (top screen 41 vs 30, team screen 145 vs 135) |
    | IE1 Supertécnicas screen (3D model idle, `ie1_team.st` + DOWN DOWN A) | period 80 VBlanks in both, 40 -> 80 distinct images: real 60 at the original speed |
    | IE2 pause menu > Equipo (`ie2_f1.st`, save_ie2_1212) | FLAG 2, transitions 1:1, loads ~10 VBlanks sooner (88 vs 78) |
    | Static menu screens | identical (the bottom-screen pixel (359,0) toggles on each swap: tools mask it) |
    Loads finish sooner because the loaders advance once per main-loop pass (as Event3D, session 5); here the gate
    is not held at 30 during loads (no loader-busy signal found yet). Candidate if the player notices: code.bin bss
    0x2B4F04/0x2B4F58 count down by 4 per update during the IE1 pause-menu load.
  - **Auto-repeat** (held D-pad/buttons): main loop IE1 0xC17EC8 / IE2 0xBF3034, a halfword per button
    (IE1 0x8645578, IE2 0x85A2820), +1 per update, repeat bit (0x8609B8A / 0x8566472) when > 16, then 14: first
    repeat 17 updates after the press, then every 4. At 60 it was 2x (17 and 4 VBlanks). Now: + engine delta capped
    at 3 (`usat`), press sets it, repeat when > 33, back to 26 + delta (the loop's 0xFFFF mask is dropped to free a
    word). Measured, holding DOWN: original repeats at VBlank 3, 37, 45, 53...; patched 2, 36, 44, 52... (IE1 pause
    menu and IE2 field, input read one VBlank earlier). At 30 with load hitches (IE1 title) 69 vs 71: the cap keeps a
    long load from firing a repeat at once (without it: an extra repeat 10 VBlanks after the press). Affects every
    scene (matches too), in the real-time direction.
  - **Not done, hand-over** (each a session of its own):
    - **Pre-match / pre-duel scenes** (IE1 `enc.st`: main CMainPlayScreenEventDummy; `match0.st`: CMainPlayScreen +
      CSubPlayScreenActionMini "Condición para ganar / Empezar"). They belong to the play manager and the match
      process: with the gate forced open (`menucmp.py --force`) `enc.st` still draws a new image every 2 VBlanks
      at the original speed (offset ~11 VBlanks from the shorter load): the match logic outside live play/duels
      runs once per 2 passes, so FLAG alone gives nothing. Needs the LIVE60 treatment per match-process state (the
      event-script states before kick-off and before a duel): run them every VBlank with DEC on their per-update
      counters, like session 9's T_PR10A/B. Map the states first (state byte per VBlank, Lessons).
    - **Title screens** (IE1 `ie1_title.st`, save_ie2_1212, New 3DS): title manager (instance 0x15662520) uses the
      generic dispatcher 0xAC6360 (same bytes as 0xB926BC; IE2 0xA2F0B0), shared by the play manager and others,
      so a whitelist cave there must check the title screen vtables. Forced gate: the logo intro runs 2x (orig
      images 58, 116, 150, 210, 316 -> 49, 78, 95, 125, 171), menu cursor responses are 1:1. So the title needs
      the logo sequence's per-update counter found (`menuscan.py`) and DEC-ed, or the gate opened only after the
      logo intro.
    - **Hexagon game selector** (`ina_menu.cro`, maps at 0x00CA1000, 0x1A000 bytes, `states/ie2_menu.st`): forced
      gate = exactly 2x (patched VBlank f shows original 2f). Fixed-step, no delta in its loop found; per-update
      counters 0x08126600, 0x08126B70 (+1 per update) are written from code.bin (debug-core watch: blocks at
      0x1084FC and 0x169E94). Needs its own map: what drives the hexagon/logo animation, then halve per-update
      steps while a menu-specific FLAG setter keeps the gate open.
  - Bench note: `hook.assemble` runs the assembler in a subprocess; once the core is loaded, every fork takes
    seconds (huge mapped address space), so computing `patch60.patches()` after `make_emu` took minutes and looked
    like a hang (high system time). Compute patch words first (new tools do).
  - Cold boots of the built mod (`modboot.py`): IE1 `"mash:A:3600,-*60,X*3,-*120,A*3,-*60,A*3,-*200"` (field, pause
    menu, Plantilla > Cambios): all 2630 words "mod", last 60 VBlanks 60 swaps, FLAG 2. IE2 (`--ie2`, the documented
    script to the field + `"-*60,X*3,-*100,A*3,-*80,A*3,-*150"`, ends on the Equipo screen): all 2819 ina_main2
    words "mod", 60 swaps in 60 VBlanks, FLAG 2. Not pushed, not committed: player check on the Retroid pending
    (menus, holding a direction in menus and on the field, loading feel).

- **2026-12-13, eleventh session: hexagon game selector (ina_menu.cro) at 60.**
  - Map: the menu runs from the code.bin scene update **0x1763DC** (only the hexagon menu runs it; called through
    ina_menu's vt+0x24 0xCADC9C): [vt+0x50] (ina_menu per-state code), the code.bin **script VM 0x21BB48** (the menu
    logic: wait counter [ctx+0x25C] and script variables count updates, e.g. command 0x161340 "var += n"), 0x108374
    (counter 0x08126600), the **layout animation step 0x1633AC** (two lists [mgr+0x154]/[mgr+0x158], each entry
    0x1B1818 with dt in s0 = constant 1.0: frame += dt / [0x2A2738 = 60.0] * 60) and 0x14DD40. None of these run in
    the IE1/IE2 field, menus, matches or the IE1 title (LR logs).
  - Input: the script sees presses as edges made by the input task 0x15D2A0 -> 0x1BB3EC (current 0x2DD1AC vs previous
    0x2DD8D4; trigger words 0x2DD1B4/B8/C4/C8). With the script on every other update, presses were lost.
  - Fix (HEX60, `IE_HEX60=0` = off, code.bin only): 0x1633AC rewritten in place as one loop over both lists, dt from
    HSTEP (FLAG+0x24): 1.0 when the script ran this update, 0.5 otherwise; the freed words of the rewrite hold the
    HEX cave, called from the scene update in place of `ldr r0,[r8]` before the script VM call (scene 0x1763DC packed
    with compact.py, new code.bin mode COMPACT_CRO=0; the VM call made `blne`). The cave: FLAG == 2 at entry means
    the gate did not run (the game itself is at 60 while it loads, frame mode 0x402): script every update, dt 1.0,
    no input skip; otherwise HPAR (FLAG+0x20) alternates, the script runs on HPAR 1, and HNEXT (FLAG+0x28) = 1 after
    a script update makes the next update skip the input read (input cave in the freed tail of the packed scene,
    hook 0x15D2B4 `bl 0x1BB3EC`; the skip is consumed). FLAG = 2. code.bin's first page 0x100000-0x100FFF must not
    be patched: emu3ds finds the page table by it (an earlier input cave in the packed boot function 0x1005A4 broke
    `modboot`). (Session 12: emu3ds now matches only the page's first 0x400 bytes, so states saved with that early
    build load; keep caves out of 0x100000-0x1003FF.)
  - Bench (`menucmp.py ie2_menu.st --game 0`, save_ie2_1212): idle 300 VBlanks: every original top image at the same
    VBlank (patched 1 earlier), 60 vs 30 new images/s, the logo switch in step; D-pad (RIGHT/RIGHT/DOWN/LEFT): every
    original bottom image at the same VBlank (26/26 ... 264/264), 66 vs 34 images; touch IE2 twice: same up to the
    selection (148/148), the game's first image at 375 vs 377 (the load-time fix above; before it 448 vs 379).
  - Cold boot (`modboot.py "mash:A:1100,-*100,mash:A:1500" --ie2`): boots, hexagon 60 swaps / 60 HPAR flips per 60
    VBlanks, all 195 HEX words in memory, IE2 field reached, 2819 ina_main2 words "mod".
  - **Retroid**: holds an EARLIER HEX60 build (pushed on request ~20:10, code.ips 710 bytes: input cave in the
    packed boot function, slow game load after the selector; never cold-booted). The final build (HEX60 + TITLE60,
    code.ips 1315 bytes) passed both cold boots (end of part 2) but the Retroid was not connected: push it with
    `build_mod.py --push` before the player tests.
- **2026-12-13, eleventh session, part 2: IE1 and IE2 title screens at 60** (TITLE60, `IE_TITLE60=0` = off).
  - IE1: title manager 0x15662520 (ie1_title.st), main screen [mgr+0x2C] iz1_CMainTitleScreenInit (vtable 0xC3359C):
    state byte +0xC (0-3 intro, 4 idle menu, 5 fade-out after a choice, then the next screen), idle countdown to the
    attract demo [screen+0x28] (-1 per update in state 4, 0xB13B2C). Generic phase dispatcher 0xAC6360 (r1 = 0 main
    screen, 1 sub screen), fader method 0xAC6310 -> 0xB53B74 per screen per update. Logo layout list 0xB04ED4 steps
    with a constant dt 1.0 (literal 0xB04EFC).
    Fix: HOOKS TITLE (0xAC6360, main-screen call): title screen and state != 5 -> HPAR flips (1 at 30), FLAG = 2;
    TDT (0xB04EFC): dt 0.5 when DELTA is 1; TFADE (0xAC6320): on HPAR 0 updates with the title open, skip the fader
    step and undo the state-4 countdown (once: the method runs per screen). State 5 (per-update fade-out) stays at 30.
  - IE2: same objects, other code (only the dispatcher 0xA2F0B0 matches). Main screen iz2_CMainTitleScreenInit
    (vtable 0xC164AC), but the logo/sparkle sequence is timed by the SUB screen (0x15653190 in ie2_title.st: frame
    counter +0x1C, sub-state +0x20, step +0x1E that waits on the fader 0x085A27E8 + 8 * screen, 0xAEA7E0 per update)
    and the logo manager (main screen iz2_CMainLogoScreenDCBmp 0xC161B8) keeps updating under the title. Fix
    (ie2_match.py): TITLE (0xA2F0B0): main call as IE1 plus the countdown undo; sub screen and logo-manager calls
    return 0 on HPAR 0 updates; TFADE (0xA2F070, `bl 0xAEA7E0` in 0xA2F060): fader skipped on HPAR 0 updates while
    the title or logo screen is the main screen. The generic layout step 0x163F38 is not involved (dt 0.5 there
    changed nothing).
  - Bench (`menucmp.py`, save_ie2_1212): IE1 `ie1_title.st` idle + `DOWN/DOWN/UP/A` on Continuar: every original top
    image 1-2 VBlanks earlier (shorter load: 58/57, 116/114 ... 302/301, 311/310), bottom 146/144 (cursor), 294/293
    (A), 321/320; 60 vs 30 swaps; demo countdown identical (899/869/.../749 at 60-VBlank marks). IE2 `ie2_title.st`
    idle 400 VBlanks + A, DOWN, A: every image at the original VBlank minus 1-2 (106/105 ... 400/399; after A
    306/304, 330/329, 368/369, 412/411, 440/440); 59-60 vs 30 swaps. Before the sub-screen/fader fix the IE2 logo
    sequence ran up to 2x (222/163, 264/184).
  - Cold boots of the final build: IE1 `"mash:A:3600,-*60,X*3,-*120,A*3,-*60,A*3,-*200"`: every word "mod", 60 swaps,
    FLAG 2; IE2 `--ie2 "mash:A:1100,-*100,mash:A:1500,-*60,X*3,-*100,A*3,-*80,A*3,-*150"` (passes the hexagon and
    the IE2 title, ends on Equipo): 3734 ina_main2 words "mod", 59 swaps, FLAG 2.
  - Open: IE1 bottom fade-in at the start of the title (3 images at 57/58/59 vs 58/60/62) is still 2x (not the
    0xB53B74 fader; cosmetic, 6 VBlanks).
  - **Pre-match / pre-duel scenes (IE1 `enc.st`, `match0.st`), mapped, left at 30.** Play manager 0x15647EE0,
    update 0xAEFC28 -> generic dispatcher (call at 0xAEFC30). enc.st phases (VBlanks, A at 200): 1-222 main
    CMainPlayScreenEventDummy (0xC34AE8), no sub screen = the field dialog; 222 sub CSubPlayScreenPlayerIntro; 234
    main CMainPlayScreen (0xC34F04, then 0xC346BC) = "Condicion para ganar" panel sliding in (top) and the DUELO
    banner (bottom); 256 sub CSubPlayScreenActionMini = Escapar/Empezar/Menu (match0.st). With the gate forced open:
    the dialog keeps the original VBlanks (offset of the shorter load) but gives no new image (static field, text in
    steps), the panel slides 2x (top 308..338 every 2 VBlanks -> 266..281 every VBlank), the ActionMini buttons'
    pulse (6 images, the only moving part of match0.st) has period 14 instead of 28 (`period.py match0.st --force`).
    The current build already keeps all of it at the original timing (enc.st: every image at the original VBlank
    minus the load offset; match0.st: period 28 = 28). PRE60 (`IE_PRE60=1`, off by default) opens the gate for the
    dialog only: 60 swaps, not one more image, and it would also open it in dialogs during a match (the match
    process DEC/steps follow FLAG), so it stays off. Making the panel/banner/buttons smooth needs their per-update
    steps found (menuscan on enc.st 262-340: 0x149BE638, 0x0861306C, 0x086121B2/0x086124A4 +1 runs; the layout
    step 0x171860's dt literal 0x171888 is not it) and halved under a gate setter for CMainPlayScreen: a session of
    its own, IE2 after IE1.

- **2026-12-14, twelfth session: story-event pacing (player report after playing IE2 at 60 on the Retroid).**
  - Player states (Retroid slots 01-03, saved with the 2026-12-13 20:07 build, mod on): copies in `out/ie123/cst/`
    `ie2_1214_0{1,2,3}.cst`; clean bench states made with the new `notes/cst2st.py` (any build: compares code.bin
    text/rodata with `out/ie123/code.bin` and ina_main2 with a dump of a clean state, writes the originals back: 116 +
    2818 words differed = mod on): `ie2_s01.st` (pre-match formation screen of a mini-match), `ie2_s02.st` (team at the
    Deerfield statue terminal, dialog), `ie2_s03.st` (Inazuma Caravan, dialog before arriving at Parliament),
    `ie2_s03b.st` (= s03 + mash A 600: bus fade-out, Parliament pan), `ie2_s03c.st` (= s03b + 440: Parliament square,
    the team about to walk in). That 20:07 build had a cave in code.bin's first page, which broke emu3ds' page-table
    search: emu3ds now matches only the first 0x400 bytes of the page.
  - New tools: `abshot.py <state> "<script>" v1,v2,.. [--game 1|2] [--old] [--tag t]` original | patched screenshots
    at the same VBlanks (out/ie123/abshot/); `abdump.py <state> "<script>" lo-hi,... --tag t` per-VBlank memory dumps
    of both builds into numpy (`abdump.load(tag)`), for position/flag timelines.
  - **Bug 1, walkers stuck (slot 03 "the team should be further ahead, they talk from too far apart"; slot 02 "the
    team suddenly disappears"; followers lagging).** IE2 field actors: 24 entries of 0xD4 at 0x149C63D0 in s03c
    (+0x2C mode, +0x2D state: 1 wait, 2 walk (0xA42A00), 3, 4; +0x30 target, +0x84 position x/y/z fx32, +0x78 previous,
    +0xA0 speed, +0xA4 flags (0x08/0x10 set = hidden/frozen by the script, 0xA43A68 sets, 0xAE9620 clears), +0x5C id).
    Per-actor update loop 0xA43654 (field, delta): steps [field+0x18E8] (FIELD hook = 1). The script starts a walk at
    0xA42844 (state 2, target, speed); 0xA42A00 moves by speed * steps through the move check **0xAE3350**: when the
    step collides/slides (0xA3D23C nonzero, or actor +0xB9 bit 1) the step length (0xAE3140) is compared with
    [field+0x14] (shorter = "stuck", returns 4), 0xC8 and 0x5DC. Half-length steps at 60 fell under the threshold, the
    walk returned "done" on its first update (watch: state 2 at 0xA42870 then 0 at 0xAE31D0 in the same VBlank) and
    the script went on (next dialog, then flags 0x18 = hidden). Fix: `lsl r0, r0, #1` after the length (IE2
    0xAE34D8/DC in ie2_field.py, IE1 0xB4D5C8/CC in patch60 WORDS, found by the same 6-word pattern). Bench s03c: every
    walker now walks (actor 0: 22528 -> 14432, 704 per 8 VBlanks in both builds, ends within 88-146 units of the
    original); s02: the team walks off screen as in the original (before: stood still until ~1100, then vanished).
  - **Bug 2, fades 2x.** The screen fader (IE2 0xAEA7E0, state 0x085A27E8 + 8 * screen; IE1 0xB53B74, 0x08645540)
    steps once per update; called from the base phase manager's method (IE2 0xA2F060 / IE1 0xAC6310, hook TFADE from
    session 11) and from the adventure manager's copy (IE2 0xB36028 -> call 0xB36038, IE1 0xB924A4 -> 0xB924B4).
    FADE60 (`IE_FADE60=0` = off): both calls skip the step on odd VBlank counts (0x2B3AFC) while the engine delta is 1;
    the title keeps its HPAR rule. IE1 TFADE's non-title path branches into the AFADE cave (no room for a bigger
    TFADE: `layout()` now substitutes `@@<HOOK>@@` with an earlier hook's cave address). Bench: IE2 bus fade-out
    (s03b) black at VBlank 21 in both (before 11), IE1 `loaded.st` clubhouse fade 0x20 per 2 VBlanks in both, map
    images 8-13 VBlanks early instead of 29. Still shorter: the black hold during map loads (loaders advance per
    main-loop pass, as in sessions 5/10): IE2 s03b reaches the Parliament pan 39 VBlanks early (48 before).
  - **IE2 pre-match (player item 2): stadium flyover done, conversation left at 30.** `ie2_s01.st` is the formation
    screen; after B a short pitch shot, then "Saca el lapiz tactil" (passed by touching the bottom screen), then the
    flyover. `ie2_pre.st` = `ie2_s01.st` + `-*10,B*3,-*150,touch:160:120*4` (original build): main screen EventDummy,
    then **iz2_CMainPlayScreenEvent3D** (vtable 0xC16E8C) from VBlank 34 to 525 = the 3D stadium flyover (three camera
    segments), then EventDummy again with the conversation over a still pitch image (bottom screen, from 530). Match
    process 0x15656858 stays state 0 sub 0xD throughout.
    - Cause: the flyover runs in the same Event3D update 0xB2F82C as the special moves, but binds no anim entry, so
      the EVENT3D gate (anim entry 0 speed) never opened. `menucmp --force` showed the camera paced by the delta
      (conversation 518 vs 530 with everything forced, the 12 early = loading).
    - Fix **CAM3D** (`ie2_match.py`, `IE_CAM3D=0` = old rule): the rewrite reads the camera anim player
      [0x08566268] (r4 at that point; object 0x149C60A0): gate open while +0x1E4 (speed) != 0 and +0x1EC == 0.
      +0x1D8 segment index, +0x1DC current frame, +0x1E0 end frame, +0x1EC set at each segment end (flyover 203, 359,
      515; special move 311/314-326). Without the +0x1EC test the special move ran its tail (camera still playing
      after the character anim) at 60 and returned to live play 19 VBlanks early (with taps during the cutscene).
    - Measured `menucmp.py ie2_pre.st "-*700" --game 2`: top 236 images original, 469 patched, all 236 shared, each
      1 VBlank early; 30 vs 60 new top images per second over 60-480; the conversation's first image at 530 in both.
      Special move `duelab.py ie2_duel.st 420 "60-65:touch:50:220;150-155:touch:50:220"`: Event3D 179-338 vs
      178-337 (160 VBlanks both), live play 348 vs 347, 45 vs 78 new top images. Taps during the cutscene (240, 330)
      change its end in both builds (original 353, patched 339 new rule / 357 old rule): input-dependent, not pacing.
    - **Goal shot** (player report after the push: "the goal shot with only the ball going in runs at 30"): same
      Event3D screen, also camera-only. `ie2_goal.st` (= `cst2st.py ie2_celebration_mod60.cst --match`, starts inside
      it): camera segment 2 (end 0x3E000) plays VBlank 1-23 with no anim entry, +0x1EC set 23-35, then the "GOAL"
      anim (entry 0 + camera, 72-188), then state 1 -> 5 -> 0x2B celebration. `menucmp.py ie2_goal.st "-*300" --game 2`:
      CAM3D on 32 vs 19 new top images in the first 60 VBlanks (old rule 19 vs 19, i.e. 30), all 78 originals shared,
      then +2 VBlanks late (old rule -1..-4); celebration bottom images 212/214, 256/256. Covered by the pushed build;
      the start of the shot is not in the state (the player's state was saved inside it).
    - The conversation after the flyover (EventDummy, text over a still image) stays at 30: only the text typing
      would gain, and the text printer steps per update. Same for IE1's pre-match (session 11).
  - **Car-park scene (`ie2_s03c.st`) ran ahead at 60: fixed with VM30 (both games).** Side-by-side video in
    `out/ie123/video/parking_s03c.webp` (left original, right patch, bottom screen, VBlank 1-420, A mashed). No input:
    the walk is identical but 12 VBlanks early (the black map-load hold, known); the first box appears at 192 vs 214
    and its text at 211 vs 238 (text typing itself is the same, 1 step per 2 VBlanks). The other ~10-15 VBlanks come
    from the IE2 event script VM: a linked list of 0x2C-byte commands (status at +8: 0x1000100 running ->
    0x2010100 done; here at 0x156BDFAC..0x156BE2C4), executed by **0xA4A7CC-0xA4A904** (r7 = context, r6 = command;
    loops while [r6+0xA] != 0). Its waits are real time (`sub` of the delta [ctx+0x178] at 0xA4A8D8, e.g. the 28-unit
    countdown at 0x156BE144: 28 VBlanks orig / 29 patch), but every command that yields costs one update: commands
    0x156BE0BC/0E8/114 take 2 updates = 4 VBlanks each in the original and 3 updates = 3 VBlanks at 60; the script
    start, the box opening (11 vs 6 VBlanks after the countdown) and box-to-text (24 vs 19) lose the same way. With A
    mashed, the patch reaches each line earlier and ends one line ahead by VBlank 300. 
    - **Fix VM30** (`IE_VM30=0` = off). The VM's per-update step (IE2 block 0xA4FF18-0xA4FF58 inside a larger function: copies the
      delta [0x08566468] to [ctx+0x178], adds it to [ctx+0x168], walks the list with 0xAE28E8; IE1 **0xB4B268**,
      same block at 0xB4B27C with [ctx+0x174]/[ctx+0x164], delta 0x08609B80). Hook on its `ldr r0, =delta`: while the
      delta is 1, odd VBlanks leave through the function's exit (IE2 0xA50018; IE1 0xB4B368 with r0 = 1 "still
      running"), even ones run it with delta 2 (VMD = FLAG + 0x2C holds it for the original `ldr r0, [r0]`). The VM
      then steps exactly as at 30 (car park: command completions 161/163/167/171/175/203 orig vs 148/150/154/158/162/190,
      the same intervals, offset = the map load).
    - Measured, no input, `ie2_s03c.st`: first box 214 orig / 198 patch (192 before), its text 238 / 217 (211 before).
      Left: the map load (12-13) and the message window opening (box to text 24 vs 19 VBlanks: not a VM command, no
      per-update counter found in heap/bss; ~5 VBlanks per box). A pressed every 90 VBlanks: `ie2_s02.st` line/box
      events 36/34, 48/45, 224/221, 396/394, 576/574, 756/754; `ie2_s03.st` 2 early each; `ie2_s03b.st` boxes 72/52
      (47 before), 164/142 (125), 408/385 (368), 654/618 (596). One press on an even (330) and an odd (331) VBlank
      once the line is typed: next line 3 VBlanks later in the patch both times (4 / 5 in the original): no lost
      presses. IE1 `loaded.st` (A every 45 from 20, `menucmp --game 1 --old`): top images 292/285 ... 472/467 (5-7
      early; 292/279 ... 472/461 without VM30). IE2 field walk (`ie2field.st`, Old 3DS, RIGHT 60 then UP 60): 12504 /
      17728 vs 12520 / 17448, identical with VM30 off.
    - Rebuilt (code.ips 1315 bytes) and cold-booted: IE1 every word "mod" incl. 0xB4B27C, 60 swaps / 60 VBlanks, FLAG 2;
      IE2 all 3929 ina_main2 words "mod", 59 swaps, FLAG 2. **Pushed** to the Retroid (this build, VM30 + CAM3D).
  - **Special-move vs special-move clash looks accelerated (player item 3): open**, no state. Likely another
    per-update step in the match-process state that shows the two names colliding (find it with `duelab.py`-style
    state listing + `menuscan.py` once a state exists).
  - Regressions (bench): IE2 field walk (`ie2field.st`, RIGHT 60 then UP 60): 12504 vs 12520 right, 17575 vs 17448 up
    (+0.7 %), end positions within 32 units; IE1 and IE2 field 60/60 new images walking; IE1 pause menu (`walk.st` X, A)
    and IE2 pause menu (`ie2field.st`): every image in the original order, 1-9 VBlanks early (shorter loads; the IE1 top
    screen now 41/37, 47/39 instead of 41/30); IE1 title idle 330 and IE2 title idle 400 (save_ie2_1212): all images
    shared, constant -4 VBlanks (no drift).
  - Cold boots of the built mod (code.ips 1315 bytes, scripts of session 11): IE1 every word "mod" (incl. 0xB4D5C8/CC,
    TFADE 0xAC6320, AFADE 0xB924B4), 60 swaps / 60 VBlanks, FLAG 2; IE2 (`--ie2`, through the hexagon and the title to
    the Equipo screen) all 3659 ina_main2 words "mod", 59 swaps, FLAG 2.
  - **Pushed** (after CAM3D, rebuilt: code.ips 1315 bytes; IE2 cold boot again all 3659 words "mod", 59 swaps, FLAG 2;
    IE1 code unchanged since its cold boot). The player re-checks slot 02/03 style scenes (team walks,
    fades), followers, and walking along walls. Not committed.

- **Thirteenth session (2026-12-15): IE2 special moves froze between animations (regression of session 12, fixed).** Installed on the Retroid 2026-12-15 (`build_mod.py --push`, md5 checked; previous mod backed up locally in `out/ie123/retroid-backup-20261215/`). Waiting for the player's report.
  - Player report after the session-12 push: "the special moves, fine before, now freeze between animations while the
    sound goes on". Reproduced on the bench: `ie2_duel.st` with taps `60-65:touch:50:220;150-155:touch:50:220`
    (without taps the duel never reaches the special move), per-VBlank probe of the match state, the camera player
    ([0x08566268] +0x1E4 speed, +0x1EC segment ended), the delta and FLAG. Original: Event3D 179-337, +0x1EC set
    314-326. Session-12 build: Event3D 178-**370**, +0x1EC set 312-**359**, the tail at 30 and then 13 VBlanks with no
    new image (the freeze). Restoring single hook words on the bench: VM30 off -> Event3D 178-336 (cause); TFADE off
    -> unchanged.
  - Cause: the special-move scene is run by the same event script VM (IE2 0xA4FF18 block) as the story scenes.
    Stepping it at 30 while the match runs at 60 made it miss what it waits for at the end of a camera segment, so
    the next segment started late (it ended through a slower path). Making VM30 cadence-proof (run when 2 VBlanks
    passed since the last run, instead of even VBlanks) did not change it (Event3D still 178-370): the VM must keep
    the match's own per-update stepping.
  - Fix: VM30 only in the adventure phase (field, story scenes). AFADE (the adventure phase manager's fader call,
    once per adventure update) stamps ADVVB = FLAG + 0x30 with the VBlank count; VM30 runs at 30 only while
    VBlank - ADVVB <= 3, otherwise the VM gets delta 1 as before session 12. IE1 the same (its TFADE enters AFADE's
    cave past the 4-instruction stamp: `@@AFADE@@+16`). VM30's skip exit is now a direct `bne` (same CRO), so the IE1
    cave fits (code.bin/ina_main1 cave space is full: VM30 92 bytes in a 96-byte block). `cst2st.py` zeroes FLAG ..
    FLAG+0x34.
  - Measured: `ie2_duel.st` (taps as above) Event3D 178-336, +0x1EC 312-325 (original 179-337, 314-326); car park
    `ie2_s03c.st` (no input) first box 198, text 217 (as with VM30 in session 12); IE1 `loaded.st` (A every 45 from 20)
    top images 292/287 ... 472/469 (session 12: 292/285 ... 472/467). Bench note: the loading before a special move has
    lag frames (delta 3-8) whose position varies between runs, so compare durations (camera on -> +0x1EC), not
    absolute VBlanks.

- **2026-12-15, duel text (side session): team names cut in the duel panel ("Condicion para ganar").**
  - The "duel" is the random-encounter mini-match: top-screen panel with the condition text and two team-name boxes.
    With the translation every Latin letter took a full-width cell ("R a i m o n"), so "Los Virtuosos del Gol" wrapped
    and was cut ("Los Virtuo / del Gol") and "!Metele un gol al equipo rival!" ran off the box.
  - Text layout function: IE1 0xAB7D24 (IE2 0xA1F408), method +8 of the text manager vtable (r0 = manager, r1 unused
    style literal, r2 = ignored by the original, r3 = per-item style, stack: string, ..., buffer, box width/height in
    px). Manager fields: +0x14 letter spacing, +0x18 line spacing, +0x24 font (0 big, 1 small), +0x28 pitch override.
    Per character: advance sl = fixed pitch sb when sb > 0 (font table 0x264094 / style +8 / mgr+0x28; 10 here),
    else the glyph width (0xA897E0 -> code.bin 0x223D48) through the original proportional path (w / scale - 2).
    Wraps when x + sl > box width. Glyph widths (font 0 and 1, same units): i 2-3, l 2, r 4, u 6, a/e/o/s/space 7.
  - The fan translation patches this function (caves at the end of ina_main1, e.g. 0xC20EC4/0xC20ED8/0xC20FA0): its
    variable width only runs when the caller passes r2 = -1 (-2 = fixed 8), and only the callers it patched pass it.
    Passing r2 = -1 at the duel calls changed nothing (sb = 10 still wins). Its -1 formula moves each glyph inside its
    cell but keeps the cell (the uneven "Centr o campista ex cepcional" gaps in other screens come from there).
  - Patch (patch60 `TEXTW`/`NAMEK`, ie2_match twins, `IE_TEXTW=0` = off): TEXTW on `movgt sl, sb` (IE1 0xAB834C, IE2
    0xA1FA30): for bytes < 0x88 (ASCII and the translation's 0x81-0x87 two-byte Latin glyphs such as e-acute 0x83A0)
    except '/', digits and ':', sl = width + 1 (font 0) or width / 2 + 1 (font 1), capped at sb. NAMEK replaces the
    `blx ip` of the two name calls (IE1 0xBB5E50/0xBB5EF8 r2 = 0x31A/0x330, IE2 0xB6781C/0xB678C8) with a cave that
    sets font 1 and pitch 10 on the manager for the call and restores both (FLAG + 0x40..0x4C); IE2's callers leave
    the pitch 0, which sent font 1 down the squeezed original path ("Vrtuosos").
  - Bench (`abshot.py enc.st "-*199,A*3,-*218" 420 --game 1 --old`; IE2 `out/ie123/ie2_enc.st`, IE_SAVEDIR=
    save_ie2_1212, no input, VBlank 200): IE1 "Raimon" / "Pies ligeros" and the whole condition sentence in their boxes;
    IE2 "Los Virtuosos del Gol" whole in the right box with room to spare. Gaps tried: +1 natural, +2/+3 too wide;
    font 1 without the pitch override = too tight. Mod built on the v3.2 CROs (all original words matched).
  - **v3.2 (IE2) differs**: the translation's v3.2 ina_main2 branches out of this function at 0xA1F584 (`bne
    0xBFD710`: sb = 0, then 0xA1F640) and 0xA1F59C (font 0: `beq 0xBFD760`, r2 = -4 marker), changes 0xA1FB0C
    (`subge` -> `subeq sl, #2`) and patches callers (e.g. near 0xB0C99C, via 0xBFD770). In a cold-boot state with
    the mod (`ie2modenc.st`, scratch; IE_SAVEDIR=save_ie2_1212) the name calls go through NAMEK (lr 0xAC0C4C) but
    0xA1FA2C is never executed: the glyph loop runs elsewhere. Redo IE2 from a disassembly of the v3.2 file
    (`out/ie123/translation/romfs/cro/ina_main2.cro`, caves ~0xBFD700+); the bench dumps `ina_main1/2.mem` are
    v3.1 (IE1's v3.2 function was unchanged where TEXTW hooks, the cold boot proves it).
    The player reports v3.2 itself fixed the blog and the X-menu objective text but looks more aliased/blurry and
    sometimes drops the last letters (v3.2's font `import/sItxInazuma1.itx` and layout, not this patch). Player's
    IE2 save of 2026-12-15 20:40 copied to `out/ie123/save_ie2_1215` (IE_SAVEDIR) for that check.
  - **IE2 v3.2 findings (first pass; fixed in "IE2 v3.2 fix" below)**: loaded v3.2 ina_main2 dumped from a mod cold-boot state to
    `out/ie123/ina_main2_v32.mem` (mod words included). The glyph loop is the same (0xA1FA2C runs, our TEXTW `b` at
    0xA1FA30 is there) but these boxes arrive with sb <= 0: v3.2's 0xA1F584 -> 0xBFD710 sets sb = 0 and jumps to
    0xA1F640, past the pitch override (mgr+0x28), when the text-mode word [base - (0xFFF110AC - 0x24)] is nonzero.
    So TEXTW's fixed-pitch branch never fires and NAMEK's pitch 10 is ignored. Per-glyph log at the join 0xA1FB1C
    (`PAD=0x42FC00 CRO=2 lrlog.py <state> 0xA1FB1C 60 "-*60" "<reg seq>"`; r2 marker [sp+0xAC], r6 x, sl, char):
    the left name (r2 0x396) and the condition text (r2 0x17?) are full-width SJIS (lead 0x81-0x83), advances sl
    3-9 from the glyph width (sl == 1 path: sl = r0), x steps 9/9/4: the wide look comes from the full-width glyphs
    (letter centered in a wide cell) and/or v3.2's own handling, not from the fixed pitch. NAMEK does switch the font
    (names render small) but the gaps stay. Next: see how v3.2's variable-width (-1) branch narrows full-width Latin
    (0xBFD658..0xBFD6B4: sl = cell - (4*cell - 3*w)/8, glyph moved right), and either pass r2 = -1 at the IE2 name and
    condition calls (literal 0x396/0x3AC sites 0xB6780C/0xB678B8, condition caller lr 0xB5F88C) or hook the join to
    use sl = w + 1 and no recentering for lead bytes 0x81-0x83. Bench: `out/ie123/ie2modenc.st` (mod cold boot at the encounter, v3.2 CROs loaded) = modboot
    `--ie2 "...,enc:20000" <out>` (IE2 cold-boot script in modboot's docstring), IE_SAVEDIR=save_ie2_1212.
    `lrlog.py` now takes `PAD=` (cave outside the mod's code.bin PAD; hook.callers allows it).
  - **IE2 v3.2 fix (2026-12-15, second side session)**. Per-glyph log at the join 0xA1FB1C (scratch logger: char,
    sl, r6, slot [sp+0x38], marker, x0 [sp+0xD0], width [sp+0xE8]) showed the layout was already proportional
    (x steps = width + 1) yet the screen showed ~19 px per letter. Halving sl moved letters by only half the x change:
    screen step = dx + 10. Cause: every glyph gets its own sprite slot ([sp+0x38], grid of W/8 columns, entries of
    0x20 at r7) and the panel draws each slot at its grid origin, 8 units = 10 px apart. The original passes the
    position relative to the slot (r3 = 1.25 * (x - 8 * column), y = 1.25 * (y - 8 * row), 0xA1FC1C..0xA1FC6C), but
    v3.2's text mode ([base+0xEEF78] = 1: sb = 0, advance = raw glyph width, all unscaled) takes the absolute x/y
    (`moveq r3, r6` / `streq r8, [sp, #4]` at 0xA1FC80). So every letter got +10 px, and a name of more than 14
    glyphs (name box 112 units = 14 slots per row) went on in slot row 1 = one line down ("Los Plant / cha" was
    really "Los Plantaplan" + "chas" one row lower, at the continuing x). Callers: names lr 0xAC0C4C (NAMEK), the
    condition via 0xB0C8E8 (generic text-box routine, layout call 0xB0C9B0, r2 marker 0xB17) called from the panel
    function at 0xB67768; 0xB5F888 (r2 0x222) is another text, not the condition.
    Patch (`ie2_match.py`): PANEL = FLAG + 0x50, set by NAMEK (1, `namek_src(..., panel)`; IE1's cave is unchanged
    without the argument) and CONDK (2, hook on the `bl 0xB0C8E8` at 0xB67768, lr kept in PANEL + 4 because the
    callee reads stack arguments). CELL (0xA1FC7C, `cmp r1, #1`): in mode 1 with PANEL set, x = r6 - 10 * column,
    y = r8 - 10 * row, condition + 6 px margin (v3.2's leading narrow '¡' (0x83AC, width 2) sat on the box border;
    IE1 has the same, left alone). GAP (0xA1FA48, `cmp sl, #1`): in mode 1 with PANEL set and font 1, advance =
    width - 1 (font 1 widths carry 2 px of bearing: 3 px gaps against 1-2 px in the condition's font 0). Other
    mode-1 text is untouched (dialogs etc. may not draw by slot origin). Bench before/after:
    `out/ie123/abshot/ie2v32_panel_150.png` / `_400.png` (left current mod, right fix; script
    `shots.py`-style single run with all `bench_patches()` words written over `ie2modenc.st`).
    Not covered: a condition long enough to need two lines, and boxes with more glyphs than slots (the layout stops
    at the last slot: 0xA1FBC4 `bhi` to the end), not seen here.
  - **Player report 2026-12-15 22:00 (Retroid screenshots `out/ie123/retroid_shots/`), measured 2026-12-16: the screens
    are IE2, not IE1** (Caravana Inazuma, "Menu / Jugadores", team level 15). IE1 with v3.2 shows its own wording
    ("Ordenes / Plantilla", "Nivel / Jug") and no defect on the bench (`out/ie123/ie1v32_menu.st`). IE2 bench:
    `out/ie123/ie2v32_menu.st` (mod cold boot with the v3.2 CROs and the player's save, `IE_SAVESRC=save_ie2_1215
    modboot.py --ie2 "mash:A:1100,-*100,mash:A:1500,-*60,X*3,-*150"`): pause menu open + team status on the top screen,
    reproduces every reported gap. **None of it is the layout code; it is v3.2's font data.** Findings:
    - Top-screen status (layout function, logged with `notes/glyphlog.py`, IE2 draw step 0xA1FCB4): text is not in
      v3.2's mode 1 (the duel CELL bug does not apply): draw x = 1.25 * (x - 8 * column), same as the original.
      Names: v3.2 encodes its Latin letters and two-letter ligatures as codes >= 0x88 ("Mark" = Ｍ + 0x99DA "ar" + ｋ,
      "Jack" = 0xE66A "Ja" + 0xE253 "c" + 0xE04E "k") and its cave 0xBFD644/0xBFD7F4 (IE1 0xC20EC4) sends codes >= 0x88
      to a fixed cell (0xBFD658: font 1 = 8 units = 10 px) while single Latin letters get round(charW / 1.25). So
      after a ligature the next letter sits too far ("Mar k", "Ja ck", "To d"). Tried (LIGW, hook on 0xA1FB14 / IE1
      0xAB8430 sending >= 0x88 outside the -1 mode to the width path): "Kevin" and "Tod" right, but "Jack" overlapped
      ("Ja dk") because v3.2's own charW for those glyphs is wrong too ('c' 0xE253 charW 5 for 5 px of ink, Latin glyphs
      have ink + 2) and "Mar k" stays (0x99DA "ar" charW 10 for 9 px). Reverted; before/after in
      `out/ie123/abshot/ie2v32_status_ligw_try.png`. The "slant" of "Arietes Maniacos": its 16 glyphs overflow the 14
      slot columns, the last two go to slot row 1 and land 1 px lower (y = trunc(1.25 * (2 - 8)) = -7 + 10 px row
      origin, against 2 for row 0); "Titulo" measures level (bottoms all at the same row: the lowercase x-height reads
      as a slope when upscaled).
    - Pause menu labels and the Pasion/Amistad numbers are not drawn by the layout function but by code.bin's text
      writer 0x206654 (called every VBlank from 0x250398; GetGlyph via vtable +0x40, width from 0x223D48). The labels
      are proportional, and the gaps are INSIDE v3.2's word-piece glyphs: "Datos" = Ｄ + U+6979 "at" + U+8FE5 "os", and
      the "at" bitmap (FONT12) has 4 blank columns between a and t; "Jugadores" = U+8EEB + U+7B98 + U+8CCD ("re", blank
      columns between r and e) + U+5F0A "s". Same in the v3.2 and v3.1 sheets (not caused by fixfonts.py).
      Numbers ("1746P", "219P") use the writer's fixed-width mode ([writer+0x48], cell [writer+0x38], glyph centered as
      (W - charW) / 2 + left): v3.2's negative left bearings (U+FF11 '1': left -5, charW 4) cancel the centering, so each
      digit is left-aligned in a 9 px cell and the narrow '1' leaves a hole ("1 746P", "21 9P").
    - So the fix belongs with the font fix (`fixfonts.py`, outside the repo, archive.fa FONT12/FONT8): squeeze the
      inner blank columns of v3.2's word-piece glyphs and set their charW/glyphW to ink + 2 (the Latin rule), and give
      the fullwidth digits left = (charW - ink) / 2 style metrics for the fixed cells (check the proportional uses of
      digits: "Jugadores 13", dialogs). Needs the list of codes v3.2 repurposed (a blank-column heuristic also catches
      real kanji such as 川, 儿, 宀): take it from the translation's text tables or by diffing against the untranslated
      Japanese font. Done 2026-12-16 outside the repo (see Current status). Two attempts made things worse:
      changing charW (v3.2 applies its own per-pair offsets: "Inve ntario") and touching FONT8 (its pieces sit in
      fixed cells).
    - Tools: `notes/glyphlog.py` (per-glyph log at the layout draw step, `--ie2`, `--patch` = current sources' words
      over the state, `--shot`; cave in the dead code.bin POOL 0x235000 because a cave in the ring's own bss page made
      the JIT recompile on every store = the run hangs), `notes/memdump.py` (CRO dump as loaded: `out/ie123/
      ina_main1_v32.mem` = IE1 v3.2 + mod), `modboot.py` takes `IE_SAVESRC=<save dir under out/ie123>`. Fonts in RAM:
      `out/ie123/font/tools/fontram.py` with ver "layer" (the fixed sheets); blanking them blanks every text, menus
      included (all of it is font-drawn).
  - Not covered (other renderers, TEXTW does not touch them): letter-spaced names in the pause/status menus ("Ma rk",
    "1 3 1 8 8 P") and the DUELO banner's player tags; the translation's -1 mode gaps. A session of its own.

## States (`states/`, not in git, cheats off)
| State | Where |
|---|---|
| `boot1500.st`, `menu.st` | Old 3DS: opening / game selection menu |
| `loaded.st`, `t2.st`, `walk.st` | Old 3DS: IE1 overworld, clubhouse area (`walk.st` near Raimon's field) |
| `enc.st`, `match0.st`, `match1.st` | Old 3DS: random encounter "Pies ligeros" (pre-match / kick-off) |
| `zeus_ko.st`, `zeus_play.st` | New 3DS: from `.09.cst`, extra-time kick-off / just started |
| `duel1.st`, `duel2.st` | New 3DS: duel Axel vs Ares (command prompt) |
| `ie2field.st` | Old 3DS: IE2 (Ventisca) field, Raimon's entrance, from `menu.st` + the player's IE2 save |
| `ie1_menu.st`, `ie1_team.st` | Old 3DS (from `walk.st`): IE1 pause menu open / Plantilla submenu open (session 10) |
| `ie1_title.st` | New 3DS, save `save_ie2_1212`: IE1 title screen just after START (logo intro, menu) |
| `ie2_title.st` | New 3DS, save `save_ie2_1212`: IE2 title logo intro (from `ie2_menu.st`: touch IE2 twice, START x3; session 11) |
| `ie2_s01.st`, `ie2_s02.st`, `ie2_s03.st`, `ie2_s03b.st`, `ie2_s03c.st` | New 3DS, from the player's Retroid states of 2026-12-14 (`cst2st.py`): IE2 mini-match formation screen / statue terminal event / caravan event and its Parliament part (session 12) |
| `ie2_pre.st` (`ie2_s01b.st` = the same + 600, scratch) | New 3DS: IE2 pre-match right after the stylus prompt, stadium flyover from VBlank 34 (session 12) |
| `ie2_goal.st` | New 3DS: IE2 goal scene (Event3D) near the end of the ball-into-goal shot, then GOAL anim and celebration (from `ie2_celebration_mod60.cst`, session 12) |
| `out/ie123/ie2v32_menu.st`, `out/ie123/ie1v32_menu.st` | New 3DS, mod cold boots with the v3.2 CROs: IE2 (save `save_ie2_1215`) caravan, pause menu open + team status; IE1 (save `save`) field, pause menu open (2026-12-16) |
| `ie2_menu.st`, `ie2_ko.st`, `ie2_duel.st` | New 3DS, save `save_ie2_1212` (IE_SAVEDIR): hexagon menu / IE2 encounter live play after kick-off / live play then duel + special-move cutscene (see "seventh session, part 2") |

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
- Live play at 60 (session 6): `live.py` (original vs LIVE60 per VBlank, EXTRA=addr:type columns),
  `compact.py` / `compact_check.py` (cave space in ina_main1), `ghidra_m1.py` (decompile ina_main1),
  `live_catalogue.md` (per-update sites still to do). `IE_LIVE60=0` = build without live play at 60.
- Special-move cutscenes (session 5): `cut.py <state> <phase> <frames> [--patch] [--npy --tag t] [--rows
  --w addr,...] [--force a-b]` replays an autoplay state with its taps (phase = the state's frame),
  `cutcmp.py <tagA> <tagB>` best-matching frame of A for each frame of B, `cutanim.py` Event3D anim
  entries (state, frame), `cutcall.py` LR logger during a replay, `cutdump.py` memory dumps at frames,
  `cscan.py`/`cscan2.py` per-update counter scans, `refs.py <addr>` static branches/literals to it.
- Duels and AI rate (session 7): `duelab.py <state> <frames> "<script>"` match-process phases (state/sub,
  VBlanks, new images) original vs patched; `statedur.py <state> <frames>` player-state episodes both builds;
  `port2.py [radius]` (env FUZZY=1) IE1 match sites -> ina_main2 by instruction pattern.
- IE2 matches (session 8): `ie2_match.py` (patch), `IE_GAME=2` for matchab/live/duelab, `modboot.py --ie2`.
- Menus (session 10): `menucmp.py <state> "<KEYS*n,...>" [--game 0|1|2] [--force] [--old] [--tag t]` first VBlank of
  each image original vs patched + best original frame for each patched frame (`--force` holds the gate open to
  see how an unpatched scene would pace); `period.py <state> <n>` period of a looping animation both builds;
  `menuscan.py <state> "<keys>" <from> <to>` per-update counters in a window; `lrlog.py <state> <func> <n> "<keys>"
  [reg]` LR/register logger with the cave assembled before the core starts. `IE_MENU60=0` = build without menus.
- Session 12: `cst2st.py <in.cst> <out.st>` clean bench state from a Retroid state saved with any mod build;
  `abshot.py` original | patched screenshots at the same VBlanks; `abdump.py` per-VBlank memory dumps of both builds.
- `pace.py <state> <n>` per-frame change pattern of both screens; `force.py` same with a word
  forced; `diff12.py dump|cmp` snapshots of bss + heap + linear heap; `watch.py` debug-core
  watchpoint; `fpsobj.py` cSysFPS dump.

## Lessons
- A bench cave must not share a guest page with data it writes every call (e.g. a ring buffer in the bss tail): the
  JIT sees the store as self-modifying code, recompiles, and the run crawls (minutes per VBlank). Put the cave in dead
  code.bin (patch60 POOL) and the buffer in the bss tail. Likewise compute patch words before the core starts.
- Before patching text spacing, render the glyph bitmaps (`out/ie123/font/tools/bcfnt.py`): a translation's
  "letter gap" can be inside one glyph (v3.2 draws "at", "re", "Ja" as single word-piece glyphs).
- Text that looks "too big and spread out" in a translated Japanese game is usually a fixed per-character pitch made for
  full-width glyphs: log the advance (pitch, glyph width, character, caller) inside the layout loop with an LR-logger
  cave whose `reg` is a small instruction sequence, then give Latin bytes their glyph width. A font switch around one
  call (save/set/restore the manager's fields in a cave that replaces the `blx`, stack untouched) shrinks one box only.
- `hook.word_at` reads ina_main1 unless `CRO=2` is set: a logger hooked in ina_main2 without it re-executes a wrong
  word and hangs the bench. A bench cave in the bss tail must not overlap `hook.BUF` (0x42F800-0x42FA08).
- **A pacing hook on shared engine code needs a scope.** The event script VM serves both story scenes and the match's
  special-move scenes; VM30, meant for the story, broke the special moves. Gate such hooks on the phase they were
  measured in (ADVVB stamp from a phase-only call site) and re-measure every scene type the code serves.
- A scripted walk that "never starts" at 60 is not a timer: dump the actor table of both builds (`abdump.py`), watch
  the actor's state byte, and follow the first divergent branch (debug-core read/write trace of the actor, both builds,
  same update). Here a per-update step length was compared with a fixed "stuck" threshold.
- A story script VM whose waits subtract the delta still runs ahead at 60 when commands yield one update each:
  run the VM on the 30 Hz updates only with a doubled delta (one hook on its delta load), not each wait.
- A cutscene with no character anim (camera-only flyover) can share a screen with gated cutscenes: key the gate on
  the camera anim player (speed and its "segment ended" flag), not on the character anim entries. Check a cutscene
  with and without taps during it: taps can change when it ends in both builds.
- Any fixed threshold on a per-update distance (stuck/slide checks, "moved less than X") breaks when steps are halved:
  scale the measured value, not the threshold literal, so both builds compare the same real-time quantity.
- Screen faders that step once per update are shared by every scene: a parity skip (odd VBlank while delta is 1) at
  each call site fixes all 60 Hz scenes at once. Check every caller (`refs.py`): each phase manager has its own copy.
- A scene whose logic is a script VM: gate the VM to the 30 Hz updates (DEC-style) and halve only the animation dt;
  then skip the input read on the skipped updates, or presses that start on them are lost (edges per read).
- "Which code runs this screen?": every scene is a screen object under a phase manager; read the managers the main
  loop dispatches (log r0 at the dispatch), then [mgr+0x2C]/[mgr+0x30] and name their vtables through the GetName
  stubs. A cave on the manager's dispatcher with a vtable whitelist opens the gate for a whole family of screens.
- CRO vtable slots are rewritten by the relocations at load: hook the function entry (`b cave`, the cave repeats
  the moved instruction and branches back), never the slot.
- Static screens look animated in pace counts: the bottom screen's pixel (359,0) toggles on every buffer swap. Mask
  it before counting new images or looking for animation periods.
- Count-per-update input code (auto-repeat) is easy to miss: hold a direction in a menu and compare repeat VBlanks.
  Making a counter real-time (+ delta, thresholds doubled) needs a cap on delta, or one load hitch fires it.
- Compute patch words (anything that calls `hook.assemble`) before creating the emulator: forking with the core
  loaded is extremely slow.
- A scene that "runs too fast" after a gate change: first list the state sequence of both builds (state byte per
  VBlank), then watch the state byte's write in the original: the writer sits right after the per-update countdown.
- Porting between the IE CROs: once one function pair is known, struct offsets often shift by a constant (IE2
  mgr = IE1 + 0x40 around +0xB40): grep the known IE2 function for the shifted offsets before scanning RAM.
- A scan of "per-player words that change" can land in the next player's entry when sub-structs are packed
  arrays (IE2's 0x20-byte [p+0xE8] entries): check the stride between players before naming a field.
- A scene whose systems already step by the engine delta needs only the gate, but check what it
  polls: loaders that advance once per main-loop pass finish in half the VBlanks at 60. Open the
  gate only once the scene's own content is ready (here: the anim player's speed is nonzero).
- When cave space is gone, rewrite the hooked function's tail in place: leftover `nop`s from the
  port, a tail call turned into `bl` + the existing epilogue, and a cave that answers in the flags
  (`ands`) instead of a register saved 3 words here. FLAG can carry parity: set 2 and 3 in turn
  (the gate takes 1 off per frame), so a per-update tick can run every other update.
- Bench cutscene frames render at ~3 fps in software: compare top-screen snapshots per frame
  (`cut.py --npy`, `cutcmp.py`) instead of PNG screenshots, and run every long measurement in the
  background. Autoplay states need the same taps replayed (`cut.py` phase), or nothing happens.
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
- A fixed-step AI that lets one player decide per update (round robin) doubles the team's decision rate at
  60 Hz even when every timer is right. Gate the whole "who thinks now" section on the 30 Hz updates, not the
  decision function: skipping the decision itself leaves the request pending and the player re-asks next update.
- Compare AI or RNG activity only before the two builds' matches diverge (cumulative counts per 30 VBlanks
  from the same state); totals over 20 s are dominated by divergence (possessions, stoppages).
- A screen whose timing waits on a per-update fader or a sub screen (IE2 title: sub-screen keyframes, the screen
  fader 0xAEA7E0) is not fixed by halving dt in the main screen: find what the visible step WAITS on (the state
  machine's poll, e.g. `vt+0x5C` -> fader busy byte) and skip that per-update step on every other 60 Hz update.
- A method called once per screen (r1 = 0/1) runs twice per update: a counter undo there must check the screen index.
- Before porting a scene, check it has something to gain: `menucmp --force` new images per 60 VBlanks and
  `period.py --force`; a static dialog at 60 adds swaps but no image.
- `until ! pgrep -f name` in a background shell matches its own command line and never ends: wait on a
  file (`until [ -s out ]`) or `pgrep -f "Python.*name"`.
- Text spaced wrong on screen while the layout's x looks right: change the advance and measure the screen step
  (pixel columns of the screenshot). Here "step = dx + 10" showed a per-glyph sprite-slot origin added on top of an
  absolute position, not a width problem.
- Translated text over an untouched video: diff the whole archive.fa against the Japanese dump (sizes + bytes,
  ~1 s with the B123 parser) instead of guessing names. Here the video and its .dat were Japanese and the text
  was a separate bottom-screen picture (`title_movie_bg`) drawn under the movie.
