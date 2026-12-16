"""Shared step parser: "KEYS:n", "w:n", "S=x,y[+KEYS]:n"."""


def steps(emu, script):
    for step in script.split():
        k, f = step.rsplit(":", 1)
        if k.startswith("S="):
            st_, _, keys_ = k[2:].partition("+")
            emu.stick = tuple(map(float, st_.split(","))); k = keys_ or "w"
        for _ in range(int(f)):
            yield None if k == "w" else k
        emu.stick = None
