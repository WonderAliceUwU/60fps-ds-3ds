# Spider-Man: Web of Shadows (NDS, USA) at 60 fps with Action Replay codes

English translation of the README from the original Windows work (DeSmuME 0.9.13 + Lua + Python).
Tool names in section 7 refer to those Windows scripts, which are not part of this workshop.

Cheat that makes the game run at **60 fps at normal game speed**, not double speed.
Tested on a Retroid Pocket Duo (melonDS Dual DS / widemelon) and measured in DeSmuME 0.9.13 x64.

- ROM: `CS5E` (USA). Game ID for the XML: `CS5E 87DEB62E`.
- Deliverable: the player's cheat XML (9 cheats "60 FPS part k of 9", 152 codes at the time).
- Raw code list: `codes.txt` in this game folder.

---

## 1. Installing on the console

1. Copy the XML into the emulator's cheat folder (`/sdcard/Download/Cheats/`).
2. Import it from the emulator's cheat menu.
3. **Enable every part**. All are required. A single part leaves the game half-patched.

Constraints found on the Retroid:

| Constraint | Consequence |
|---|---|
| The app only accepts **one cheat XML**. Importing another wipes the previous one. | The delivered XML already contains the player's other cheats (Pokémon, etc.) plus Spider-Man. It must be rebuilt from the player's XML, never handed over alone. |
| The cheat engine **cuts long cheats**. A ~100-code cheat lost its last codes. | Split into cheats of **18 pairs** (address and value). Hence the multiple parts. |
| The game ID must match. | Read from the player's XML: `CS5E 87DEB62E`. With another CRC the emulator does not detect the cheat. |

The XML format has no useful per-code comments. Documentation lives here; each XML part has a `<note>`.

---

## 2. How the game engine works (what you need to understand the codes)

The game advances in **fixed steps**. Each update moves things by a fixed amount. At 30 fps the
limiter waits ~33 ms per step. Raising the limiter to 60 alone makes everything run at double speed.

To keep the same real speed at 60 fps everything that depends on the step must be rescaled:

| Kind of value | How it scales at 60 fps | Why |
|---|---|---|
| Speed (distance per step) | **÷2** | Each step lasts half as long. |
| Acceleration (speed change per step) | **÷4** | Half as long, and speeds are also halved. |
| Counters and timers (in steps) | **×2** | They must last the same real time. |
| Values already in real time | unchanged | |

Counters and timers **do not rescale on their own**. Almost all remaining bugs are of this kind.

Relevant memory map (ARM9, RAM starts at `0x02000000`):

| Address | What it is |
|---|---|
| `0x021341F4` ("T") | Physics constant table in 4.12 fixed point. Filled at runtime (zero in `arm9.bin`), which is why the cheats rewrite it continuously. Address = T + offset. |
| `0x02070A5C` | Movement function: `r0` component, `r1` speed vector. `r1[0]` = vx per step. |
| `0x020C9AD0` | Generic ramp function: `(r0 object, r1 pointer to target, r2 pointer to step)`. Used by running, air control, skidding and braking. |
| `0x0212E3F0` | Hero class vtable. Tells the hero apart from enemies (`0x021301D0`). |
| `0x02296248` | Global update counter G. Used as the parity source in the caves. |
| `0x022962B4` | Hero health (8192 full, 1970 per enemy hit). |
| `0x02370400`-`0x023706A8` | Free memory used for code caves (see section 4). |
| `0x022A1874` | Hero x in savestates 1 and 2 (used for measuring). |

---

## 3. What each group of codes does

Codes are of two kinds: **table** (values at `0x02134xxx`, rewritten every frame) and **code** (ARM
instruction patches at `0x02xxxxxx`, overwritten once).

### 3.1 Limiter and clock
- `020067BC`, `020067CC`: **gated limiter**. No longer a fixed `cmp r0,#1`; they call two caves (`023706C0` and `023706AC`).
  The cave watches counter G (`0x02296248`): if G **advances** on each main-loop iteration (gameplay, 3D cutscenes)
  it uses 1 vblank per step = **60 fps**; if G has gone 3 iterations **without advancing** (intro comic, menus, pause,
  revive minigame) it uses 2 vblanks = **original 30 fps**. State at `0x02370690` (previous G, stall counter, threshold).
  This fixed the intro comic, which ran at x2 because its timings count steps and G does not advance in it.
- `02013010/14`, `0201304C/50`: time/animation computations that depend on the step.
- `02070A40`, `02093BBC`, `020B2080` (`E6`) and `020B2018`: physics constants read directly by code (not through the table).

