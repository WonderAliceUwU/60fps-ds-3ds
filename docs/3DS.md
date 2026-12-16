# 3DS

The tools in this workshop are for DS. A 3DS game changes almost everything:

| | DS (this workshop) | 3DS |
|---|---|---|
| CPU | ARM9 at 67 MHz | ARM11 MPCore (ARMv6K) |
| Emulator on the Retroid | melonDS | Azahar (`/sdcard/Azahar` folder) |
| Patch format | AR XML imported in melonDS | Gateway/AR cheats in `Azahar/cheats/<titleID>.txt`, or IPS patches to `code.bin` (`load/mods/<titleID>/exefs/code.ips`) |
| Test bench | headless py-desmume (`tools/ds.py`) | Azahar libretro core via ctypes (`games3ds/tools/emu3ds.py`) |
| Static analysis | `rom.py` | extract `code.bin` (e.g. 3dstool or ctrtool) and Ghidra |

Idea for Project Mirai DX: it is a rhythm game, so note timing almost certainly follows the audio or
real time, and gameplay logic may not need rescaling. The limiter alone might be enough (double
VSync wait, `gspWaitForVBlank` x2 or `svcSleepThread`), then check animations and sync.
A community 60 fps patch may already exist: look for it before starting.

3DS work lives in `games3ds/` with its own tools; don't mix it with the DS tools.

## Test bench (`games3ds/tools/emu3ds.py`)
The Azahar libretro core loaded in-process with ctypes: no window, no GPU, deterministic.

Setup (once; binary stays out of git, ~7.5 MB zip):
```bash
mkdir -p out/azahar && cd out/azahar && curl -sLO https://github.com/azahar-emu/azahar/releases/download/2127.1/azahar-libretro-macos-arm64-2127.1.zip && unzip -o azahar-libretro-macos-arm64-2127.1.zip && rm azahar-libretro-macos-arm64-2127.1.zip
```
Tested with release 2127.1 (`out/azahar/azahar_libretro.dylib`, arm64).

```python
import sys; sys.path.insert(0, "games3ds/tools")
from emu3ds import Emu3DS
emu = Emu3DS("roms/Pokemon Omega Ruby.3ds")   # boots in ~0.1 s
emu.run(600)                                   # 600 VBlanks; ~40 fps on this Mac (software renderer)
emu.run(5, keys="DOWN"); emu.run(5, keys="A+R")  # held keys; names in emu3ds.KEYS (ZL/ZR = L2/R2)
emu.save_state("games3ds/oras/states/1.st")    # retro_serialize, xz -> 1.st.xz (~7 MB)
emu.load_state("games3ds/oras/states/1.st")
emu.read(0x08C650C1, "u8"); emu.write(0x08C650C1, 1, 1); emu.read_bytes(addr, n)
emu.screenshot("out/oras/shot.png")            # 400x480: top screen above bottom screen
```
- One frame = one `retro_run()` = one 3DS VBlank, like `ds.py`. Replaying from a state is
  deterministic (same framebuffer after the same frames and inputs).
- **RAM access.** The core's `retro_get_memory_data`/`retro_get_memory_size` return NULL/0 and
  `retro_cheat_set` is an empty function, so neither works. Instead `emu3ds` finds the emulator's own
  page table (`Memory::PageTable::pointers`: 2^20 host pointers, one per 4 KiB guest page) by scanning
  the process: it finds the host copy of code.bin's first page (guest 0x00100000; only its first 0x400
  bytes are matched, so a mod that patches code later in that page still works), then the 8-byte slot
  pointing at it, and checks the neighbours. Takes ~4 s once (cached; redone after `load_state`).
  Every mapped guest virtual address works: code 0x001xxxxx, heap 0x08xxxxxx, linear heap. The GDB
  stub was not needed.
- Writes to **code** pages are not seen by already-compiled JIT blocks; patch code with an IPS mod
  or a hook instead. Data writes (heap) take effect immediately.
- Core options are set in `emu3ds.OPTIONS` (Software renderer, CPU JIT, HLE audio, Old 3DS, English,
  1x, default layout); override with `Emu3DS(rom, options={...})`. Core logs: `out/azahar/azahar.log`.
- The emulated SD/NAND is `out/azahar/save/Azahar/` (local only, never uploaded). A game save goes in
  `sdmc/Nintendo 3DS/000.../000.../title/00040000/<tid low>/data/00000001/main`. The game reads it at
  boot, so states made without a save stay valid but booting with one skips the language menu.
