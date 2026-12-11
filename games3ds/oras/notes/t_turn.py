"""nopbisect test: NPC turn-in-place counter, byte 0x08D21D90 (town.st, 30 Hz orig) counts 0..8 (dur
byte at +1 = 8) from VBlank 38, -> rotation sin/cos at 0x08D21484.., float 0x08D21EAC."""
A = 0x08D21D90


def check(emu, frames):
    emu.run(41)
    a = emu.read(A, "u8")
    emu.run(6)
    return emu.read(A, "u8") != a
