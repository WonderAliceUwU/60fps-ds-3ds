"""Ghidra export of ina_main1 (IE1) as loaded: out/ie123/ghidra_m1/fn/<ADDR>.c, functions.tsv (~5 min).

Function starts = push prologues (extended back over leaf preambles, as deadcode.py) + every bl target in
text; MakeFuncs.java (this folder) creates them before tools/ghidra/ExportDecomp.java exports.

    .venv/bin/python games3ds/ie123/notes/ghidra_m1.py
"""
import os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
import deadcode as D  # noqa: E402

buf, base, lo, hi = D.MODS["m1"]
W = D.words(buf)
starts = [base + 4 * i for i in range((lo - base) // 4, (hi - base) // 4) if (W[i] & 0x0FFF4000) == 0x092D4000]
ss, ext = set(starts), set()
for s in starts:
    a = s
    while a - 4 >= lo and not D.term(W[(a - 4 - base) // 4]) and a - 4 not in ss:
        a -= 4
    ext.add(a)
t = {}
D.branches(buf, base, lo, hi, t)
ext |= {x for x, cs in t.items() if lo <= x < hi for c in cs if (W[(c - base) // 4] & 0x0F000000) == 0x0B000000}
out = os.path.join(ROOT, "out", "ie123", "ghidra_m1")
shutil.rmtree(out, ignore_errors=True)
os.makedirs(os.path.join(out, "project"))
open(os.path.join(out, "funcs.txt"), "w").write("\n".join("%x" % a for a in sorted(ext)))
cmd = ["/opt/homebrew/opt/ghidra/libexec/support/analyzeHeadless", os.path.join(out, "project"), "m1",
       "-import", os.path.join(ROOT, "out", "ie123", "ina_main1.mem"), "-loader", "BinaryLoader",
       "-loader-baseAddr", "0x00A89000", "-processor", "ARM:LE:32:v6",
       "-scriptPath", HERE + ";" + os.path.join(ROOT, "tools", "ghidra"),
       "-postScript", "MakeFuncs.java", os.path.join(out, "funcs.txt"),
       "-postScript", "ExportDecomp.java", out, "-log", os.path.join(out, "ghidra.log")]
with open(os.path.join(out, "output.txt"), "w") as f:
    r = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT,
                       env={**os.environ, "JAVA_HOME": "/opt/homebrew/opt/openjdk@25/libexec/openjdk.jdk/Contents/Home"})
print(len(os.listdir(os.path.join(out, "fn"))), "functions in", out, "exit", r.returncode)
