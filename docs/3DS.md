# 3DS (pending, e.g. Hatsune Miku Project Mirai DX)

The tools in this workshop are for DS. A 3DS game changes almost everything:

| | DS (this workshop) | 3DS |
|---|---|---|
| CPU | ARM9 at 67 MHz | ARM11 MPCore (ARMv6K) |
| Emulator on the Retroid | melonDS | Azahar (`/sdcard/Azahar` folder) |
| Patch format | AR XML imported in melonDS | Gateway/AR cheats in `Azahar/cheats/<titleID>.txt`, or IPS patches to `code.bin` (`load/mods/<titleID>/exefs/code.ips`) |
| Test bench | headless py-desmume | no Python equivalent: Azahar's GDB stub, or manual tests |
| Static analysis | `rom.py` | extract `code.bin` (e.g. 3dstool or ctrtool) and Ghidra |

Idea for Project Mirai DX: it is a rhythm game, so note timing almost certainly follows the audio or
real time, and gameplay logic may not need rescaling. The limiter alone might be enough (double
VSync wait, `gspWaitForVBlank` x2 or `svcSleepThread`), then check animations and sync.
A community 60 fps patch may already exist: look for it before starting.

When it starts: create a separate `games3ds/` with its own flow; don't mix it with the DS tools.
