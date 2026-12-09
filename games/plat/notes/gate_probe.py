"""Gate chain: sApplication(+0xC currApp) -> app.data(+0x1C) = FieldSystem -> +0x68 runningFieldMap,
+0x10 task, +0x0 processManager(parent, child). Optional: run N frames with inputs and print changes."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))
from ds import Emu
e = Emu("roms/Pokemon Platinum.nds")
SAPP_LIT = 0x02000EBC  # literal of ldr r0,[pc,#0x64] at 0x02000E56
def gate():
    sapp = e.read(SAPP_LIT)
    app = e.read(sapp + 0xC)
    if not app: return (sapp, 0, 0, 0, 0, 0, 0)
    main = e.read(app + 4); fs = e.read(app + 0x1C)
    pm = e.read(fs); return (sapp, main, fs, e.read(fs + 0x68), e.read(fs + 0x10), e.read(pm), e.read(pm + 4))
for n in sys.argv[1:]:
    e.load_state(f"games/plat/states/{n}.dst"); e.run(1)
    s, m, fs, run, task, par, ch = gate()
    print(f"state {n}: sApp={s:08X} main={m:08X} fs={fs:08X} running={run} task={task:08X} parent={par:08X} child={ch:08X}")

if os.environ.get("TRACE"):
    prev = None
    for f in range(int(os.environ["TRACE"])):
        e.run(1, inputs=[(0, 1, "A")] if f % 40 < 3 else [])
        s, m, fs, run, task, par, ch = gate()
        cur = (m, fs, run, task != 0, par != 0, ch)
        if cur != prev:
            print(f"f{f}: main={m:08X} fs={fs:08X} running={run} task={'Y' if task else '-'} parent={'Y' if par else '-'} child={ch:08X}")
            prev = cur
    e.screenshot("out/plat_trace.png")