### 3.2 Table T (physics at 60 fps)
Entries from `0x02134204` to `0x0213448C`: speeds ÷2, accelerations ÷4, gravity and jump.
Some with known meaning:

| Address | Value | Meaning |
|---|---|---|
| `02134230` (T+0x3C) | `0x0C00` | max air speed (original `0x1800`). Read by `0x020BF838` and `0x020C9BE8`. With `0x0C00` the **back jump** (Jump+Right together, turn) gives vx 3072 for ~40 steps, equivalent to 30 fps. The 3.4 patches stay (the measured result is only right with both). |
| `02134288` | `0x1400` | epic jump impulse (with `0x1CCD`/`0x0C` at `...280/284`). |
| `02134290` (T+0x9C) | `0x019A` | **run/walk** ramp step. With the CA patch it ends up at 205 per step (÷4 of the original 819). |
| `0213434C` and `0213CA94` | `0x019A` | skid/brake step and related value. |
| `02134458` (T+0x264) | `0x0F33` (3891) | **wall jump horizontal speed**. Original 7782, half 3891. |
| `0212E260` | `0x0800` | **animation timeline clock step** (static class data at `0x0212E244`; routine `0x0205FD30` does `obj+0xDC += [class+0x1C]` every step). Original `0x1000`. Scales Spider-Man's descent on the web line at the start of the game, which ran at x1.7. |
| `02134410/14` | `0x1C00`, `0x159A` | wall jump vertical impulse. |

### 3.3 Movement ramp patches (`020C9AE8`, `020C9B40`, `020C9B48`)
They call caves CT and CA (`0x02370400`, `0x02370410`):
- CT halves the ramp **target** (max speed).
- CA halves the **step** (acceleration). Combined with the already-halved table value, that gives ÷4.
  If the step pointer is `0x02134368`, it divides by 4.

Warning: removing CT made running twice as fast ("ice"). Never remove it again.

### 3.4 Air jump (`020BF838`, `020C9BE8`, `020C9C44`, cave `023706A0`)
The max air speed was read from two places with different values and the side jump came out short.
The fix sets the table to 6144, compares with `asr #1` in air control, and adds a cave for the state entry.

### 3.5 Enemy knockback and death
- `02094D54`, `02094D5C` + caves `02370440`/`02370450`: halve the knockback vx and vy.
- `020B3E40`, `020B3E4C` + caves `02370570`/`02370580`: launch vector on death (height of the last hit).

### 3.6 Enemies
- `0208BADC` + cave `02370540`: countdown between attacks (`obj+0x80`). Only decremented on even steps so it lasts the same real time.
- `02070A6C` + cave `02370600`: enemy **chase speed**. Halves `r1[0]` if it is not the hero **and** it is exactly ±4096. See bug 5.

### 3.7 Timers and minigame
- `0205E308` + cave `02370500`: countdown timer, only advances on even steps (same duration).
- Revive minigame: **no** longer has its own cave. G does not advance in it, so the limiter gate keeps it at 30 fps and its original timers work as they are. (Cave `02370640` and its patch `020EAAE0` were removed.)

---

## 4. Code caves (`0x02370400`-`0x023706A8`)

Free game memory used for custom code. Each code patch replaces one instruction with a `bl` to its
cave, which does the work and returns with `bx lr`.

| Address | Purpose | Patched site |
|---|---|---|
| `02370400` | CT: ramp target halved | `020C9AE8`, `020C9B40` |
| `02370410` | CA: step halved (÷4 if pointer `0x02134368`) | `020C9B48` |
| `02370440`, `02370450` | knockback vx / vy halved | `02094D54`, `02094D5C` |
| `02370500` | countdown on even steps | `0205E308` |
| `02370540` | enemy wait on even steps | `0208BADC` |
| `02370570`, `02370580` | launch vector on death | `020B3E40`, `020B3E4C` |
| `02370600` | enemy chase (÷2 if vx exactly ±4096 and not the hero) | `02070A6C` |
| `02370640` | minigame timer (removed) | `020EAAE0` |
| `023706A0` | reads `T+0x3C` for the air state entry | `020BF838` |

---

## 5. Bug log and lessons (read before touching anything)

