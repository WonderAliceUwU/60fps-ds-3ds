# Community 60 fps patch for Omega Ruby (Schlemmes, "OR-1.4-60FPS-Patch-Release-1")

Analysed 2026-12-12 from the player's download (`~/Downloads/OR-1`, build 461dd0f). Its files are
NOT in this repo and must not be: its README asks not to re-upload. Analysis scripts (BPS decoder
without source, v1.4->v1.0 shift guesser) were kept in a session scratchpad only; they are trivial
to rewrite (BPS = varint actions; only SourceRead/TargetRead are used here).

## What it is
- Azahar mod (LayeredFS), Azahar 2126.2: `exefs/code.bps` + `romfs_ext/<15 CROs>.cro.bps`.
  BPS patches, all same size as the source, only in-place literal writes (no copies).
- Target: **Omega Ruby v1.4 only** (update title 0004000E0011C400, version 7280). Alpha Sapphire
  and v1.0 explicitly unsupported. Source CRC32s: code.bin `b0ab0bfe` (ours v1.0 `4d9bbce3`),
  DllField `999a83fa` (v1.0 `f929eb93`), DllBattle `1457febb` (v1.0 `e78107df`). Same file sizes
  as v1.0 (code.bin 0x530000, DllField 0x143000, DllBattle 0x10A000) but different builds.
- Always 60 Hz (no "hold R for 30" fallback). README recommends 200% CPU clock + Vulkan; claims
  loading pauses get shorter (side effect).
- String embedded in DllField padding (0x7E3FC0): "OR 1.4 True 60 FPS Patch by Schlemmes".

## v1.4 vs v1.0 layout (code.bin), guessed from instructions their caves replay
| v1.4 range | v1.4 - v1.0 |
|---|---|
| < 0x120000 | 0 (RunEachFrame 0x10E354 identical) |
| ~0x14D6xx | +0x38 (LYT site) |
| ~0x2FDBxx | +0x1EC |
| 0x337000..0x3C6000 | +0x28C (H3D 0x382128 -> 0x3823B4, MsgWin, motion) |
| 0x419000..0x4CA000 | +0x204 (SKY 0x48BD60 -> 0x48BF64, NEWS 0x4199E4 area) |
| ~0x54E000..0x56E000 | +0x208 (proj::motion SetFrame 0x54EA14 -> 0x54EC1C) |
The CROs are rebuilt: DllField hook sites do not line up with v1.0 at a constant offset (e.g.
their FTIME at 0x76C808 vs ours 0x76C760, JUMP area 0x774C68 vs 0x774BCC).

