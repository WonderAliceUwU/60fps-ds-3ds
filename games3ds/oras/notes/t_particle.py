"""nopbisect test: BtlvParticle 0x08577698 (battle_turn.st, 30 Hz) +0xBC counts down 52->0 from VBlank ~165
(one per update; gfl::grp::g3d::Particle sub-object at +0xB8)."""
VT, O = 0x007D81D8, 0x08577698


def check(emu, frames):
    emu.run(180)
    if emu.read(O) != VT:
        return True
    a = emu.read(O + 0xBC)
    emu.run(10)
    if emu.read(O) != VT or a == 0:
        return True
    return emu.read(O + 0xBC) != a
