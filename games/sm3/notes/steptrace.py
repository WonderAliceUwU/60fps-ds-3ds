"""Per-step trace of a test run: one line per game step (G change) with chosen values.
Usage: .venv/bin/python games/sm3/notes/steptrace.py <test.json> original|patch <from G> <to G> name=ADDR[:type] ...
G is relative to the state's step counter. Types as in ds.py (default s32).
An argument exec=ADDR logs each execution of ADDR (with G, r0, r1, lr) in between the step lines."""
import json, os, sys
sys.path.insert(0, __import__("os").path.abspath(__file__ + "/../../../../tools"))
import test as T

path, label, g_from, g_to = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
cols, execs = [], []
for a in sys.argv[5:]:
    n, rest = a.split('=')
    if n == 'exec':
        execs.append(int(rest, 16))
        continue
    addr, typ = (rest.split(':') + ['s32'])[:2]
    cols.append((n, int(addr, 16), typ))
spec = json.load(open(path)); spec['_path'] = path
gdir = T.game_dir_of(path)
emu = T.Emu(os.path.join(T.ROOT, T.load_game(gdir)['rom']))
codes = T.read_codes(os.path.join(gdir, 'codes.txt')) if label == 'patch' else []
G = 0x02133CB8
emu.load_state(os.path.join(gdir, spec['state']))
g0 = emu.read(G)
rows = []

def at_sync(e):  # start of the VBlank sync = end of a game step
    g = e.read(G) - g0
    if g_from <= g <= g_to:
        rows.append(f'G{g:4d} ' + ' '.join(f'{n}={e.read(a, t)}' for n, a, t in cols))

def mk(addr):
    def h(e):
        g = e.read(G) - g0
        if g_from <= g <= g_to:
            r = e.regs()
            rows.append(f"   exec {addr:08X} G{g} r0={r['r0'] & 0xffffffff:08X} r1={r['r1'] & 0xffffffff:08X} lr={r['r14'] & 0xffffffff:08X}")
    return h

for x in execs:
    emu.on_exec(x, mk(x))
emu.on_exec(0x02048A3C, at_sync)  # 0x02048A38 itself is hooked by the test counter
T.one_run(emu, spec, gdir, codes, label)
print('\n'.join(rows))