- **Software renderer crash and `swguard`.** Azahar's software rasterizer reads textures with no
  bounds check. In ORAS's opening cinematic it reads far outside the emulated memory and the process
  died (SIGSEGV in thread "SwRenderer workers", core offset 0xbb215c, Old and New 3DS alike).
  Reserving the host gaps did not help (they move as memory is freed). `games3ds/tools/swguard.c`
  (built by `emu3ds` with clang into `out/azahar/swguard.dylib`) installs a SIGSEGV handler: a
  faulting load inside the core's `__text` on a SwRenderer thread returns 0 and is skipped. Only pixel
  values change, never emulated CPU state. `emu._guard.swguard_count()` says how many were absorbed.
  dynarmic prints a line per fault on C stderr, which `emu3ds` sends to `out/azahar/stderr.log`
  (set `EMU3DS_VERBOSE=1` to keep it on the terminal).
- `azahar.log` is capped at 20 MB by `emu3ds` (a crashed guest logs an exception dump per
  instruction; it once grew to 126 GB and filled the disk).
- Speed: ~40 fps in light scenes, ~8 fps on 3D-heavy ones (title screen, cinematics); boot to the
  overworld takes a few minutes, so always start from a state.
- One `Emu3DS` per process (libretro cores are singletons). `close()` runs at exit; without it the
  core's threads call into a finalizing Python and crash.
- Circle pad: `emu.stick = (x, y)`, each -1.0..1.0 (y +1 = down), tested (ORAS free movement).
- Not done yet: touch input is wired (`emu.touch = (x, y)` on the bottom screen) but untested; no
  `on_exec` hooks; no cheats (Gateway codes have to be applied by hand with `write`).
- Separate save dir: `Emu3DS(rom, savedir="out/<g>/modtest/save")` gives the core its own Azahar
  user dir (nand, sdmc, `load/mods`), so a mod can be tested without touching other bench runs.

## Memory watchpoints (debug core)
**Use this instead of NOP-bisecting stores.** "Who writes this address?" takes seconds:
```python
emu = Emu3DS(rom, debug=True)          # loads out/azahar/azahar_debug_libretro.dylib
emu.run(1); emu.load_state(st)
for kind, size, value, vaddr, pc, lr in emu.watch(0x08D20814, 2, frames=40, keys="RIGHT"):
    ...                                 # also watch_add / watch_hits / watch_clear, reads=True
```
The game runs normally (Azahar's own watchpoint pages: accesses to a watched page take the slow
path and are recorded, nothing is dropped). `pc` is the PC dynarmic last synced, normally the start
of the basic block that made the access (the store is at or after it); `lr` is the caller.
Example (ORAS, walking right from `field.st`): the tile-step duration 0x08D20814 is written at
PC 0x775084 (StartMove; the `strh` is at 0x7750A0) with LR 0x7336E8 (the walk call site). The same
answer took a 27-candidate NOP bisection before. Watching costs little speed. States made with the
official core load in the debug core.

The debug core is Azahar 2127.1 built from source with `games3ds/tools/azahar-watch.patch` (a hook in
`Memory::MemorySystem` watchpoint paths + 3 exported functions). Rebuild (~20 min on this Mac):
```bash
brew install cmake ninja
git clone --depth 1 --branch 2127.1 --recurse-submodules --shallow-submodules https://github.com/azahar-emu/azahar.git out/azahar-src/src
cd out/azahar-src/src && git apply ../../../games3ds/tools/azahar-watch.patch
MACOSX_DEPLOYMENT_TARGET=11.0 cmake -G Ninja -DENABLE_LIBRETRO=ON -DCMAKE_BUILD_TYPE=Release -DCMAKE_OSX_ARCHITECTURES=arm64 . -B build && cmake --build build --target citra_libretro
cp build/bin/Release/azahar_libretro.dylib ../../azahar/azahar_debug_libretro.dylib
```
`out/azahar-src` is ~3 GB with the build; `tools/clean.py out` may delete it (the dylib copy in
`out/azahar/` is what the bench uses).

## Standalone ROM from a LayeredFS mod
`games3ds/tools/romfs_replace.py <in.3ds> <romfs dir> <out.3ds> --check` bakes replacement RomFS
files (same paths as a `load/mods/<tid>/romfs/` folder) into a decrypted .3ds: level 3 relaid out,
IVFC hash tree and NCCH/NCSD headers recomputed, later partitions kept. `--check` verifies the hash
tree and each replaced file. ExeFS patches (`code.ips`) are not applied.
