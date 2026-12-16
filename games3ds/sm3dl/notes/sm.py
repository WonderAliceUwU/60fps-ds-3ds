"""Common bench setup for Super Mario 3D Land (EUR v1.0, title 0004000000053F00).
The Retroid runs Azahar in New 3DS mode, so the bench does too."""
import hashlib, os, sys
ROOT = os.path.abspath(__file__ + "/../../../..")
sys.path.insert(0, os.path.join(ROOT, "games3ds", "tools"))
from emu3ds import Emu3DS, OPTIONS  # noqa: E402

ROM = os.path.join(ROOT, "roms", "Super Mario 3D Land.3ds")
OUT = os.path.join(ROOT, "out", "sm3dl")
STATES = os.path.join(ROOT, "games3ds", "sm3dl", "states")


def make_emu(state=None, new3ds=True, debug=False, save="save"):
    opts = dict(OPTIONS)
    if new3ds:
        opts["citra_is_new_3ds"] = "New 3DS"
    emu = Emu3DS(ROM, options=opts, savedir=os.path.join(OUT, save), debug=debug)
    emu.run(1)
    if state:
        emu.load_state(state)
    return emu


def screens(emu):
    data, w, h, pitch = emu.fb
    return data[:pitch * (h // 2)], data[pitch * (h // 2):]


def tophash(emu):
    return hashlib.md5(screens(emu)[0]).digest()


def cadence(emu, frames, keys=None, stick=None):
    """Run `frames` VBlanks; return how many showed a new top-screen image."""
    last, n = None, 0
    if stick is not None:
        emu.stick = stick
    for _ in range(frames):
        emu.step(keys)
        h = tophash(emu)
        if h != last:
            n += 1
        last = h
    return n


TID = "0004000000053F00"
CODE = os.path.join(OUT, "code.bin")
BIN = "/opt/homebrew/bin/arm-none-eabi-"


def assemble(addr, src):
    """Assemble ARM11 source at addr; returns {addr: word}."""
    import subprocess, tempfile
    src = src.replace(";", "\n")
    with tempfile.TemporaryDirectory() as d:
        s, o, elf, b = (os.path.join(d, n) for n in ("p.s", "p.o", "p.elf", "p.bin"))
        open(s, "w").write(".syntax unified\n.arm\n.global _start\n_start:\n" + src + "\n")
        for cmd in ([BIN + "as", "-mcpu=mpcore", "-mfpu=vfpv2", "-mfloat-abi=hard", "-o", o, s],
                    [BIN + "ld", "-Ttext=0x%08X" % addr, "-e", "_start", "-o", elf, o],
                    [BIN + "objcopy", "-O", "binary", "-j", ".text", elf, b]):
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode:
                raise SystemExit(r.stderr.strip())
        data = open(b, "rb").read()
    return {addr + i: int.from_bytes(data[i:i + 4], "little") for i in range(0, len(data), 4)}


def orig_words(words):
    """{addr: original code.bin word} for the addresses of `words`."""
    import struct
    code = open(CODE, "rb").read()
    return {a: struct.unpack_from("<I", code, a - 0x100000)[0] for a in words}


def write_ips(words, dest):
    """words: {addr: u32} over code.bin (base 0x100000) -> IPS file."""
    import struct
    orig = open(CODE, "rb").read()
    out = bytearray(b"PATCH")
    for a in sorted(words):
        o = a - 0x100000
        d = struct.pack("<I", words[a] & 0xFFFFFFFF)
        if o + 4 <= len(orig) and orig[o:o + 4] == d:
            continue
        out += o.to_bytes(3, "big") + (4).to_bytes(2, "big") + d
    out += b"EOF"
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    open(dest, "wb").write(out)


def make_mod_emu(words, state=None, debug=False, save="modsave"):
    """Emu with `words` applied as load/mods/<tid>/exefs/code.ips in its own save dir."""
    ips = os.path.join(OUT, save, "Azahar", "load", "mods", TID, "exefs", "code.ips")
    write_ips(words, ips)
    return make_emu(state, debug=debug, save=save)


def apply(emu, words):
    """Write patch words into a bench emu right after load_state (before the JIT compiles them)."""
    for a, v in words.items():
        emu.write(a, v, 4)


def make_patched(words, state, debug=False):
    emu = make_emu(state, debug=debug)
    apply(emu, words)
    return emu
