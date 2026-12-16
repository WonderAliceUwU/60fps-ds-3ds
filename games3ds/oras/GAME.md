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
- **2026-12-14: the two battle flickers the player saw on the Retroid, found and fixed on the
  bench; release rebuilt, not on the Retroid, not pushed.**
  - **Intro-start flicker = the leaf swirl at 2x.** nw::gfx particles step a fixed 1 per scene
    update (0x305824: frame ctrl frame = wrap(frame + step), lists +0xDC and +0xCC; the particle
    sim 0x2E81AC takes dt = new frame - old frame), so at 60 the encounter swirl ran twice as fast
    (patch VBlank k = original frame 2k, diff 0.0, for ~40 VBlanks), then switched to 1:1 when the
    battle started: that switch is the "flicker, then settles". Fix PSTEP / PSTEP2 (code.bin,
    gated, shared cave): halve the step at the two `vadd s2,s0,s1` sites 0x30585C / 0x3058A8 when
    boosted. Now patch 217/220 = original 242, 223/226 = 248 ... 1:1, diff 0.0-0.4. Affects every
    nw::gfx particle (field and cutscenes too; expected to be right, not measured there).
  - **Throw flicker = the camera position sampler.** The close-up -> throw shot is a cut between
    camera frames 12 and 13. The position goes through a third thunk, 0x6F3D58 -> 0x4CCBD0
    (type-5 transform sampler, writes a 3x4 matrix through the core sampler), which CUT never
    covered: at frame 12.5 the position blended while the target snapped (one VBlank of sky).
    At 11.5 position and target overshot (Hermite between a near-static segment and the cut) and
    showed a different background for one VBlank. Fix: CUT now also flags a "hold" (|f(n+1)-f(n)|
    under a quarter of a neighbour step) and records the snapped frame n (CUTN, HB+24) and VBlank
    (CUTV, HB+28); CUTB0 ("word" hook on 0x6F3D58) samples the position at n when the frame's
    integer part is CUTN and CUTV is at most 2 VBlanks old. Probing the matrix sampler with CUT's
    8-byte buffer corrupted the stack (first try hung), hence the shared CUTN. Freeze tests (step
    0, frame forced) proved both spikes were camera-frame driven; the throw task 0x775354 state
    change (threshold 12.0) was not involved.
  - Measured: battle14.st patch VBlanks 54-72 per-VBlank change all -15/-16 until the throw view
    at 64 (before: +72 at 63, -18 at 61). Full mod from `preenc14.st` (wild Wurmple, `CLEAN=1`):
    no outliers except the natural flash. `cadence14.py bcad`: held 0-1 everywhere, clip 0.75-0.99
    (0.75 at 1000-1100 is the textbox: text one letter per 2 VBlanks; scene rows alone 0.88).
    `t_battle14.py patch 400`: menu at 319. Field walk 18 units / 14 VBlanks both. Truck intro
    `cmp tr` constant -2 (two -3 also without PSTEP: pre-existing). Release rebuilt: code.ips
    3529 bytes, DllBattle BPS 1002 (room: code.bin 0x6d8/0x7f0, rodata pad 0x344/0x35c,
    DllBattle gap 0x2b0/0x2c4). Cold boot of the rebuilt release (`relcheck14.py continue 2500`):
    DllField 60 Hz 250/250 from 1250, walk 56/56 at 60 Hz, as before.
  - Bench tools: `t_event14.py` with `CLEAN=1` (orig: a save dir with no mods; patch: the built
    CROs spliced into a copy of the update .app, because LayeredFS no longer applies after
    `load_state`); `preenc14.py` writes a state some VBlanks before an encounter loads
    (`states/preenc14.st`, 151 VBlanks before DllBattle; keys to the battle:
    `LEFT*16,RIGHT*28,LEFT*28,RIGHT*28,LEFT*28,RIGHT*23,NONE*450`).
  - Not done: the grass-encounter audio crackle (host lag, see below); 2 held VBlanks in the
    field fade before DllBattle loads (30 Hz while no battle CRO), minor.
  **Next:** install on the Retroid and check the throw, the intro leaves, move effects.
