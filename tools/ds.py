"""Test bench core: headless DeSmuME driven from Python.

Typical use from another script:

    from ds import Emu
    from codes import read_codes
    emu = Emu("roms/game.nds")
    emu.load_state("games/x/states/2.dst")
    emu.set_codes(read_codes("games/x/codes.txt"))   # optional
    trace = emu.run(120, inputs=[(0, 30, "RIGHT"), (10, 4, "A")],
                    watch={"x": (0x022A1874, "s32")})

A "frame" here is ALWAYS one DS VBlank (~1/60 s of real time), so an original
30 fps run and a patched 60 fps run compare frame by frame in real time.
"""
from __future__ import annotations

import lzma
import os
import shutil
import sys
import tempfile
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")


def _silence_c_stdout():
    """DeSmuME prints a lot of noise on C stdout. Send it to out/desmume.log and keep
    Python's stdout clean, so tool output stays short."""
    if os.environ.get("DS_VERBOSE"):
        return
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    os.makedirs(os.path.join(root, "out"), exist_ok=True)
    sys.stdout.flush()
    keep = os.dup(1)
    log = os.open(os.path.join(root, "out", "desmume.log"), os.O_WRONLY | os.O_CREAT | os.O_TRUNC)
    os.dup2(log, 1)
    sys.stdout = os.fdopen(keep, "w", buffering=1)


_silence_c_stdout()
from desmume.emulator import DeSmuME  # noqa: E402

# py-desmume key order (controls.Keys), used by keypad_update
_PYKEY = {"A": 1, "B": 2, "SELECT": 3, "START": 4, "RIGHT": 5, "LEFT": 6,
          "UP": 7, "DOWN": 8, "R": 9, "L": 10, "X": 11, "Y": 12}

TYPES = {  # type -> (bytes, signed)
    "u8": (1, False), "s8": (1, True), "u16": (2, False), "s16": (2, True),
    "u32": (4, False), "s32": (4, True),
}

Code = Tuple[int, int]  # (AR address word, value)


def keymask(names: Iterable[str]) -> int:
    m = 0
    for n in names:
        m |= 1 << (_PYKEY[n.upper()] - 1)
    return m


def parse_keys(spec: str) -> List[str]:
    """'RIGHT+A' -> ['RIGHT', 'A']"""
    return [k.strip().upper() for k in spec.replace(",", "+").split("+") if k.strip()]


