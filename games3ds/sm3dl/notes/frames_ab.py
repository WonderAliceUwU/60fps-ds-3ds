"""Frame dumps of the same state, original and patched, optional input script: frames_ab.py <state|.cst> <n> <tag> ["<steps>"]
-> out/sm3dl/fab_<tag>_{0,1}.npy (gray top screens, one per VBlank)."""
import os, sys, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import sm


def side(st, patched, n, out, script):
    import ab60, tabreads_steps as T
    emu = ab60.load(st, patched)
    fr = []
    import itertools
    # steps() sets emu.stick while it is iterated: consume it lazily, one step at a time
    for k in itertools.islice(itertools.chain(T.steps(emu, script) if script else (), itertools.repeat(None)), n):
        emu.step(k)
        data, w, h, pitch = emu.fb
        a = np.frombuffer(bytes(sm.screens(emu)[0]), dtype=np.uint8).reshape(h // 2, pitch)[:, :w * 4]
        fr.append(a.reshape(h // 2, w, 4)[..., :3].mean(axis=2).astype(np.uint8))
    np.save(out, np.array(fr))


if __name__ == "__main__":
    if sys.argv[1] == "--side":
        side(sys.argv[2], sys.argv[3] == "1", int(sys.argv[4]), sys.argv[5], sys.argv[6]); sys.exit()
    st, n, tag = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    script = sys.argv[4] if len(sys.argv) > 4 else ""
    ps = [subprocess.Popen([sys.executable, __file__, "--side", st, p, str(n),
                            os.path.join(sm.OUT, f"fab_{tag}_{p}.npy"), script]) for p in "01"]
    for p in ps:
        p.wait()