1. **Long cheats get cut on the console.** Split into parts of 18 pairs. Symptom: cutscene, knockback and swinging lost.
2. **Wrong game ID.** Must be `CS5E 87DEB62E`.
3. **`02134288` dumped with the original value**, because `dsp.py on` ran after the pokes. Dump the values after patching. The epic jump only works with `0x1400`.
4. **Short side jump**: the air target was being halved twice. Removing CT was a mistake (running went double speed). The right fix is the one in 3.4.
5. **Fast enemy chase / lost knockback.** The chase patch halved *every* enemy vx, including the already-halved knockback. The enemy moved 8711 instead of 82969. Fix: only halve when vx is exactly ±4096 (chase).
6. **Wall jump too long**: `02134458` was 5600 and should be 3891. Measured per step: 5600 against 3891 expected.
7. **Walking start with double acceleration**: `02134290` was ÷2 and should be ÷4. Measured with a recording of short taps: acceleration 409 per step against 205 expected. Now 205.
8. **Patches stay in the emulator's RAM.** `dsp.py off` only restores the limiter and the speed table. Playing "at 30 fps" afterwards to compare still has 60 fps physics and the hero slides. **Reset the emulator after every test.**
9. **False test measurements:** a 30 ms direction tap does not register. Use 80 ms or more. Key order matters (jump before right for the wall jump).
10. **Contaminated savestates.** The original savestates 1 and 2 were saved with cheat patches already applied (limiter, knockback jumps, table). The "original 30 fps" measurements taken on them were not original. Reliable check: compare the state's code sites with the ROM (`rom_sites.json`, read from `arm9.bin`) and that the limiter is `E3500002`. The current states 1 and 2 are verified clean (0 differences with the ROM, G at 30/s).
11. **Slot 0 savestate.** In DeSmuME Shift+F10 saves slot 0 (F10). A recording of mine once overwrote the player's state 0. Never save states from scripts without warning.
12. **Write order:** when applying codes live, write the caves first, then the table, and code patches last. Otherwise the game jumps into an empty cave and hangs.
13. **Back jump** (Z+Right together): came out at vx 6144 (unscaled). Fixed with `02134230=0x0C00`. If the 3.4 patches are also removed it ends up at 1536 (short). Always test on a clean state: mixing live values with other patches gives double divisions.

---

## 6. Status and open items

**Confirmed on the Retroid by the player:** 60 fps limiter, general physics, cutscene, epic jump, skidding, running, side jump, enemy knockback, held wall jump.

**Fixed, pending confirmation on the Retroid:** walking acceleration (`02134290`), and whether enemy chase and the revive minigame look right.

**Open:**
- The wall jump with a **short press** goes lower with the cheat. Measured in state 2: 0.06 s press, height 96719 against 118843 original; 0.12 s, 109506 against 117922; 0.25 s is equal. Probably a "minimum jump impulse" counter not scaled for 60 fps.
- Menus at 30 fps (limiter conditioned on a state flag).
- Symbiote waterfall animation.
- Behaviour of other enemies and the hit-stop counter.
- Fall damage divisors (optional).
- More items as the player lists them.

---

## 7. How it was measured on Windows

Bench in DeSmuME 0.9.13 x64 with JIT off, on the player's savestates:
`1` free roam, `2` wall, `7` combat, `9` revive minigame, `10` starting point for recordings.

1. `locate.py` found the emulator's RAM base (`out/ram.json`).
2. `dsp.py on|off` applied or removed the limiter and speed table.
3. `pokex.py` and `pokec.py` wrote table and code values live.
4. Load a savestate with F1..F10, apply the codes, measure positions (hero, enemy) and G.
5. `keyrec*.py` recorded the player's keys with timestamps; `wj8.py` and `jt3.py` replayed them at 30 and 60 fps to compare trajectories.
6. `kb.py` (knockback), `wj.py`/`wj4.py` (wall jump), `bis_final.py` (bisecting which code hangs the game).

Pass criterion: same real-time trajectory at original 30 fps and at 60 fps with the cheat. Small
differences (up to ~15 %) come from input discretization: a 60 ms tap is ~2 steps at 30 fps and ~4 at 60.

In this workshop all of that is replaced by `tools/test.py`, `tools/play.py` and `tools/ds.py`.

---

## 8. Rebuilding the XML

The XML is built from the code list: pairs sorted by address, split into groups of 18, each group a
`<cheat>` named "60 FPS part k of N" inside the "60 FPS" folder of the `CS5E 87DEB62E` section. The
rest of the XML is the player's (Pokémon, etc.). In this workshop: `tools/codes.py xml games/wos` and
`tools/retroid.py push-cheats`.