class Emu:
    def __init__(self, rom: str):
        from retroid import ensure_rom
        self.e = DeSmuME()
        self.e.open(ensure_rom(rom))
        self.mem = self.e.memory
        self.codes: List[Code] = []
        self.frame = 0

    # ---------- state ----------
    # Savestates are ~11 MB raw, ~1.3 MB with xz. They are always stored as "<name>.dst.xz";
    # callers keep using "<name>.dst" paths and compression is transparent.
    def load_state(self, path: str):
        path = state_path(path)
        if path is None:
            raise FileNotFoundError("savestate not found")
        with tempfile.TemporaryDirectory() as d:
            raw = os.path.join(d, "s.dst")
            with lzma.open(path) as src, open(raw, "wb") as dst:
                shutil.copyfileobj(src, dst)
            self.e.savestate.load_file(raw)
        self.frame = 0

    def save_state(self, path: str):
        path = path[:-3] if path.endswith(".xz") else path
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with tempfile.TemporaryDirectory() as d:
            raw = os.path.join(d, "s.dst")
            self.e.savestate.save_file(raw)
            with open(raw, "rb") as src, lzma.open(path + ".xz", "wb", preset=6) as dst:
                shutil.copyfileobj(src, dst)
        if os.path.exists(path):
            os.remove(path)  # old uncompressed copy

    # ---------- memory ----------
    def read(self, addr: int, typ: str = "u32") -> int:
        size, signed = TYPES[typ]
        acc = self.mem.signed if signed else self.mem.unsigned
        if size == 1:
            return acc[addr]
        if size == 2:
            return acc.read_short(addr)
        return acc.read_long(addr)

    def write(self, addr: int, value: int, size: int = 4):
        value &= (1 << (8 * size)) - 1
        if size == 1:
            self.mem.write_byte(addr, value)
        elif size == 2:
            self.mem.write_short(addr, value)
        else:
            self.mem.write_long(addr, value)

    def regs(self) -> Dict[str, int]:
        r = self.mem.register_arm9
        return {f"r{i}": r[i] for i in range(16)}

    # ---------- Action Replay codes ----------
    def set_codes(self, codes: Sequence[Code]):
        self.codes = list(codes)

    def apply_codes(self):
        """Apply AR codes the way the cheat engine does: writes (types 0, 1, 2) and the conditionals
        3-A with D0 (end if) / D2 (end, clear all conditions).

        All of them are applied between two frames, like melonDS, so order inside the list does not
        matter for plain writes (WoS lesson 12 only applies to one-off pokes). Conditions:
        E: block write (EXXXXXXX count, data lines follow).
        3 if Y > word, 4 if Y < word, 5 if Y == word, 6 if Y != word; 7-A the same on a halfword
        masked with ~(Y >> 16) against Y & 0xFFFF. Other types raise so it gets noticed.
        """
        skip = 0  # nesting depth of conditions that are false
        i, codes = 0, self.codes
        while i < len(codes):
            a, v = codes[i]
            i += 1
            t = a >> 28
            addr = a & 0x0FFFFFFF
            if t == 0xE:  # block write: v bytes from the next (v + 7) // 8 lines (melonDS AREngine)
                lines = codes[i:i + (v + 7) // 8]
                i += (v + 7) // 8
                if not skip:
                    words = [w for pair in lines for w in pair]
                    for k in range(v // 4):
                        self.write(addr + 4 * k, words[k], 4)
                    for k in range(v % 4):
                        self.write(addr + v // 4 * 4 + k, (words[v // 4] >> (8 * k)) & 0xFF, 1)
                continue
            if a >> 24 == 0xD0:
                skip = max(0, skip - 1)
                continue
            if a >> 24 == 0xD2:
                skip = 0
                continue
            if 3 <= t <= 0xA:
                if skip:
                    skip += 1
                    continue
                if t <= 6:
                    cur, want = self.read(addr), v
                else:
                    cur, want = self.read(addr, "u16") & (~(v >> 16) & 0xFFFF), v & 0xFFFF
                ok = {3: want > cur, 4: want < cur, 5: want == cur, 6: want != cur}[3 + (t - 3) % 4]
                if not ok:
                    skip = 1
                continue
            if skip:
                continue
            if t == 0:
                self.write(addr, v, 4)
            elif t == 1:
                self.write(addr, v & 0xFFFF, 2)
            elif t == 2:
                self.write(addr, v & 0xFF, 1)
            else:
                raise ValueError(f"AR code type {t:X} not supported by the bench: {a:08X} {v:08X}")

    # ---------- hooks ----------
    def on_exec(self, addr: int, fn: Optional[Callable[["Emu"], None]]):
        """Call fn(emu) every time the ARM9 executes addr (like registerexec in Lua). None removes it."""
        self.mem.register_exec(addr, None if fn is None else (lambda _a, _s: fn(self)))

    def on_write(self, addr: int, fn: Optional[Callable[["Emu"], None]], size: int = 4):
        """Call fn(emu) when addr..addr+size-1 is written. Read emu.regs()['r15'] / ['r14'] to find the writer."""
        self.mem.register_write(addr, None if fn is None else (lambda _a, _s: fn(self)), size)

    # ---------- running ----------
    def step(self, keys: Iterable[str] = ()):
        self.e.input.keypad_update(keymask(keys))
        if self.codes:
            self.apply_codes()
        self.e.cycle(False)
        self.frame += 1

    def run(self, frames: int, inputs: Sequence[Tuple[int, int, str]] = (),
            watch: Optional[Dict[str, Tuple[int, str]]] = None,
            every: int = 1) -> List[Dict[str, int]]:
        """Advance `frames` frames.

        inputs: list of (start_frame, duration_frames, "KEY+KEY").
        watch:  {"name": (address, type)} sampled after each frame.
        Returns the trace [{"f": frame, name: value, ...}] every `every` frames.
        """
        trace = []
        for f in range(frames):
            held: List[str] = []
            for start, dur, spec in inputs:
                if start <= f < start + dur:
                    held += parse_keys(spec)
            self.step(held)
            if watch and (f % every == 0 or f == frames - 1):
                row = {"f": f}
                for name, (addr, typ) in watch.items():
                    row[name] = self.read(addr, typ)
                trace.append(row)
        return trace

    def screenshot(self, path: str):
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        self.e.screenshot().save(path)


def state_path(path: str) -> Optional[str]:
    """Return the compressed file for a "<name>.dst" path, compressing a legacy raw .dst if found."""
    xz = path if path.endswith(".xz") else path + ".xz"
    raw = xz[:-3]
    if not os.path.exists(xz) and os.path.exists(raw):
        with open(raw, "rb") as src, lzma.open(xz, "wb", preset=6) as dst:
            shutil.copyfileobj(src, dst)
        os.remove(raw)
    return xz if os.path.exists(xz) else None


def parse_addr(s) -> int:
    return s if isinstance(s, int) else int(str(s), 16)


if __name__ == "__main__":
    # Quick check: python tools/ds.py rom.nds [frames]
    rom = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 300
    emu = Emu(rom)
    emu.run(n)
    out = "out/boot.png"
    emu.screenshot(out)
    print(f"OK: ran {n} frames, screenshot at {out}")
