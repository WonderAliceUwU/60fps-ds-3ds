"""Decompile the whole game with Ghidra (headless) and leave it as text.

    python tools/ghidra.py games/<game>

Output in out/<game>/ghidra/:
    fn/<ADDRESS>.c   one function per file, header lists its callers
    functions.tsv    index: address, name, size, callers
    refs.tsv         who reads/writes/calls each main-RAM address

Search:  grep -l "0x2296248" out/<g>/ghidra/fn/*.c        (functions using an address)
         grep -P "\\t02296248\\t" out/<g>/ghidra/refs.tsv  (exact references)
The Ghidra project stays in out/<game>/ghidra/project to open in the GUI if needed.
Takes a couple of minutes the first time.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEADLESS = "/opt/homebrew/opt/ghidra/libexec/support/analyzeHeadless"
JAVA_HOME = "/opt/homebrew/opt/openjdk@25/libexec/openjdk.jdk/Contents/Home"


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    gdir = sys.argv[1].rstrip("/")
    slug = os.path.basename(os.path.abspath(gdir))
    bins = os.path.join(ROOT, "out", slug)
    if not os.path.exists(os.path.join(bins, "map.txt")):
        subprocess.run([sys.executable, os.path.join(ROOT, "tools", "rom.py"), "extract", gdir], check=True)
    out = os.path.join(bins, "ghidra")
    proj = os.path.join(out, "project")
    if os.path.exists(out):
        shutil.rmtree(out)
    os.makedirs(proj)
    scripts = os.path.join(ROOT, "tools", "ghidra")
    cmd = [HEADLESS, proj, slug, "-import", os.path.join(bins, "arm9.bin"),
           "-loader", "BinaryLoader", "-loader-baseAddr", "0x02000000",
           "-processor", "ARM:LE:32:v5t",
           "-scriptPath", scripts,
           "-preScript", "AddOverlays.java", bins,
           "-postScript", "ExportDecomp.java", out,
           "-log", os.path.join(out, "ghidra.log")]
    t = time.time()
    with open(os.path.join(out, "output.txt"), "w") as f:
        r = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT,
                           env={**os.environ, "JAVA_HOME": JAVA_HOME})
    for line in open(os.path.join(out, "output.txt")).read().splitlines():
        if "functions exported" in line or "overlay " in line or "ERROR" in line:
            print(line.split("> ", 1)[-1])
    print(f"Done in {time.time() - t:.0f} s, exit code {r.returncode}. Output in {os.path.relpath(out, ROOT)}/")
    sys.exit(r.returncode)


if __name__ == "__main__":
    main()
