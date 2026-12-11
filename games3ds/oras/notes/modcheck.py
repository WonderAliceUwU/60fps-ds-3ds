"""Check the Azahar mod (build_mod.py) against the cheat: from a state booted with the mod
(modboot.py), every cave word and every hook of the loaded CRO must hold the same word the cheat
writes (thunk hooks: the `b` on the thunk instead of the word). Then walk in grass until a wild
battle, check the battle CRO the same way, fight by mashing A and come back to the field.

    .venv/bin/python games3ds/oras/notes/modcheck.py out/oras/modtest/field_mod.st
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import modboot as M  # noqa: E402
import patch60 as P  # noqa: E402

import build_mod as B  # noqa: E402

MOD = M.INSTALLED  # the mod the state was booted with


def expected():
    """{address: byte} that the installed mod changes: IPS records (code.bin) and the bytes that
    differ between the original and the modded CROs (mapped at 0x006F3000)."""
    code, cros = {}, {}
    d = open(os.path.join(MOD, "exefs", "code.ips"), "rb").read()
    i = 5
    while d[i:i + 3] != b"EOF":
        off = int.from_bytes(d[i:i + 3], "big")
        n = int.from_bytes(d[i + 3:i + 5], "big")
        for k in range(n):
            code[B.CODE_BASE + off + k] = d[i + 5 + k]
        i += 5 + n
    files, f = B.romfs_files(B.ROM)
    for name in B.CROS:
        o, size = files["/" + name]
        f.seek(o)
        orig = f.read(size)
        new = open(os.path.join(MOD, "romfs", name), "rb").read()
        cros[name] = {B.CRO_BASE + k: new[k] for k in range(size) if new[k] != orig[k]}
    return code, cros


CODE, CROS = expected()


def check(emu, where):
    bad = sum(emu.read(a, "u8") != b for a, b in CODE.items())
    print(f"{where}: code.bin {len(CODE) - bad}/{len(CODE)} patched bytes ok")
    if not emu.host(B.CRO_BASE):
        print(f"{where}: no CRO at 0x{B.CRO_BASE:X}")
    for name, want in CROS.items():
        ok = sum(emu.read(a, "u8") == b for a, b in want.items())
        print(f"{where}: {name} {ok}/{len(want)} patched bytes in RAM", flush=True)


emu = M.new_emu()
emu.run(1)
emu.load_state(sys.argv[1])
check(emu, "field")
print("flag", emu.read(P.FLAG, "u8"))
for i in range(6000):
    keys = ("RIGHT", "UP", "LEFT", "DOWN")[(i // 45) % 4] + ("+B" if (i // 900) % 2 else "")
    emu.step(keys)
    M.enabler(emu)
    if M.hooked(emu, M.MOTB):
        print("battle at", i, flush=True)
        break
else:
    raise SystemExit("no battle")
emu.run(600)
check(emu, "battle")
print("flag", emu.read(P.FLAG, "u8"))
emu.screenshot("out/oras/modtest/battle.png")
for i in range(6000):
    emu.step("A" if i % 30 < 2 else None)
    M.enabler(emu)
    if M.hooked(emu, M.DUR) and i > 300:
        print("back in the field at", i, flush=True)
        break
emu.run(120)
emu.screenshot("out/oras/modtest/after.png")
check(emu, "field again")
print("flag", emu.read(P.FLAG, "u8"))