## How it works
- **Mode switch**: same idea as our REQ hook. At RunEachFrame's per-proc frame-rate request
  (v1.0 0x10E488 `ldr r1,[r1,#0x18]; blx r1; cmp r0,#2; strblo r0,[sb,#0xc]`) a cave stores the
  requested mode in their own global **0x006AEC40** (1 = the scene wanted 30 Hz = "scale
  everything") and keeps the engine at 60 Hz (`sys+0xC = 0`). All caves test that global. A small
  state machine at 0x10E38C / 0x10E4C0 (global 0x006AEC68) handles the switch frame.
- **Caves**: code.bin text padding 0x579810..0x57A000 (like ours, 0x579610) **and rodata padding
  0x5EBC40..0x5EC000** (not executable on hardware; Azahar does not enforce NX). CRO caves in each
  CRO's tail padding (DllField 0x7E34A0.., DllBattle 0x7CAD40..). Several doublings are
  unconditional constants (fine because it never runs at 30).
- Same family of fixes as ours: per-update steps x0.5 (LYT, H3D, SKY, proj::motion step, field
  FTIME, float `s0` halved by exponent-1 trick `sub #0x800000`), durations x2 (StartMove dur,
  turn, jump with sub-frame fixed point `<<9`, blink, timers, particle life +0xBC like our PLIFE,
  battle TransVec/stack-arg durations, constants 10->20, 40->80, 50->100, 150->300), text char
  wait x2, battle logic stepped every other VBlank (DllBattle MainLoop, counter 0x006AEC44) with
  exceptions for some client states and while a sound/voice is still playing (code.bin
  0x4C8644 / 0x4C77DC v1.4 = sound-handle checks).

## Ideas better than ours (worth borrowing)
1. **Cut-aware curve interpolation** (biggest one). Hooks at both proj::motion SetFrame entries
   (v1.0 0x54EA14 and 0x54EDCC) plus generic float-curve samplers (0x579DF8 + 0x5EBE4C wrappers,
   10 callers around v1.0 0x4816D8..0x4819C8, 0x4BBE40, 0x56D670). At a fractional frame it
   samples the curve at n-1, n, n+1, n+2; if |f(n+1)-f(n)| is large compared to the neighbouring
   slopes (a hard cut / step key) it **snaps to the integer frame**, else interpolates. This solves
   in general what we patched case by case with even-VBlank cadence (STEP for <64-curve effect
   models such as the Littleroot sparkles, CAM for the battle camera cuts), and keeps smooth
   interpolation everywhere else.
2. **Text printed half per update** instead of skipping odd VBlanks (MsgWin print loop rewritten
   at v1.0 ~0x3A684C, state bytes +0x2E/+0x29): our PRINT shows text at 30 fps cadence.
3. **HP/EXP gauge interpolated** (DllBattle cave 0x7CAD40: recomputes the drain with half steps
   and a parity bit in +0x50) instead of our GAUGE odd-VBlank skip.
4. **SeqSys timelines doubled** (0x5799AC: length +0x18 and every command's start/end frame x2)
   instead of our SEQ "0 steps on odd VBlanks": sequences advance every VBlank.
5. **Key-repeat timings x2** in gfl::ui (v1.0 ~0x370AC0 `str r5,[r4,#0xc]`, ~0x371274): check
   whether our INPUT1/2 left repeat speed 2x in menus.
6. **Coverage we do not have** (we only gate 60 Hz while DllField/DllBattle are patched, so these
   stay at 30): DllSequence (cutscene/event demos, ~20 sites, float time x0.5), DllSangoIntro
   (opening), DllSangoStaffroll (credits), DllDendouDemo (Hall of Fame), DllShinkaDemo (evolution),
   DllSkyTrip (Soaring), DllFieldEventFishing, DllFieldEventTakinobori (Waterfall),
   DllFieldEventEntranceIn, DllFieldEventContactEncount, DllSangoZukan (Pokedex), DllReport
   (save), DllTitle (title screen, update skipped every other VBlank), DllFieldDemo.

## Where ours is better / different
- Works on **v1.0** (the player's copy); theirs needs v1.4 and will not apply to v1.0 at all.
- R = 30 Hz fallback and per-scene gating; theirs is always 60 everywhere.
- Our caves are all in executable text (theirs partly in rodata; fine on Azahar only).
- Hardware-agnostic cheat variant (Gateway) exists for ours.

## Play report on the Retroid (2026-12-12, v1.4 + Release 1)
- Battles: after a move the battle **ended abruptly, too early** (likely their battle logic stepping
  every other VBlank with exceptions, see DllBattle 0x7CADC8.. and the sound-playing checks).
- Littleroot sparkles (our STEP case) **not fixed**; **slow walk not handled**; normal walking feels
  **slightly fast**.
- Better than ours: the **opening intro** (DllSangoIntro) and the **Poke Ball throw / send-out
  animations** look right.
- Porting their hooks is not 1:1: all 16 patched CROs differ between v1.0 and v1.4 (CRC), so each
  site has to be found by pattern in the v1.0 module (intro: the `[obj+0x2D8]` counter halved with
  `asr #1` at three call sites; throw: DllBattle constants around their 0x7775D4..0x777CC8 and the
  s17 x0.5 cave 0x7CAF84).

## Verification (2026-12-12)
- The player's `Pokemon Omega Ruby - 1.4 Update.cia` (version 7280) was NCCH-encrypted (crypto 7.x);
  decrypted with the keys in the Retroid's Azahar `sysdata/aes_keys.txt` (scratch script, standard
  AES-CTR + key scrambler). Decrypted CIA kept in a local backup.
  v1.4 code.bin extracted to `out/oras14/code.bin` (CRC `b0ab0bfe` = the patch's source CRC); all 16
  update-RomFS CROs match the patch's source CRCs. v1.4 segments: text 0x100000 size 0x47980C,
  rodata 0x57A000 size 0x71C24, data 0x5EC000 (so caves at 0x5EBC40 are in rodata page padding).
- Bench: `out/oras14/bench/save` (update installed in the virtual SD + mod) boots with the patched
  code and reaches the field on Route 101 with the downloaded save. Emu3DS's page-table finder needs
  the v1.4 first code page (monkeypatch `emu3ds._code_page`). No speed measurements done.
- Installed on the Retroid 2026-12-12 at the player's request (update + this mod + "Sin contornos"
  ported to v1.4: `0037A140`/`0037A144`, i.e. v1.0 + 0x28C). Our mod and old cheats file backed up
  in a local backup.
- Function mapping above is from replayed instructions; descriptions marked "~" are best guesses
  (now checkable against `out/oras14/code.bin`).
