"""Trace the mover (obj+0xB4, update 0x02089748) of one character during a test.
Usage: .venv/bin/python games/sm3/notes/mover_probe.py <test.json> <obj hex> [original|patch] [max lines]
One line per mover update of that object: step G, time factor [m+0x3C], requests [m+0x34]/[m+0x38],
gravity flag, ramp speeds [m+0xC]/[m+0x24], obj X/Y. Also request calls (0x02089850, with lr) and
writers of [m+0x3C]."""
import json, os, sys
sys.path.insert(0, __import__("os").path.abspath(__file__ + "/../../../../tools"))
import test as T

path, obj = sys.argv[1], int(sys.argv[2], 16)
label = sys.argv[3] if len(sys.argv) > 3 else 'original'
maxn = int(sys.argv[4]) if len(sys.argv) > 4 else 120
spec = json.load(open(path)); spec['_path'] = path
gdir = T.game_dir_of(path)
emu = T.Emu(os.path.join(T.ROOT, T.load_game(gdir)['rom']))
codes = T.read_codes(os.path.join(gdir, 'codes.txt')) if label == 'patch' else []
G = 0x02133CB8
lines = []
state = {'m': 0, 'g0': None}

def out(s):
    if len(lines) < maxn:
        lines.append(s)

def rd(a, t='s32'):
    return emu.read(a, t)

def on_mover(e):
    r = e.regs()
    if r['r1'] != obj + 0x54:
        return
    m = r['r0']
    if m != state['m']:
        if state['m']:
            e.on_write(state['m'] + 0x3C, None)
        state['m'] = m
        e.on_write(m + 0x3C, on_f)
        out(f'mover {m:08X}')
    out(f"G{rd(G) - state['g0']:4d} f={rd(m + 0x3C)} req=({rd(m + 0x34)},{rd(m + 0x38)}) grav={r['r2']} "
        f"v=({rd(m + 0xC)},{rd(m + 0x24)}) xy=({rd(obj + 0x54)},{rd(obj + 0x58)})")

def on_req(e):
    r = e.regs()
    if r['r0'] & 0xffffffff == e.read(obj + 0xB4, 'u32'):
        s32 = lambda v: (v & 0xffffffff) - ((v & 0x80000000) << 1)
        out(f"   req +({s32(r['r1'])},{s32(r['r2'])}) lr={r['r14'] & 0xffffffff:08X} G{rd(G) - state['g0']}")

def on_f(e):
    r = e.regs()
    out(f"   f write pc={r['r15']:08X} lr={r['r14']:08X} val={r['r1'] & 0xffffffff}")

emu.load_state(os.path.join(gdir, spec['state']))
state['g0'] = emu.read(G)
emu.on_exec(0x02089748, on_mover)
emu.on_exec(0x02089850, on_req)
T.one_run(emu, spec, gdir, codes, label)
print('\n'.join(lines))