- **2026-12-14: battles at a real 60 (doubled timelines), bench-verified, not yet on the Retroid.**
  Ideas from Schlemmes' community patch, reimplemented (credit them; none of their files here).
  SEQ (battle SeqSys on even VBlanks), TASK (view tasks on even VBlanks) and APPEAR are dropped;
  everything now runs every VBlank with doubled lengths. New hooks in `patch60_14.py` (block
  "Battle at a real 60"):
  - SQD (SeqSys Load 0x3C54B4): when boosted and the caller is DllBattle (lr at [sp+28] in
    0x6F3000..0x803000), double the sequence length +0x18 and every command's start/end.
  - SQDSP / SQDSP2 (command dispatch `blx r3` in Update 0x3C5344 and Seek 0x3C51CC): set the DSP
    byte (HB+13) while a seq command runs, so callees that would double a duration again (TVEC1,
    DLY1/2) leave it alone: the command's own length is already doubled.
  - C133A/B (DllBattle handler 133, 0x784280): it sets a sequence's length and seeks it from
    payload ints; double both (without it the attack sequence ended at half length).
  - DLY1/2 (delay-task creators 0x74DD0C / 0x74DD74): double the count unless DSP.
  - C104A/B, C105A/B (handlers 104/105: default 40 and const 5 doubled), SND1/2 (`cmp #0` sites
    of a per-update count: halve it first): Schlemmes' DllBattle halvings, as gated hooks.
  - CAM (override of the camera step add 0x729E88): halve the step +0x1B8 when boosted (the
    camera frame +0x1B0 now advances every VBlank). CUT / CUTB1 / CUTB2: the curve sampler
    0x4C2D90 is reached from DllBattle thunks 0x6F3D60 (vec3) / 0x6F3D68 (scalar) with CUTF set;
    at a fractional frame it checks n-1..n+2 and samples frame n when f(n+1)-f(n) is a cut
    (> 4x the neighbour steps), so half frames never blend two camera shots.
  - Cave room: code.bin padding full, so caves reached only from patched CROs spill into the
    rodata page padding 0x5EBC24..0x5EBF80 (`RO_CAVES`, executable on Azahar; bench logging
    caves moved to 0x5EBF80+); hooks can share a cave (`SHARE`).
  Measured (bench): `cadence14.py bcad` (now also prints "clip" = ratio with one-VBlank cuts
  clipped, and "held" = VBlanks with no change between moving ones): patch held 0-1 in every
  100-VBlank segment (old build 4-31 in intro/attack; original 22-44), clip ratio 0.87-1.00
  where things move. Remaining parity differences are not judder: the Pokemon's appear shake
  (Trans 0x7C370C, sin at 90 deg per original frame = 7.5 Hz) is now sampled at 45 deg per
  VBlank, and message text still appears one letter per 2 VBlanks (the original text speed).
  `cmdlog14.py` (new): the attack's seq commands span 84 VBlanks in both (500-584 vs 539-623).
  `tasklog14.py` spans orig/patch: throw 224/219, appearance 100/99, grow 58/59, 0x771888 68/69,
  0x771EBC 26/24, 0x771E2C 30/31 (old build had several 2x). `t_battle14.py`: command menu at
  318 (original 326). `t_end14.py` (new): DllBattle unloads at 1170 vs 1100 original (no early
  end; +70 is A-press quantization: the patch's later message phase lands on the next A).
  Regressions: field walk (`ab14.py field14.st RIGHT 84 0x0824A864 14`) 18 units per 14 VBlanks
  in both; truck intro `intro14_2000.st` 600 VBlanks (`t_event14.py cmp tr`) constant offset -2
  as before. Bench trap found on the way: CUTB1/2 first hooked the DllBattle import thunks as
  plain "b" hooks; DllField sits at the same base with the same `ldr pc,[pc,#-4]` there, so
  `ab14.apply14` patched DllField too and the field hung. They are "word" hooks now (checked by
  the linked word, like MOTB; `build_mod.WORD_HOOKS`). The mod itself was never affected (BPS
  only touches DllBattle.cro). Release rebuilt (`make_release14.py`): code.ips 3245 bytes
  (caves in the rodata padding included, checked against `layout()`), DllBattle BPS 996 bytes.
  Cold boot of the rebuilt release (`relcheck14.py continue`): DllField at 60 Hz 250/250 per
  250 VBlanks up to 6000, walk 56/56 at 60 Hz (same as the previous build). Not pushed to GitHub.
  **Installed on the Retroid 2026-12-14** (`load/mods/000400000011C400/` = release14 folder, md5
  checked; previous mod backed up locally in `out/oras14/retroid-backup-20261214-prereal60/`).
  **Player report (Retroid):** battles now feel truly smooth. Open: a little flicker during the
  Poke Ball throw; at the start of the battle intro the screen flickers, then settles at 60;
  wild encounter start (tall grass) has crackling audio for a moment (host lag on the Retroid:
  the emulated CPU never overruns, see the frame-skip entry), then fine.
  **Next:** the player checks battles on the Retroid (intro fly-in, attacks, HP/EXP bars).
- **2026-12-14: "battles stutter but Azahar shows 60" (player report), measured.** Two suspects:
  (a) the game's own frame skip, (b) parts of battle still moving at 30 inside the 60 Hz image.
  - (a) is **not** it on Azahar. v1.4 draw (0x10E55C..0x10E684) is timed with GetSystemTick; with
    [sys+0x1C]+0x1FD == 1 (set in battle14.st) an overrun of 16666 us sets the skip byte +0x1FE
    and the next draw is skipped (0x10E538). `notes/skip14.py` (debug core: watch on +0x1FE writes
    and +0x1FC reads = one per finished draw), battle14.st with A mashed: patch 0 skips in 1200
    VBlanks, 391 draws in 400 VBlanks at 60 Hz (9 without a draw); the same at core option
    `citra_cpu_clock_percentage` 25 (core values 100..400; Azahar's GPU costs no emulated time, so
    the emulated CPU has ample headroom). So Azahar's "CPU Clock Speed" setting should not change
    battle smoothness; if the Retroid shows speed < 100 %, that is the device, not the game.
  - (b) **is** it. `notes/cadence14.py <tag>` on a t_event14 recording (battle14.st,
    `NONE*330` + 20x `A*2,NONE*38`, tag `bcad`): mean top-screen change on even vs odd VBlanks per
    100 (original: ratio 0.00 everywhere = pure 30). Patch: battle intro 0.21 / 0.75 / 0.54, idle
    command menu ~0.95, attacks 0.29 / 0.71 / 0.14 / 0.54. So most motion of the intro camera
    fly-in and of move animations still changes on one parity: that is our SEQ/VDLY/TASK design
    (battle SeqSys, sequence delays and view tasks run on even VBlanks), i.e. a 30 fps cadence
    inside a 60 Hz image, which looks like stutter. **Done (entry above):** move battle to
    doubled timelines (Schlemmes' approach: SeqSys parse doubles length/command start/end, counter
    every VBlank; then SEQ goes and their DllBattle seq-command halvings come in; see the "Decide
    first" note of part 1 below), then re-measure with cadence14.py (target ratio ~1 in intro and
    attacks) and t_battle14.py (no early end).
- **2026-12-14: v1.4 release is now only the mod folder, no cheat (like Inazuma's).** The VBL
  hook (0x106860, every VBlank) does what the enabler cheat did: ENABLE = 1, and if the CRO at
  0x6F3000 is the patched DllField (size 0x143000, DUR word at 0x775148 != original E1C421B0) or
  DllBattle (0x10A000, MOTB thunk 0x6F4988 != E51FF004), sys+0xD = 0. The CRO is found through
  RO's loaded list from the static CRS pointer 0x617290 (+0x88 next, +0x90 size), so nothing
  unmapped is read when no CRO is at 0x6F3000; field/battle run after the heartbeat part so they
  always win. **"Hold R for 30" removed at the player's request** (the game's held-buttons word is
  0x08C3FD84, R = 0x100, if a toggle is wanted again). `patch60_14.CODE_ENABLER` marks the build:
  bench scripts (t_battle14, t_event14, ab14, tasklog14) only emulate the cheat for older builds.
  `make_release14.py` no longer writes `release14/000400000011C400.txt` (deleted); the player page
  has no cheat step (and says to switch the old cheat off); `game.json` label "Azahar mod".
  code.ips 2568 bytes; DllBattle BPS changed (caves that overflow into code.bin moved), DllField
  BPS unchanged. Before (previous build + emulated cheat) / after (no cheat), original in brackets:
  field walk 18/14 units per VBlank both (18); battle intro to command menu 319 / 319 (326);
  truck intro `intro14_2000.st` 600 VBlanks identical image offsets (-2, constant) in both; truck
  exit with the white fade (`n_2250`) same slope, constant offset -10 before / -8 after, no drift.
  **Cold boot, no cheat** (`notes/relcheck14.py`, fresh save dir with only `release14/<TID>` in
  load/mods): new-game intro DllSangoIntro+DllSequence 250/250 VBlanks at 60 Hz from VBlank 1250;
  Continue -> field: DllField 500/500 at 60 Hz (so the DllField BPS was applied: the check needs
  the patched word). Walking with R held stays at 60 Hz (56/56; R does its own in-game thing, the
  player did not move right with it). The "LayeredFS patched" count of azahar.log read 0 here
  (log line not found by that grep; the 60 Hz in field proves the BPS). Not pushed to GitHub. **Installed on the Retroid 2026-12-14** (player's
  request): `load/mods/000400000011C400/` = `release14/000400000011C400` exactly as players get it
  (code.ips + romfs_ext BPS, no romfs/ CROs; md5 checked); cheats file = "Sin contornos v1.4"
  only (enabler cheat removed). Previous mod (romfs CROs) + cheats file backed up in
  `out/oras14/retroid-backup-20261214-cheatbuild/` (local, not in git). Waiting for the player's
  report: no cheat needed, 60 fps in field/battle/intro, R no longer drops to 30.
- **Back on the README (2026-12-14, player's request), now as v1.4:** row -> `release14/`
  (`notes/make_release14.py`: build_mod --v14, then exefs/code.ips + `romfs_ext/<cro>.bps` (Azahar
  applies BPS to RomFS-root files, all ORAS CROs are there; no game data shipped) + the cheats file).
  Checked on the bench: Azahar logs "LayeredFS patched file" for all 9 CROs of the update RomFS
  (the base RomFS errors are harmless), field boots, DllField's DUR word = the enabler's value.
  `status_note` and the README "Credits" section thank Schlemmes. The v1.0 release stays in
  `release/`.
- **TODO (parked 2026-12-12, next big ORAS task): the best patch on v1.4.** The Retroid now runs
  v1.4 (update installed) with Schlemmes' community patch (see "Community work"). Plan: (1) port our
  `patch60.HOOKS` to v1.4 (code.bin shifts in `notes/community_patch.md`; v1.4 code.bin in
  `out/oras14/code.bin`, decrypted update kept locally; CROs found by pattern, they all differ);
  (2) then merge with Schlemmes' approach using what we know: keep their intro, Poke Ball throw,
  cut-aware curve interpolation and extra scenes, and fix their issues with our hooks (battle ends
  early, sparkles, slow walk, walking slightly fast). Bench: `out/oras14/bench/save` boots v1.4 +
  mod (Emu3DS needs the v1.4 first code page, see community_patch.md). Do not publish their files;
  credit them if any of their code ideas are used.
- **2026-12-13: step (1) done in code: our patch ported to v1.4** (`notes/patch60_14.py`, same
  HOOKS and cave sources with v1.4 addresses). `notes/port14.py` finds every hook by a masked
  instruction window (B/BL imm and pc-relative literal offsets masked) that must be unique in the
  v1.4 binary; repeated code (3 TransVec::Start variants) is matched by rank, import thunks through a
  caller's `bl`. All 38 sites found with the original word intact (only MOTC/LSRV2 differ, they are
  `bl`s). Shifts are NOT constant inside a CRO (DllBattle -0xB3C..+0x278, DllField +0x64..+0xA8).
  Cave constants (`CONST` in patch60_14.py): SYS 0x08C69094, VBlank counter 0x08C3FEA4, motion
  Update 0x3BFCBC, Move3DModel vtable 0x7FAC30 (read at runtime), etc. Caves 4-byte aligned fill
  0x579810..0x579FF8 of v1.4's 0x7F0-byte text padding (8 bytes left: new caves need another
  place). `build_mod.py --v14` writes `out/oras14/mod/` (code.ips + DllField/DllBattle + enabler with
  flag `20C690A1`). v1.4 CROs: `port14.py --extract <update .app>` -> `out/oras14/cro/` (the bench's
  installed update `.app` is a decrypted NCCH). Bench: `notes/emu14.py` (v1.4 Emu3DS),
  `notes/boot14.py` (clean boot, no mod: `out/oras14/orig/save`), `notes/ab14.py` (orig vs
  patch60_14 in RAM).
  **Bench result (field14.st, v1.4 no mod, Route 101):** all 24 field/code.bin hooks written, engine
  at 60 Hz, player X (same address as v1.0, 0x0824A864) moves 18 units per 14 VBlanks walking and
  31.5 per 14 running in both original and patch = same speed as the original.
  Slow walk (`notes/t_slowwalk14.py`, circle pad 0.4/0.5/0.7): X speed and walk-anim frames per
  VBlank equal to the original (0.5085/0.5000, 1.1217/1.1217, 2.4339/2.4339), so WSTEP works on
  v1.4 (Schlemmes' patch does not handle slow walk). Move3DModel vtable 0x7FAC30 confirmed (player
  0x08299554, 223 curves, as in v1.0); no sparkle models (< 64 curves) near field14.st, so STEP's
  sparkle path is checked by code only (Littleroot: Retroid test).
  **Battle** (`states/battle14.st`: wild Zigzagoon Lv2 vs Shroomish Lv39; field14.st DOWN*600,
  then `notes/encounter14.py <state> <out> LEFT,RIGHT "LEFT*48"` in the tall grass; the grass is
  south-west of field14.st, not north (ledges)). `notes/t_battle14.py`: intro up to the command
  menu 330 VBlanks original vs 325 patch; one attack -> "fainted" -> EXP -> back to the field
  follows the same script: field back at VBlank 1656 original vs 1639 patch (the 600-VBlank
  wait + inputs included; ~950 VBlanks of battle, 1.8% shorter, like v1.0's 866/871): no early end.
  30 hooks in battle (14 code.bin + 16 DllBattle). Bench bug fixed in `ab14.apply14`: a word hook
  must check the linked word, not the thunk instruction (all thunks share it: MOTF had been
  written into a DllBattle thunk). The mod (file-based) was never affected.
  **Installed on the Retroid 2026-12-13** (player's request): `load/mods/000400000011C400/` =
  `out/oras14/mod` (exefs/code.ips + romfs/DllField.cro, DllBattle.cro); cheats file = "Sin
  contornos v1.4" (as it was) + the v1.4 enabler (`*citra_enabled`). Schlemmes' mod and the
  previous cheats file backed up in a local backup (oras-retroid-20261213-schlemmes) to restore it.
  **Next:** (a) player report on the Retroid (walking, slow walk, Littleroot sparkles, battles,
  Poke Ball send-out; intro/cutscenes stay at 30 with ours); (b) step (2), the merge. Cave space is
  the first problem for (2).
- **2026-12-14: step (2) started (merge with Schlemmes' ideas), part 1 = infrastructure + Poke
  Ball throw.** Their files are decoded only locally (BPS decoder in a scratchpad; nothing of
  theirs in the repo); each idea is reimplemented in `notes/patch60_14.py` with our GATE (so R = 30
  and per-scene gating still hold). Done and measured:
  - **Cave space:** every CRO has zero padding between the end of its text and its rodata
    (page aligned, inside the CRO's executable code region; they use it too). `patch60_14.GAP`:
    caves of DllField/DllBattle hooks now live in their own CRO (DllField 0x7E3498..0x7E4000,
    DllBattle 0x7CAD3C..0x7CB000; overflow falls back to code.bin, fine for the 0x6F3000 CROs).
    code.bin text padding: 0x5A0 of 0x7F0 used, DllBattle gap 0x2A8 of 0x2C4, DllField 0x178 of
    0xB68. Gaps of the other CROs (file offsets): DllSequence 0x14714..0x15000, DllSangoIntro
    0x7028..0x8000, DllTitle 0x1D680..0x1E000, DllSkyTrip 0xCC94..0xD000, Staffroll
    0x59F0..0x6000, DendouDemo 0x3D20..0x4000, ShinkaDemo 0x3CC8..0x4000 (CRO header: segment
    table at 0xC8). Free RAM: the page tail after code.bin's BSS (0x6AE620..0x6AF000).
  - **Heartbeat enabler (VBL, written, no scene uses it yet):** per-VBlank hook on the main loop's
    `bl FrameSystem_Run` (0x106860): while HB (0x6AEF00, VBlank count stored by a covered scene's
    per-update code) is < 8 VBlanks old, ENABLE (0x6AEF04, set by a new enabler-cheat block, 0
    while R) and the game asked for 30, it forces 60 Hz; it restores 30 when the heartbeat stops.
    This is how scenes without DllField/DllBattle (intro, cutscenes, credits...) will get 60 Hz.
  - **Poke Ball throw / send-out (their best-looking part):** ours ran the battle view tasks on
    even VBlanks (TASK), i.e. 30 fps cadence. Now the throw (0x775354), appearance (0x777818) and
    scale-up (0x771C1C) tasks run every VBlank and their counters are doubled when boosted
    (THROW1-3, APP1-5 = their constants; APPEAR dropped since TVEC now doubles that dur). Their
    caller-side doublings of 0x7500E8/0x7503F0/0x75004C/0x7546C4 were skipped: those reach
    TransVec::Start, already doubled by TVEC. `notes/tasklog14.py` (battle14.st) task spans in
    VBlanks, original / patch: throw 224/217, appearance 100/99, scale-up 58/59, delay 58/59.
    Battle intro to the command menu (`t_battle14.py`): 330 original, 322 patch (325 before).
    THROW1-3 are not reached in this wild battle (checked: no change in spans): untested paths.
    Field walk unchanged (`ab14.py`, 18 units per 14 VBlanks in both).
  - `build_mod.py --v14` builds (46 hooks, code.ips 2080 bytes, caves inside the CRO files, enabler
    with the ENABLE block). **Not installed on the Retroid** (it runs the 2026-12-13 port).
  - New bench tools: `notes/tasklog14.py` (battle task spans, `--patch`, env EXCL / TASKX),
    `notes/bootnew14.py` (no-save boot to the new-game intro; `out/oras14/nosave/save`).
  **Next (part 2): intro + cutscenes = DllSequence**, then the small modules, then the code.bin
  techniques. What is known:
  - In the new-game truck intro (VBlank ~2000 of `bootnew14.py`) DllSequence is at 0x6F3000 and
    DllSangoIntro at 0x718000. The DllSequence player update (file 0x13F64..0x140A0) keeps a frame
    counter at [[seq+0xC]+0x2D8] (+r9 per update, clamped at 0x1407C..0x14090) and walks its
    command list (seq+0x20; cmd start +0x18, end +0x1C; vfuncs +0x20 start, +0x2C per update,
    +0x24 end, +0x28 past end). This update is the heartbeat spot. DllSangoIntro reads the same
    counter at file 0x11BC, 0x1B8C, 0x1C0C, 0x2964, 0x2DD4, 0x2E0C, 0x2E88 (they halve the read
    when scaling), plus 0xB50 `asr #4`->#5 and 0x1C8C `mov r1,#92`->#184.
  - Their DllSequence design is a **doubled timeline**: the counter runs every VBlank, code.bin's
    SeqSys parse (hook 0x3C54B4) doubles every sequence's length and command start/end in place,
    int->float time conversions are x0.5 (file 0x8CAC, 0xAFD8, 0xDD88, 0xE808, 0xE950, 0xFE88,
    0x101F8), `end = start + dur` doubled (0x8D84, 0xB0E4, 0xE8A8, 0xEA44, 0xFF18, 0x10298), an
    original x2 skipped (0x56D8, 0xB880), (end-start)/2 (0x1568), two constants -> 0.5 (0xABDC,
    0x1175C), and at 0x13FC4/0x14030 an odd-half-frame rule plus a camera-cut detector.
    **Decide first:** their SeqSys doubling is global, so battle sequences are doubled too, while
    our SEQ/VDLY run battle SeqSys on even VBlanks. Either double only for DllSequence's loads or
    switch battle to doubled timelines too (then SEQ goes, and their DllBattle seq-command
    halvings at 0x773560, 0x7735FC, 0x7746C8, 0x76B580, 0x779D54 come in).
- **2026-12-14: part 2 (intro = DllSequence + DllSangoIntro): new-game truck intro done on the
  bench.** In `patch60_14.py`: SQLOOP (player update: full step on even VBlanks, half step = only
  the per-update vfuncs with local time -0.5 on odd ones), SQT1-7 (the int->float time reads, -0.5
  in the half step), SQS1/SQS2 (their 1.0 -> 0.5), MOTS (DllSequence's own import thunk to motion
  Update at file 0x240, delta x0.5), IDIV (SangoIntro 0xB50 `asr #4` -> one more when boosted; dropped later, see below,
  flags kept), IWAIT (0x1C8C 92 -> 184), and two fixes found this session:
  - **The truck is a H3D skeletal animation** (frame = H3dAnimationSlot +0x28/+0x2C, evaluated by
    0x56DA94 -> 0x4BC748 from 0x3990A4): H3D x0.5 applies in DllSequence scenes too (the
    heartbeat exemption of H3D is gone). "H3D x0.5 hides the truck" was the camera, not the truck.
  - **The camera runs on a second frame controller, FCTL** (0x2FDB6C: frame +0x38 += step +0x40,
    wrapped by the func at +0x4C; only reached through vtables 0x5DB5A0/0x5DB8DC/0x5DBA28, caller
    0x31C760). Chain: camera scene node 0x0828EA34 (local translation +0x78, view matrix +0x148
    built at 0x300090 from 0x315FBC) <- anim binding 0x2E70A4 <- FCTL frame. Hook at 0x2FDB84:
    step x0.5 when boosted. Not called in field14.st; in battle14.st one small anim (clamps at
    2.0 by VBlank 288 in all modes).
  The cutscene heartbeat is now **on by default** (`SEQ60=0` builds without it). Measured
  (`NOA=1 t_intro14.py orig|patch <state> 600 50`, `notes/trk14.py`: truck node 0x08290B28
  and camera 0x0828F5E0): truck and camera positions equal to the original at every 10-VBlank
  checkpoint over 260 VBlanks; DllSequence counter equal (0x08251AF0); 60 Hz 50/50 VBlanks;
  image diff 2-8 over 600 VBlanks of `intro14_2000.st` (truck scene + forest) and 7-10 over 600 of
  `intro14_3000.st` (forest / Tropius / professor text). The text box leads by a constant 4
  VBlanks from the first VBlanks after load_state (30->60 switch in the middle of a scene; bench
  artifact, no drift). Regressions: field walk (`ab14.py field14.st RIGHT 84 0x0824A864 14`) 18
  units per 14 VBlanks in both; battle intro to the command menu (`t_battle14.py`) 321 patch
  (322 without FCTL) vs 330 original. `build_mod.py --v14`: 60 hooks, code.ips 2143 bytes, caves
  code.bin 0x5D0/0x7F0, DllSequence gap 0x24C/0x8EC, SangoIntro 0x58/0xFD8. Not installed on the
  Retroid, nothing committed. **Next:** the other DllSequence cutscenes (check each for FCTL /
  H3D-driven parts and module-specific waits like IWAIT), then the small modules.
- **2026-12-14 (same session, later): part 2 continued, new-game flow up to Littleroot.** Bench
  states made from scratch with `bootnew14.py` + key scripts (not in git: `out/oras14/nb*/`):
  `nb/named.st` (name entered), `nb2/n_250`, `n_1250`, `n_2250` (VBlanks after it: PokeNav scene in
  the truck, doors-open scene, field inside the truck; the rest were deleted), `nb2/exit.st` (walking out: DllSequence +
  DllBackGround + DllFieldDemo). New test `notes/t_event14.py orig|patch <state> "<keys>" <tag>`
  records both screens per VBlank (emulates the enabler, late-applies hooks of CROs that load
  anywhere) and `t_event14.py cmp <tag> [window]` prints the best-match offset and image diff every
  10 VBlanks. `notes/cros14.py` lists loaded CROs (static CRS linked list). Added to `patch60_14.py`:
  - **FCTL2** (0x4822D8, frame controller 3: frame +0x10 += step +0xC, vfunc +0x118 from the slot
    loop 0x4823AC; leaf, so `b` and the cave ends it): step x0.5 only while the cutscene heartbeat
    is fresh (battle already calls it at the original rate). PokeNav doors-open scene (`n_1250`)
    matched after it (offset 0..-3, diff ~0.2; it ran ~2x before).
  - **FADE** (0x11CCA4 in StartFade 0x11CC50, 11 code.bin callers; leaf, `b`): screen fade
    duration x2 when boosted. The update (0x14C5B4) steps the count once per update, so every
    field fade (warps, doors, truck exit) ran 2x before. Truck exit (`n_2250`,
    "RIGHT*90,NONE*30,DOWN*60,NONE*400"): white fade original VBlank 86-177, before 77-123, now
    same slope; the whole exit + Littleroot arrival matches (diff 0.0, constant 4-8 VBlank offset
    from the walk start).
  - **Dropped FDEMO and IDIV** (their 1.002 -> 0.501 at DllFieldDemo 0xA54 and `asr #4` -> #5 at
    DllSangoIntro 0xB50): both are "BGM position / frame-rate request" times (imports 0x44F73C /
    0x44F2AC); they compensate their own frame-rate request change, which we do not make. With
    FDEMO the truck-exit demo ran 2x; IDIV made no difference on the intro states.
  - Event CRO hooks from their patch, ported as gated caves (code-only unless noted): EIN1-3
    (DllFieldEventEntranceIn), ENC (ContactEncount 30 -> 61), RPT (DllReport 0.1 -> 0.05), FISH1-4
    (Fishing), TAKI (Takinobori). **Untested** (no states): EIN, ENC, FISH, TAKI.
  - CROs that load anywhere (all GAP CROs except DllField/DllBattle, list `ANYWHERE`) use file
    offsets with a virtual key base 0x40000000 + 0x100000 * index; `ab14.apply14(bases=...)` maps
    them to the runtime base.
  Known issue: save screen (`field14.st`, "NONE*10,X*2,NONE*40,DOWN*2,NONE*10,DOWN*2,NONE*20,A*2,
  NONE*60", tag save) still leads by 5-11 VBlanks after the menu closes (fade-in and text); not
  FADE, not RPT. Not covered: Staffroll, DendouDemo, SkyTrip (30 natively, untestable here);
  Zukan and the title need nothing (DllField unloaded / only their always-60 needed it).
  Regressions after all of it: field walk 18/14 both, battle intro 322 (orig 330), truck intro
  equal to the original. `build_mod.py --v14`: 71 hooks, code.ips 2367 bytes, code.bin caves
  0x668/0x7F0, 10 CROs in romfs. Nothing committed.
  **Installed on the Retroid 2026-12-14** (player's request): `load/mods/000400000011C400/` =
  `out/oras14/mod/000400000011C400` (code.ips + 10 CROs, checksums verified); cheats file = "Sin
  contornos v1.4" (as it was) + this build's enabler (`*citra_enabled`). The 2026-12-13 port (mod +
  cheats file) backed up in the local backup folder (oras-retroid-20261214-port14). Waiting for the
  player's report.
- **2026-12-11: delivered as an Azahar mod, not as the long cheat.** `notes/build_mod.py` turns
  `patch60.HOOKS` into `out/oras/mod/000400000011C400/` = `exefs/code.ips` (caves + code.bin hooks)
  + `romfs/DllField.cro` and `romfs/DllBattle.cro` (CRO hooks; LayeredFS; Azahar does not check the
  CRR hashes) + `out/oras/mod/enabler.txt` (12-line cheat: force 60 Hz while a patched field/battle
  CRO is loaded, R held = 30; without it the mod is inert). CRO file offset = address - 0x006F3000.
  Import-thunk "word" hooks (MOTF, MOTB, SEQ) become a `b cave` on the thunk instruction (word - 4),
  because RO fills the words at link time. On the Retroid: mod in
  `/sdcard/Azahar/load/mods/000400000011C400/`, cheats file = "Sin contornos" + enabler only.
  Bench: `notes/modboot.py <state> --build` (own save dir `out/oras/modtest/save`, boots with the
  mod, emulates the enabler) then `notes/modcheck.py <state>`: every patched byte of code.bin and
  DllField in RAM, field at 60. Battle with the mod not bench-checked yet (user test pending).
  The patched CROs are game files: never commit or publish them (only the build script).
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
  | `field14.st` | **v1.4** (update, no mod; load with `notes/emu14.py`): Route 101 field, flag 1 |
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
- 2026-12-10 (session 4, part 2): **battle sequence fixes** (all in `patch60.py`, new helper `ODD` =
  "boosted and odd VBlank" from the VBlank counter 0x08C3BEB4, used to run integer per-update work only
  every other VBlank):
  - SEQ: battle sequences (tool::seqeditor, move anims, camera tracks) are played by code.bin
    `SeqSys::Update(sys, steps)` **0x003C4F98**; DllBattle calls it through the import thunk word
    **0x006F427C** with steps = 1 (one caller, 0x0073C2EC). Cave: steps = 0 on odd VBlanks. Seq
    instance: +0x10 alive, +0x14 frame (int), +0x18 length, +0x1C done (frame++ at 0x3C50E4; the other
    player 0x3C4BEC, called from 0x4727A4, is not battle). Turn 478 -> 591.
  - H3D: code.bin **0x00382124** = `gfl::grp::g3d::H3dAnimationSlot` frame advance (+0x28 += step +0x30;
    vtable 0x005DD9F8; material/texture/visibility anims of every H3D model, field too): hook
    `vldr s3,[r0,#48]` 0x00382128, step x0.5. Found with `vstr28_cands.txt` + `t_h3dslot.py`.
  - MSGW: DllBattle BtlvUiMsgWin wait after a message (+0xD4, `subs` at **0x0071DEE4**).
  - IDLE: DllBattle BattleViewSystem idle timer +0x860 (`add` at **0x00731050**, to 65, then a random
    idle anim of a Pokemon).
  - TEXT: code.bin print::MsgWin (vtable 0x005DF748) char pacing: **0x003A5EE8** `add r0,r0,#1` on the
    wait byte +0x29 vs speed +0x28 (global: field dialogue too). Bench: chars now 1 per 2 VBlanks at 60.
  - BWAIT: DllBattle state timer at 0x00726180 (+0x14 of a 5-state object): harmless, no effect on
    the turn length (kept; 0x084725FC countdown).
  - `notes/turnlen.py` after these: menu ready again at VBlank 575 (orig 708), idle timer reset 749
    (orig 871). Remaining fast parts: from the move choice until the message window opens (orig 15->57,
    patch 13->39), and between the end of a message and the move anim (Flash starts ~VBlank 120 at
    60+patch vs ~180 orig). Tasks spawned by sequence commands (counters 1..15 with a 0..1 lerp, e.g.
    0x085537B8, 0x08553810, 0x0855385C, 0x08577834; 0x08577754) still step every VBlank:
    `notes/fastcnt.py <state> <from> <to>` lists such counters under the patch.
  - Bisect helpers kept: `battle_inc_cands.txt`, `code_inc_cands.txt`, `code_inc20_cands.txt`,
    `battle_dec_cands.txt`, `code_dec_cands.txt`, `all_inc_cands.txt`, `msgwin_cands.txt`,
    `vstr28_cands.txt` and tests `t_battle_cnt.py`, `t_h3dslot.py`, `t_msgchar.py`, `t_uifade.py`,
    `t_task15.py`.
  - TVEC1-3: DllBattle `gfl::math::TransVec<...>::Start(this, from, to, dur r3, ...)` at 0x007C9C58 /
    0x007C9F38 / 0x007CA2D4 (one per curve kind): `mov r7,r3` (0x7C9C68 / 0x7C9F48 / 0x7CA2E4) -> dur x2.
    The three scalar children (+0x34/+0x38/+0x3C, `TransLiner<float>` vtable 0x007D90A0: +0x10 counter,
    +0x14 dur, +0x18 done) get the same r7. Smooth camera/position moves at 60 at the original speed.
    Standalone scalar Trans objects (if any) are not covered.
  - **Do not throttle 0x003C4BEC** (code.bin seq player called from 0x004727A4): that loop steps a
    sequence until it reaches a target frame read from a proj::motion animation (float frame at
    [obj+0x20]+0x14, already halved by STEP); skipping steps inside it hangs the battle after the
    move anim (tried as "SEQ2").
  - Particles: `btl::BtlvParticle` (vtable 0x007D81D8) holds a `gfl::grp::g3d::Particle` at +0xB8
    (vtable 0x005DDF30) whose +4 counts the effect's remaining life down once per update (52->0 for
    Flash's effect at 0x08577698, VBlank ~165-275 at 30 Hz). Still 2x; its writer is not a
    `sub #1` / `add #1` store in DllBattle or code.bin, nor any store in code.bin 0x390000-0x3A2000
    (bisected). Particle physics live in nw::gfx (code.bin ~0x2E7000-0x306000: ParticleSet vtable
    0x005DB2A8, ParticleEmitter 0x005DB5B8, ParticleModel 0x005DB414, ParticleSceneUpdater
    0x005DB7E8); positions use velocity * a step float (e.g. s24 = [r0,#12] at 0x2E9064).
  - `cheats.txt` regenerated with all of the above (field entry renamed "... sky, UI, text ...";
    battle entry "60 fps battles TEST v1.0 (needs the field entry on), hold R for 30"). Not pushed:
    the Retroid has not shown up on adb all day.
- 2026-12-10 (session 4, part 3):
  - PLIFE: DllBattle **0x0077A52C** `strne r8,[r6,#0xBC]` = `btl::BtlvParticle` init of the effect's
    life countdown (found by a full DllBattle store NOP-bisect, `t_particle.py`; the other hit,
    0x007527C4, is a constructor). Hook doubles the life when boosted: Flash's effect now 110 VBlanks
    at 60 (was 55). Correct, but **no effect on the turn length** (the particle is not on the
    critical path).
  - turnlen.py now (orig 871 / menu 704): 60+patch **749 / menu 573**. Where the time goes: the move
    choice -> message window open is 56 VBlanks orig vs 38 patch (the window open anim, MsgWin
    +0x30 += 4 per update, still runs per VBlank; chars already match); the rest is the gap between
    the message and the move anim and the move anim itself (screens at VBlank 120-300: patch is
    ~60 VBlanks ahead by Flash). Not found yet: who decides "message done -> start move seq".
  - Dead ends this part: the idle controller 0x084725E8 (BWAIT object) closes at 36 vs 52 because
    the sequence starts earlier (symptom, not cause); 0x083F954C (u16 +1 per update) and 0x083F9C54
    (double-buffer index) are legit per-update counters; fastcnt over VBlanks 0-60 finds no other
    heap counter.
  - Field regression with all global hooks (H3D, TEXT): `step_60hz.py 60` ratios 0.98/0.97/0.98,
    town.st 600 VBlanks walking with all hooks: fine.
  - `cheats.txt` regenerated (PLIFE included, guarded by the original word). Not pushed: Retroid not
    on adb.
- 2026-12-10 (session 5): **battle turn length matches**: `turnlen.py` patch **866 / menu ~700**
  (orig 871 / 704; was 749 / 573). New hooks in `patch60.py` (all GATE + ODD):
  - LSRV / LSRV2 / LCLI: the battle **logic** (server + 4 clients) steps once per update, and most of
    the remaining gap was one-update handshakes (each 2 VBlanks at 30 Hz, 1 at 60). DllBattle
    `MainLoop` 0x00709D7C (BattleMainProc 0x007D85AC -> UpdateFunc 0x726D54 -> MainModule
    0x70D058 -> sub-state member pointer [main+0x50]) calls the server (`blx r2` 0x709DD8, or
    `bl 0x767DB0` 0x709E08), then each client (`blx r1` 0x709E44), then the view
    ([main+0x14] vtable+0x34, 0x709EA0). The hooks skip the server/client calls on odd VBlanks
    (r0 = 0 = "not done"); the view keeps running every VBlank. Gating the whole main loop
    instead (tried: 0x726DB4 or the `blx r1` at 0x70D0F8) overshoots to 933 (it double-halves
    the view). Message window opens at VBlank 55 (orig 57; was 39).
  - GAUGE: `BtlvGaugeSelf` (0x08554A00 in battle_turn.st) HP/EXP drain, function 0x0071F4A4:
    +0x48 steps left (value lerp) then +0x4C hold, both -1 per update. Hook at 0x71F534 leaves
    the function on odd VBlanks. Was +40 VBlanks of drift after the enemy's hit.
  - VDLY: BattleViewSystem +0x758 (0x083F8B18), a negative delay (-18 -> 0, `addlt` at
    0x0073594C) before a move sequence starts stepping (checked at 0x73C2BC before calling
    SeqSys). The hook forces `lt` back on after GATE (`msr CPSR_f, #0x80000000`).
  - PRINT: code.bin `print::MsgWin` update 0x003A6AF4, state +0x2D = 4 tail-calls the char printer
    0x3A5F18 (at fast text speed it prints ~4 chars per update: +0x30 = string position).
    Hook at 0x3A6C70: odd VBlanks return 1 without printing. Global: field dialogue too (not
    checked on the bench; TEXT, 0x3A5EE8, is the post-message wait in state 0/1, no overlap).
  - Removed the experiments LOGA/LOGB/LOGM/LOGS (whole-loop gates).
  - How it was found: `notes/drift.py` (first-change VBlank per heap word,
    orig vs patch; the drift between both lists shows which phase is still fast), `notes/window.py`
    (words that change in a window and stop after it) and byte-level counter runs. These are
    kept in notes/.
  - Particles: 0x085779B0 is a BtlvParticle life (+0xBC), already doubled by PLIFE.
  - The 1..15 counters with a 0..1 lerp (0x085537B8 etc.) are `TransVec` (vtable 0x007D9154,
    counter +0x28, dur +0x2C, done +0x30, update 0x7C9BA8): TVEC already doubles their dur, so
    they are fine (fastcnt lists them because they step every VBlank with 2x dur).
  - Field regression with all hooks: `step_60hz.py 60` ratios 0.98/0.97/0.98.
  - `cheats.txt` regenerated (battle entry text unchanged; new DllBattle hooks are in the field
    entry, guarded by the original word). **Still not pushed**: the Retroid was never on adb.
- 2026-12-10 (session 6): **field leftovers closed** (all in `town.st`, checked with the new
  `notes/tracecmp.py`: orig vs 60+patch traces of a few addresses, change spans per event):
  - BLINK: `0x082997C8` is the player model's eye-blink countdown (u32 at r4+0x274, r4 = 0x08299554,
    -1 per update, random reload). Writer: DllField 0x0072B8C8 (found in `field_dec_cands.txt`
    with `t_blink.py`; the code.bin hits 0x15E2E8 / 0x160388 are a queue pop and a lock release:
    NOPing them stalls everything, false positives). Hook `sub r2,r2,#1` at 0x0072B8C0, ODD-gated.
    Now 2 VBlanks per step as in the original.
  - TURN: `0x08D21EAC` is a float driven by an NPC **turn in place**: byte counter obj+0x2C
    (0x08D21D90) 0..dur, dur byte +0x2D = 8, update 0x00774244 lerps the facing angle
    (sin/cos at 0x08D21484..) by counter/dur. Writer found with `incb_cands.txt` + `t_turn.py`
    (0x00774268). Fix: double the dur where the turn starts (`strb r6,[r4,#0x1D]` at 0x00775570,
    clamped to 255): smooth at 60, 17 VBlanks per turn in both. The 27-VBlank events of the same
    float (NPC steps) were already 1x through DUR.
  - `0x0860E6B8` (u32, "accelerating"): harmless. Under the patch every other value equals the
    original's at the same VBlank: it is already 1x, just interpolated (2x change count only).
  - Both new hooks are DllField-only (DllBattle has other words there; battle hook list unchanged).
  - `turnlen.py patch`: 866 / 869 / 875 over three runs with the same hooks (bench varies by a few
    VBlanks run to run; orig 871). `step_60hz.py 60` X ratios 0.981 / 0.969 / 0.980.
  - `cheats.txt` regenerated (caves end at 0x579CC4; ~0x330 bytes of padding left). Not pushed:
    adb showed the Retroid once but Azahar was running, then it went offline. The Retroid's file
    is still the session 3/4 version.
- 2026-12-11 (session 7): **the player's 2x list from the Retroid** (items of "Next" 2b):
  - JUMP (ledge hop): new bench state `states/ledge.st` (Route 101, (1773, 2421), facing a
    south ledge; hold DOWN). The jump does not use StartMove: DllField `StartJump` 0x774B3C fills
    the move object's work (+0x10: +0 kind, +1 height table, +2 signed byte counter, +3 signed byte
    dur = 16); the update 0x776030 moves by counter/dur and takes the height from the float table
    `[0x7E8670 + type*64]` at index 15*counter/dur. Hook `strb r9,[r5,#3]` at 0x774BCC doubles dur
    (clamp 127). Bench: 32 VBlanks per hop as the original, position smooth at 60, height equals
    the original's at every VBlank (it steps every 2 VBlanks: integer index; could be lerped later).
  - INPUT1/INPUT2 (pause menu cursor jumped 2 per press and repeated 2x): not a menu bug.
    `gfl::ui::Device` update 0x3702B0 refreshes its latched trigger/repeat buffers only when
    VBlank counter `[+0x18] % div == 0`, div = byte table 0x6173F8 indexed by the device frame
    rate `[+0x14]` (1 = 30 fps -> 2). So at 30 Hz a press stays latched for 2 VBlanks and every
    update at forced 60 saw it twice. Hooks on both `ldrb r1,[r8,r0]` (0x37032C, 0x37053C):
    div = 1 while `[sys+0xD] == 0` (engine really at 60). Bench (`town.st` + X, then hold DOWN):
    13 cursor moves in 80 VBlanks like the original, regular 5-VBlank repeat, first move 1 VBlank
    earlier. Global: battle menus and PlayNav get the same fix. Menu open animation: fine
    (rate2x with X held shows only a ±0.01 jitter word).
  - NEWS1/NEWS2 (BuzzNav news lady): chars already printed at the original speed (PRINT); the
    pause between lines was 2x. Text window update code.bin 0x419998 (called from DllField
    0x79BB08) counts its wait `+0xE0` down twice per update (0x4199E4 and 0x419AC4 `subgt`):
    both ODD-gated. Bench (`news.st`: `town.st` + tap BuzzNav at (295,160), 30 VBlanks): the line
    pause is 31 VBlanks in both; a ~4-VBlank transition per line is still fast (line starts at
    VBlank 353 vs 370 after 4 lines; was ~20 per line). Not found in the heap (window.py shows
    nothing between the pause end and the next line).
  - Opening cinematic (item 5): the pre-title intro (intro.st, first 300 VBlanks) and the new-game
    professor intro (`states/newgame.st`, from a new game with the 2026-12-09 backup save in a
    private save dir `out/oras/ownsave`) do not load DllField (`[0x7750A0]` != DUR's word), so the
    cheat never forces 60 there: they run at their own 30 Hz, normal speed. The move-in truck and
    Littleroot do load DllField.
  - Sparkle (item 3): the 2026-12-09 backup save is not a game in progress (it starts a new game),
    so "the first town of the player's own save" is Littleroot right after the truck. `town.st`
    (downloaded save, AreaNav on the bottom screen) has no moving pixels on the bottom screen in
    80 VBlanks; neither does the new game (truck, Littleroot house, 90 VBlanks, orig and patch).
    Not reproduced: need a screenshot or the exact spot from the player (outside? a PlayNav app?).
  - Method: the debug core's `emu.watch` (docs/3DS.md) found the BuzzNav timer writer in seconds
    after two NOP bisections over ~1100 candidates found only false positives (list erase/queue pop).
  - `turnlen.py patch` 868, `step_60hz.py 60` X ratios 0.981 / 0.969 / 0.980. Caves end at
    0x579DC4 (~0x23C bytes of padding left). `cheats.txt` regenerated. `notes/build_mod.py`
    (another session's mod builder) picks up the new hooks (JUMP in DllField.cro, the rest in
    code.ips).
- 2026-12-11 (session 7, later): **player's Retroid test of the mod** (build of 01:49, 34 hooks): overall
  good, battles better. Still wrong: (1) sparkles 2x; (2) battle Poke Ball throw / send-out 2x;
  (3) surf "something different" (maybe lag); (4) slow walking (circle pad tilted a little) anim
  looks SLOWER at 60 than at 30 (double halving or speed-dependent anim rate?).
  - New bench state `states/spark.st` (cheats off): the player's own save
    (a local backup, md5 a859b7bf), booted
    with a private save dir `out/oras/sparksave` -> Continue: Littleroot, player by his house, the
    sparkles are on the TOP screen left of the player (around (100..170, 100..160) of the 400x480
    shot). They are 3D-world glints, not the touch screen.
  - Measured (bright pixels in that box per VBlank, 120 VBlanks): the sparkle cycle is 24 VBlanks in
    both orig and 60+patch (so not a plain 2x), but under the patch every 6th VBlank shows a
    different, extra configuration (stars at other positions / smaller) for 1 VBlank: that flicker
    reads as "2x". Likely a particle/effect system whose emit or position step still runs per
    update. rate2x over the heap (0x08000000-0x10000000) finds nothing for it: the effect data is
    probably outside that range (linear heap?). Next: find the emitter (watch a particle position;
    scan other regions), then halve its update like PLIFE/H3D.
  - Hook 0x4DC3E8 (MoveActor area) writes a 3-slot ring index at actor+0x824: not the sparkle.
  - (5, low priority, after the 2x items) The player sees the intro (pre-title cinematic, title, new-game
    professor intro) at 30 fps: expected, the enabler forces 60 only while the patched DllField /
    DllBattle are loaded, and those scenes load other CROs (checked: `[0x7750A0]` != DUR's word in
    intro.st's first 300 VBlanks and in `states/newgame.st`). Making them 60 at normal speed needs
    their own gate (detect their CRO by an original word, force 60) plus whatever 2x systems they
    have (H3D/STEP/LYT/TEXT are global code.bin hooks and already cover much). Measure with
    `rate2x.py states/newgame.st` (it forces 60 itself) before adding a gate.
- 2026-12-11 (session 8, later): **public release** (for any Azahar user, no game files):
  `games3ds/oras/release/` = `000400000011C400/exefs/code.ips` (caves + code.bin hooks) +
  `000400000011C400.txt` (cheat: writes every CRO hook behind its original-word guard, then the
  60 Hz enabler on DUR/MOTB) + `README.md` (install steps). `games3ds/oras/cheats.txt` is now public
  = "Sin contornos" + the release cheat; both are written by `notes/build_mod.py --release` (rerun
  after any hook change). The TEST entries and the long all-in-one cheat moved to
  `notes/cheats_test.txt` (regenerate with `patch60.py --cheat --battle`). `game.json` links the
  README table to `release/README.md` (new optional key `cheats_label` in `tools/codes.py`),
  completion 60%. Checks: `notes/relbattle.py` (battle_turn.st with only code.ips + the release
  cheat): all 16 DllBattle hooks written, flag 0, turn 867. `notes/relcheck.py <save dir>` (boot
  with only code.ips + the cheat), 6000 VBlanks into the field: caves 506/506, code.bin hooks 14/14, all 8 DllField
  hooks, flag 0 (the 16 DllBattle ones are checked by relbattle.py). It segfaulted before because it re-scanned
  the page table every VBlank (`emu._pt = None`), now removed.
  The player's own Retroid keeps the full mod (patched CROs) + enabler: same effect.
- 2026-12-11 (session 8): **the player's mod report, items 1-3 fixed on the bench** (38 hooks; mod
  rebuilt, not pushed: Retroid not plugged in). Enabler unchanged (DUR/MOTB caves did not move).
  - Sparkles (`spark.st`, `notes/t_spark.py orig|patch N [names]`: per-VBlank bright pixels of the
    sparkle box + montage `out/oras/spark/<mode>.png`): the sparkle is a DllField
    `field::mmodel::Move3DModel` (vtable 0x7FAC18, the same class as the player and NPC models) with
    a 12-frame loop anim, 0x2B curves, keys on every frame with abrupt changes. Driven by STEP:
    the x0.5 step evaluated it at x.5 = a half-way pose on every 6th VBlank. STEP now runs the full
    step on even VBlanks only for Move3DModel with < 0x40 curves (u16 [obj+0x24]; characters
    have 0x6C..0x125): orig and patch sequences now identical. Freezing the frame float
    (obj+0x14 = 0x08299BA8 in spark.st) freezes the sparkle: that is how it was confirmed.
  - Slow walk (`notes/t_slowwalk.py orig|patch <stick x>`; also `step_60hz.py 60 STICK0.5`):
    with the pad at 0.5 the walk anim ran 0.56 frames/VBlank vs 1.14 orig (double halving). DllField
    0x7CE720..0x7CE79C sets the free-movement walk anim step = |velocity| * consts (clamped) and
    calls SetStepFrame; MOVE had already halved the velocity and STEP halves again. New hook
    **WSTEP** 0x7CE76C (x2 before the clamp). Now 0.50/0.51, 1.12/1.14, 2.385/2.385 at 0.4/0.5/0.7.
    Full tilt was clamped before, so unchanged. (At full tilt the patch starts ~4 VBlanks ahead:
    the known MoveActor acceleration, not touched.)
  - Battle send-out (`TURN_STATE=battle_intro turnlen.py`; drift map `drift.py child` on
    battle_intro): intro to the command menu 617 orig, was 543, now ~610-617 (a fixed ~7-9
    VBlank lead from 1-2 VBlank latencies before the throw). Three causes:
    (a) **TASK**: code.bin task manager 0x3A76C4 (only BattleViewSystem 0x73C350 runs it; field
    never does) calls each task per update, e.g. the 30-update delay 0x76FA38 before the send-out.
    Hook on its `blx r2` (0x3A76F4): odd VBlanks skip every task when boosted.
    (b) **CAM**: DllBattle battle camera anim frame +0x1B0 += step +0x1B8 (0x72A9C0), position via
    SetPosition 0x393250 from 0x72A8A4. Step only on even VBlanks: a x0.5 step showed a half-way
    shot for 1 VBlank at hard cuts (the curves have cuts, like the sparkles).
    (c) **APPEAR**: the Pokemon appearance task 0x7775A0 (gated by TASK) starts a TransVec with
    dur 5 at 0x777A50 and updates it itself: TVEC's doubling made it 2x slow (+10 VBlanks). APPEAR
    sets bit 31 of that dur; TVEC_SRC now clears the bit and skips the doubling.
    Battle turn (`turnlen.py patch`) 866/869 with all of it.
  - Surf (item 4): not measured. No bench state near the sea; driving from `ledge.st` through
    Oldale to Route 103 hit tall grass/bush encounters and ledges. Asked the player for a save standing
    by the sea (or a state with Surf). The player suggested a water town to the south.
  - Regressions: `step_60hz.py 60` X ratios 0.981 / 0.969 / 0.980; turnlen 869; `modboot.py`
    with the new mod: field hooks in RAM, flag 0, 5500 VBlanks fine. Caves end later (4 new hooks).
  - Careful: `modboot.py`'s first argument is the OUTPUT state (it was nearly run over spark.st).
- **Next** (session 8): push the rebuilt mod folder (enabler unchanged) when the player plugs in the
  Retroid with Azahar closed; user to test sparkles, slow walking, Poke Ball send-out. Surf: needs
  a user save standing by the sea (pull it with adb, boot it with a private savedir like spark.st).
- **Next** (session 7): (a) DONE 2026-12-11: `cheats.txt` pushed (md5 f62db1fc, session 7 build: JUMP,
  INPUT1/2, NEWS1/2; previous Retroid file backed up in a local backup folder); then replaced the same day by
  the Azahar MOD (another session, 10:00: load/mods/000400000011C400 code.ips + DllField/DllBattle.cro
  from build_mod.py, same 34 hooks; cheats file = Sin contornos + short enabler). Deliver fixes as
  the mod from now on; never push the long cheats.txt again. User to test: ledge hop, pause menu cursor
  with the D-pad (and battle menus), BuzzNav news; ask for a screenshot of the bottom-left sparkle.
  (b) Optional: lerp the jump height between table entries (now steps every 2 VBlanks); the ~4
  VBlank per-line BuzzNav transition. (c) The mod build (`notes/build_mod.py`) is another session's
  work in progress; it already includes these hooks.
- **Next** (older, in order): (1) push `cheats.txt` when `adb devices` shows the Retroid and Azahar is not
  running; ask the player to test the field (and a field dialogue: PRINT is new and global) and a
  wild battle (turn length now matches the original on the bench). (2) Field leftovers are done;
  rerun `rate2x.py town.st` if the player still sees something at 2x. (2b) **User's Retroid report
  (2026-12-10, build md5 bcc13b44, i.e. session 5 without BLINK/TURN; field holds 60 fps)**, still
  2x: the ledge-jump hop; start/pause menu cursor repeat with the D-pad (maybe the menu open
  anim too); the bottom-left 2D sparkle anim on the touch screen in the first town of the player's
  own save (LYT did not cover it); the bottom-screen PlayNav apps, e.g. the news lady talking very
  fast; check also the new-game opening cinematic at 60. The player was retesting battles with
  that build (results go to the session "ORAS: find player movement code"). Local `cheats.txt`
  (with BLINK/TURN) is newer than the Retroid's: push it once that battle test is over.
  (3) Battle leftovers only if the player reports them: the last ~5 VBlanks
  (message close?), other move kinds, trainer battles, switching, catching, the EXP bar (GAUGE
  covers BtlvGaugeSelf only; the enemy gauge class may differ). (4) Surf and MoveActor accel
  only if the player's report says so.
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
- **Update 2026-12-12: Schlemmes' "OR 1.4 True 60 FPS Patch" (Release 1)**, a real 60 fps fix for
  **Omega Ruby v1.4** only (Azahar mod: `exefs/code.bps` + 15 `romfs_ext/*.cro.bps`), announced on
  reddit r/PokemonROMhacks (link in `game.json` "status_note", shown in the README status cell as possibly the better option).
  Full analysis, v1.4<->v1.0 address shifts and hook-by-hook notes: `notes/community_patch.md`.
  Verified: its source CRCs match the real v1.4 update (code.bin `b0ab0bfe` and all 16 CROs).
  The player now plays v1.4 with this patch on the Retroid; our v1.0 patch stays in the repo.
  Play report (2026-12-12): better intro and Poke Ball throw than ours, but a battle ended abruptly
  after a move, sparkles and slow walk not fixed, walking slightly fast (`notes/community_patch.md`).
  Candidates to port to v1.0: the intro (DllSangoIntro) and the throw/send-out timing.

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
| 0x003C4F98 | code.bin `SeqSys::Update(sys, steps)` (tool::seqeditor battle sequences); DllBattle import thunk word 0x006F427C (SEQ hook: steps 0 on odd VBlanks). Seq: +0x14 frame, +0x18 length, +0x1C done |
| 0x00382124 | `gfl::grp::g3d::H3dAnimationSlot` frame advance (+0x28 += +0x30), vtable 0x005DD9F8; H3D hook 0x00382128 (global) |
| 0x003A5EE8 | `print::MsgWin` (vtable 0x005DF748) char wait `add r0,r0,#1` on +0x29 vs speed +0x28; TEXT hook (global) |
| 0x0071DEE4 | DllBattle `BtlvUiMsgWin` (vtable 0x007D82A0) post-message wait +0xD4 `subs`; MSGW hook |
| 0x00731050 | DllBattle BattleViewSystem (vtable 0x007D87BC) idle timer +0x860 `add`; IDLE hook |
| 0x00726140 | DllBattle 5-state idle controller (state at +8, timer +0x14 `subs` at 0x726180 = BWAIT hook) |
| 0x007C9C58 / 0x007C9F38 / 0x007CA2D4 | DllBattle `gfl::math::TransVec<...>::Start` (dur in r3, `mov r7,r3` = TVEC1-3 hooks); children `TransLiner<float>` vtable 0x007D90A0 |
| 0x0077A52C | DllBattle `btl::BtlvParticle` (vtable 0x007D81D8) init: life +0xBC from r8; PLIFE hook |
| 0x00709D7C | DllBattle `MainLoop` (sub-state of MainModule 0x70D058): server step (0x709DD8 / 0x709E08), 4 client steps (0x709E44), then the view ([r5+0x14] vtable+0x34). LSRV / LSRV2 / LCLI hooks |
| 0x00726D54 | DllBattle BattleMainProc UpdateFunc (phase [proc+0x40]: 0 init 0x7076D0, 1 main 0x70D058, 2 end 0x70CD74); proc instance 0x08C65224, MainModule [proc+0x3C] (0x081FB500 in battle_turn.st) |
| 0x0071F4A4 | DllBattle `BtlvGaugeSelf` (vtable 0x007D8324) gauge update: +0x48 drain steps, +0x4C hold; GAUGE hook 0x71F534 |
| 0x0073594C | DllBattle BattleViewSystem +0x758 start delay (`addlt`, negative -> 0) before a move sequence steps; VDLY hook |
| 0x003A6AF4 | code.bin `print::MsgWin` update state machine (+0x2D: 4 = printing via 0x3A5F18, +0x30 string position); PRINT hook 0x3A6C70 |
| 0x007D9154 | DllBattle `gfl::math::TransVec` vtable (update 0x7C9BA8: counter +0x28, dur +0x2C, done byte +0x30) |
| 0x007D879C / 0x007D8AEC / 0x007D8BEC | vtables `btl::BtlvUiActSelect`, `btl::app::ActionSelect`, `btl::app::SingleWazaSelect` (bottom-screen menus) |
| 0x08C3BEB4 (bit 0) | VBlank parity used by the `ODD` cave helper |
| 0x0072B8C0 | DllField player model eye-blink countdown `sub r2,r2,#1` (u32 [r4+0x274], 0x082997C8 in town.st); BLINK hook |
| 0x00774244 / 0x00775570 | DllField turn in place: update (byte counter [obj+0x2C] += 1, angle lerp by counter / dur [obj+0x2D]) / start (`strb r6,[r4,#0x1D]` = dur; TURN hook) |
| 0x00774B3C / 0x00776030 | DllField `StartJump` (work = move obj +0x10: kind, height table, s8 counter +2, s8 dur +3; JUMP hook 0x774BCC) / jump update (pos by counter/dur, height table 0x7E8670 + type*64 at 15*counter/dur) |
| 0x003702B0 | `gfl::ui::Device` update (vtables `gfl::ui::VectorDevice` 0x005DD604, `CTR_CrossKey` 0x005DD5D4): latch when VBlank `[+0x18] % div == 0`, div = table 0x6173F8 [+0x14 frame rate] = 1/2; INPUT1/INPUT2 hooks 0x37032C / 0x37053C. Device objects around 0x08C3BE9C (town.st) |
| 0x00419998 | code.bin text window update (BuzzNav/PlayNav talk), wait timer +0xE0 -1 twice per update (NEWS1 0x4199E4, NEWS2 0x419AC4); called from DllField 0x79BB08 (fast mode loops it up to 3 more times) |
| 0x0072A9C0 | DllBattle battle camera anim frame `+0x1B0 += +0x1B8` (end +0x1B4, loop +0x1BC); camera position set from 0x72A8A4 via `SetPosition` 0x393250 (nw::gfx::Camera 0x08578DAC in battle_intro, pos +0x58/+0x68/+0x78, view matrix +0x148); CAM hook |
| 0x003A76C4 | code.bin task manager: list of nodes {+0x10 work, +0x14 fn}, `blx r2` 0x3A76F4 per task per update; run by DllBattle 0x73C350 only (import word 0x6F4284); TASK hook |
| 0x0076FA38 | DllBattle delay task: counter work+8 -1 per call, then fires (30 before the send-out) |
| 0x007775A0 | DllBattle Pokemon appearance task (state work+0x5C 0..8; TransVec at work+0x10 started with dur 5 at 0x777A50 = APPEAR hook) |
| 0x007CE720 | DllField free-movement walk anim step = |velocity| * consts, clamped, -> +0x1DC and SetStepFrame (0x7CE79C); WSTEP hook 0x7CE76C |
| 0x007FAC18 | vtable `field::mmodel::Move3DModel` (player, NPCs, effect models such as the Littleroot sparkles); proj::motion fields: frame +0x14, end +0x1C, step +0x20, curve count u16 +0x24 |
| 0x0054EA14 | proj::motion SetFrame: curve entries of 16 bytes (+0 type 6/7 hermite keys with a byte frame list +0xC, else constant), interpolated between keys at fractional frames |
| 0x005C3280 / 0x005DC790 | typeinfo / vtable of `nw::anim::AnimFrameController` (RTTI present: NW4C `nw::gfx`, `nw::lyt`, `nw::anim`, `nw::snd`) |

## Memory map (v1.4 differences, see `notes/patch60_14.py` CONST/SITES)
| v1.4 | v1.0 | What |
|---|---|---|
| 0x08C69094 | 0x08C650B4 | `sys` (flag `sys+0xD` = 0x08C690A1) |
| 0x08C3FEA4 | 0x08C3BEB4 | VBlank counter (also +0x3CC, +0x798 as in v1.0) |
| 0x0824A864 | same | player X |
| 0x007FAC30 | 0x007FAC18 | vtable `field::mmodel::Move3DModel` |
| 0x003BFCBC | 0x003BF9C4 | proj::motion character Update |
| 0x0057980C | 0x00579604 | end of code.bin text (cave padding up to 0x57A000) |
| 0x00106860 | 0x0010684C area | main loop `bl FrameSystem_Run` (0x108AD8), r0 = sys: VBL hook |
| 0x006AE620..0x006AF000 | - | page tail after code.bin BSS: HB 0x6AEF00, ENABLE 0x6AEF04, FORCED 0x6AEF08 |
| 0x08C3FD84 | ? | game's held buttons (R = 0x100; also 0x08C3FDBC) |
| 0x00617290 | ? | static pointer to the CRS (head of RO's loaded-CRO list); CRO header +0x90 = size |
| 0x003A7980 | 0x003A76F4 | battle view task runner `blx r2` (TASK) |
| 0x00775354 / 0x00777818 / 0x00771C1C / 0x0076FCAC | 0x007775A0 (appearance) | DllBattle tasks: Poke Ball throw / appearance / scale-up (two interpolators +8/+0xC, done byte +0x18) / delay |
| 0x007CA36C | 0x007C9C58 | DllBattle TransVec::Start (also 0x7CA64C, 0x7CA9E8); 0x7500E8, 0x7503F0, 0x75004C, 0x7546C4 reach it via 0x754554 |
| CRO+0x13F64 | ? | DllSequence player update; frame counter [[seq+0xC]+0x2D8] (intro: 0x08251AF0, seq 0x0824FFB0) |
| CRO+0x240 | ? | DllSequence import thunk `ldr pc,[pc,#-4]` to motion Update 0x3BFCBC (MOTS) |
| CRO+0x7028..0x8000 | ? | DllSangoIntro cave gap; 0xB50 BGM time / rate `asr #4` (not patched), 0x1C8C wait 92 (IWAIT) |
| 0x002FDB6C | ? | frame controller (FCTL): frame +0x38 += step +0x40, wrap func +0x4C; vtables 0x5DB5A0/0x5DB8DC/0x5DBA28; drives scene camera anims (new-game intro) |
| 0x002E70A4 | ? | scene-node anim binding: evaluates anim objects (vfunc +0x18) and writes node local transforms (vfunc +0x14) |
| 0x00315FBC / 0x00300090 | ? | scene camera update (view matrix at camera +0x148 from the parent node [+0xC] and the local matrix +0x8C) / view-matrix builder |
| 0x003990A4 -> 0x0056DA94 -> 0x004BC748 | ? | H3D skeletal anims: per slot (type byte +0x14 == 1) frame +0x2C -> node curves (rotation +0x10, translation +0x14) |
| 0x004822D4 / 0x004823AC | ? | frame controller 3 (FCTL2): frame +0x10 += step +0xC (leaf); slot loop calling it through vfunc +0x118 (PokeNav doors scene) |
| 0x0011CC50 / 0x0014C5B4 | ? | StartFade(fade, from, to, dur r3, ...) (dur at +0xC, count +0x10, colours +0x14/+0x24/+0x34) / fade update (count +1 per update) |
| 0x0044F73C / 0x0044F2AC | ? | BGM playback position / frame-rate request query (DllFieldDemo, DllSangoIntro demo times = position / (rate * C)) |
| CRS+0x80 / +0x88 | ? | static CRS magic 'CRO0' / next in the loaded CRO list (loaded CROs: 'FIXD', name ptr +0x84) |
| 0x003C53FC / 0x003C5258 / 0x003C5128 | ? | SeqSys Load (hook 0x3C54B4, caller lr at [sp+28]) / Update (dispatch `blx r3` 0x3C5344, r1 seq, r2 cmd: +0 type, +4 start, +8 end) / Seek (frame r1, -1 = end; dispatch 0x3C51CC) |
| seq node | ? | +8 data, +0xC cursor, +0x10 alive, +0x14 frame, +0x18 length, +0x1C done, +0x1D ended, +0x24 sys (payload sizes table [sys+4]), +0x28 handler obj. Data "SESD": +4 version, +0xC length, records from +0x10: start, end (s32), u16, [u16 if ver>=2], u16 type, payload; start -1 ends |
| 0x0814D6F4 (battle14.st heap) | ? | DllBattle seq-command handler table (205 entries; 133 = 0x784280 sets length + seeks) |
| 0x00729E88 | ? | battle camera: frame +0x1B0 += step +0x1B8 (CAM); camera object 0x08511620 in battle14.st |
| 0x004C2D90 / 0x004CC6FC / 0x004CC598 | ? | core curve sampler (r0 curve, r1 out, s0 frame) / vec3 / scalar samplers; DllBattle thunks 0x6F3D60 / 0x6F3D68 |
| 0x0074DD04 / 0x0074DD6C | ? | DllBattle delay-task creators (count +8) -> tasks 0x771834 / 0x76FCAC |
| 0x00727C9C / 0x007C370C | ? | appear-shake creator (dur arg, APP4) / its Trans update: value = sin(lerp * 0.711) (90 deg per original frame) |
| 0x005EBC24..0x005EBF80 | ? | rodata page padding used as cave space (RO_CAVES); 0x5EBF80+ bench logging caves |
| HB+13 / HB+16 (+20) | - | DSP byte (inside a seq command) / CUTF byte (+ saved lr) |
| HB+24 / HB+28 | - | CUTN (float: frame CUT last snapped to) / CUTV (VBlank of that snap), read by CUTB0 |
| 0x00305824 | ? | nw::gfx particle scene update: frame += step (1 per update) at 0x30585C / 0x3058A8 (PSTEP) |
| 0x002E81AC | ? | particle set sim: dt = model frame - old frame |
| 0x004CCBD0 | ? | type-5 transform sampler (3x4 matrix via the core sampler, 0x4CCA78); DllBattle thunk 0x6F3D58 (camera position, CUTB0) |
| camera +0x14C/+0x158/+0x164 | - | position / target / up (from samples +0x170 position, +0x17C target) |
| 0x00775354 | ? | Poke Ball throw task (15-state table at 0x775388); state 4 (0x776BB0) -> 5 when camera frame > 12.0 (literal 0x776C90) |
| update .app | - | bench copy `title/0004000e/0011c400/content/15820985.app` = decrypted NCCH, CROs stored contiguous (DllBattle at 0x313E70): patched CROs can be spliced in |

## Lessons
- **An FPS counter at 60 does not mean 60 fps motion.** Gating subsystems to even VBlanks keeps
  speed right but looks like stutter; measure per-parity change (`cadence14.py`) and count held
  VBlanks. Doubled timelines (every counter every VBlank, every length doubled) are the real fix;
  then whoever doubles a duration inside a doubled sequence must know it (a "dispatch" flag).
- **Doubling a sequence at load is not enough:** a command can set the length or seek from its
  payload (DllBattle 133); watch the length word for writers right away.
- A half-frame sample between two camera shots blends them (a one-VBlank smear): sample curve
  neighbours and snap when the step is a cut.
  Cover every sampler the camera uses: the position went through a third thunk (matrix
  sampler), and half frames also expose Hermite overshoot next to a near-static segment (hold).
- **Engine particles step 1 per update**: at 60 the nw::gfx particle effects ran 2x until a
  gated half step (PSTEP). A "flicker, then settles" at a scene start can be an effect switching
  speed; compare patch VBlank k with original frame 2k.
- **Bench: LayeredFS mods do not apply after `load_state`.** CROs read later come unpatched from
  the update RomFS, so encounters measured from a field state ran the old DllBattle. Splice the
  built CROs into the update .app (`t_event14.py` `CLEAN=1`). The default bench save also holds
  Schlemmes' mod in load/mods: never measure "original" with it.
- A short periodic pattern in the per-VBlank change after doubling can be the effect itself (a
  sine shake that the original sampled at 90 deg steps): check the formula before "fixing" it.
- **A cheat's on-switch can move into code.ips.** A per-VBlank hook (main loop) can do every
  write a Gateway cheat does; for "is module X loaded" walk RO's CRO list from a static pointer
  instead of reading the module's address (an unmapped read crashes on hardware and floods
  Azahar's log). Then the release is only the mod folder.
- **Never hook a leaf function with `bl`** (it clobbers the live lr): the function's own `bx lr`
  then jumps back into it (FCTL2 re-ran its add until the frame hit 2^24; StartFade popped twice
  and the fade never started). Use `b` and let the cave run the rest of the function.
- A community constant change next to a "BGM position" or "frame-rate request" query compensates
  their request change (they ask for 60): with our forced-60 design it doubles time. Measure each
  ported hook alone (env EXCL) before keeping it.
- When a scene runs 2x with no 2x counter in the heaps, look at the brightness/colour curve of the
  screen first: a linear ramp gives the duration, then a 3-point ramp search over memory finds
  the counter (fade count 0x167120D4 here) and a watchpoint its writer.
- **CRO padding is cave space.** Between a CRO's text end and its page-aligned rodata there is
  zero padding inside the executable code region: caves there are PC-relative to their own
  hooks (base-independent) and free code.bin's tiny text padding for code.bin hooks.
- When porting a "run every update, double the counters" fix into our "gate the runner to even
  VBlanks" scheme, every consumer of a doubled duration must leave the gate too (task 0x771C1C
  updated interpolators that APP4 started with a doubled duration: 2x slow until exempted).
  Task spans orig vs patch (`tasklog14.py`) show it at once.
- Before copying a community caller-side duration doubling, follow the callee: if it reaches a
  function we already scale (TransVec::Start / TVEC), doubling again gives 4x.
- A cave source built from patch60 snippets (GATE, ODD) must go through `_port_src`: the raw v1.0
  addresses read garbage on v1.4 (a whole bisect lost to it).
- **Porting between builds: match masked instruction windows, never a constant offset.** v1.0 ->
  v1.4 shifts change inside one CRO (DllBattle -0xB3C..+0x278) and even inside one code.bin range
  (motion Update +0x2F8 where the table in community_patch.md says +0x28C). Mask B/BL imm24 and
  pc-relative literal offsets; ambiguous windows of repeated code are matched by rank; import
  thunks (identical runs) through a caller's `bl` (`notes/port14.py`). Heap/runtime constants
  (sys, counters, vtables) are found in a v1.4 bench state by the same pattern as in v1.0.
- Better approaches seen in Schlemmes' v1.4 patch (`notes/community_patch.md`), to port if we
  continue v1.0: (1) **cut-aware curve interpolation** in proj::motion SetFrame (v1.0 0x54EA14 /
  0x54EDCC) and the float-curve samplers: at a fractional frame sample n-1..n+2, snap to the integer
  frame when f(n+1)-f(n) is a jump compared with the neighbour slopes, else interpolate; replaces
  our even-VBlank cadence (STEP sparkles, CAM cuts) with smooth 60 everywhere. (2) Print text half
  per update instead of skipping odd VBlanks (PRINT). (3) Interpolate the HP/EXP gauge drain instead
  of skipping (GAUGE). (4) Double SeqSys timelines (length and every command frame) instead of 0
  steps on odd VBlanks (SEQ). (5) Key-repeat timers x2 in gfl::ui (~0x370AC0, ~0x371274).
  (6) Cover the other CROs: DllSequence (event cutscenes), intro, credits, Hall of Fame,
  evolution, Soaring, fishing, Waterfall, Pokedex, save, title.
- Their mode switch is the same as ours (store "scene wanted 30" in a spare global, keep the engine
  at 60), but always-60 with no R fallback. Caves can also go in rodata page padding on Azahar (no
  NX), never on hardware.
- Azahar mods for a title with an update: the update's RomFS is a separate container and LayeredFS
  patches it too; `romfs_ext/*.bps` errors "Unexpected source hash" in the log for the BASE RomFS are
  harmless. The ExeFS patch applies to the update's code.bin.
- An encrypted update CIA (NCCH crypto 7.x, slot 0x25) decrypts with the keys in Azahar's
  `sysdata/aes_keys.txt` on the Retroid (AES-CTR, standard key scrambler); Azahar installs titles as
  `sdmc/Nintendo 3DS/0../0../title/<tid hi>/<tid lo>/content/00000000.tmd + <content id>.app`.
- A per-update counter that ends early under the patch is often a symptom: check whether the object
  is closed by another system (e.g. the battle idle controller closes when the move sequence starts).
- Integer per-update work (counters, waits, seq frames) is halved with the `ODD` helper (run it on
  every other VBlank) instead of scaling values; durations set once at init (StartMove, TransVec,
  particle life) are doubled instead.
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
- **Separate logic from view.** When a state machine advances one step per update with many
  one-update handshakes, no single counter is "2x": run the logic (here the battle server and
  clients) on even VBlanks and leave the view at 60. Find the split by gating candidate calls and
  measuring the whole sequence; a gate that also covers the view overshoots (double halving).
- **Drift map:** record, per heap word, the first VBlank it changes in orig and in patch (same
  state); words that change once or twice mark events, and the drift (orig - patch) per event
  shows exactly which phase is still fast. Then `notes/window.py`-style "changes in this window, stops
  after it" finds the counter of that phase.
- NOP-bisect false positives: NOPing a lock release or a queue pop (code.bin 0x160388, 0x15E2E8)
  stalls the whole frame, so every counter "stops". Check what a hit is before hooking it; build
  candidate lists per module (field CRO `field_dec_cands.txt`, byte incs `incb_cands.txt`) and
  per store width (str / strh / strb).
- A value with 2x the change count is not always 2x: compare values at the same VBlank (an
  interpolated value matches the original every other VBlank) or event spans (`tracecmp.py`).
- `turnlen.py` varies by a few VBlanks between runs with identical hooks (866-875); compare
  against that spread, not one number.
- A conditional instruction hooked with `bl` (e.g. `addlt`) must keep the flags the following
  conditional instructions test: GATE clobbers them; restore with `msr CPSR_f, #imm`.
- Both DllField and DllBattle load at 0x006F3000: CRO hooks must check the original word (the cheat
  does with type 5; bench scripts must use `patch60.apply`).
- **Watchpoints first.** `Emu3DS(rom, debug=True).watch(addr, size, frames=...)` gives the writer's
  block PC and LR in seconds; NOP-bisect only when the debug core is missing. Two bisections over
  ~1100 code.bin candidates returned only list-erase / queue-pop false positives.
- A per-press bug at forced 60 can be the input layer, not the menu: `gfl::ui` devices latch input
  for 1 or 2 VBlanks by their own frame-rate setting, so a 30 Hz-configured device repeats each
  press to two 60 Hz updates. Check the raw latched buffers before hunting cursor code.
- A timer that drops by 2 per update is often two `-1` sites in one update (or the update called
  twice), not a "VBlanks per update" step: read the writer before scaling.
- Bench states with another save: `Emu3DS(rom, savedir=...)` with a copied Azahar user dir; a
  state already holds the loaded save, so boot fresh to read a different one.
- **Fractional frames are not always smooth.** Halving an anim step evaluates curves at x.5. Skeletal
  motion looks smoother, but anims baked with a key on every frame and abrupt changes (effect sprites,
  camera cuts) show a half-way pose for 1 VBlank. For those, run the full step on even VBlanks
  instead (the original's frames). Check camera paths for cuts (`jump > threshold` per VBlank).
- Gating a whole runner (TASK) double-slows anything inside it that was already scaled by a
  duration hook (TVEC): exempt that call site (APPEAR marks the dur) rather than the whole task,
  since the same task also has per-call counters.
- A speed-derived anim rate (walk anim step = |velocity| * k) inherits the MOVE halving, and STEP
  halves it again: look for anim steps computed from a halved speed.
- Caller log without a debugger: `notes/lrlog.py` (cave logging lr/r0/r1 into an unused heap page)
  answers "who calls this function" when the watchpoint's LR is stale.
- Azahar's software renderer crashes on ORAS's opening cinematic (unchecked texture reads); the bench
  survives it only thanks to `swguard`. Heavy 3D scenes run at ~8 fps on the bench: work from states.
- A CRO calls code.bin through its own import thunks (`ldr pc,[pc,#-4]` + address): a code.bin
  hook placed on a callee's call sites misses every CRO. Scan each CRO for thunks to the hooked
  function (MOTF/MOTB/MOTS) and hook the thunk itself with `b` (the cave ends in `ldr pc,=fn`).
- Comparing cutscenes with periodic A presses is input-dependent: compare with no input (`NOA=1`),
  find the real counter from the player's own update (`seqctr14.py`), and bisect hooks by image
  diff at one VBlank in parallel processes (`EXCL=... TAG=x`).
- **"Something disappears at 60 Hz" can be the camera, not the object.** In the truck intro, H3D
  x0.5 seemed to hide the truck; tracking both positions every 10 VBlanks showed the truck exact
  and the camera flying off at 2x. Track positions (`rate2x`-style scan, then 2-3 addresses vs the
  original) before trusting screenshots: a camera and a target moving together look right in an
  image diff even when both run 2x.
- **Scan the 0x14000000 region too.** H3D/scene objects (anim frame controllers, scene nodes) live
  outside the 0x08000000 heap; a frame-counter scan (`step 1.0 per update, 2x when forced`) over
  0x14000000-0x1C000000 found the camera's FCTL frame in one run after the heap-only scan found
  nothing. Then: watch the frame's writer, caller log `notes/lrlog14.py` (hook written before the
  first `emu.step`, the JIT keeps old blocks), xref the function.
