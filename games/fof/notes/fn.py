"""Print the Ghidra function containing each address: fn.py ADDR [ADDR...] [-p] (-p prints the C)."""
import sys, bisect
rows = []
for l in open("out/fof/ghidra/functions.tsv"):
    p = l.rstrip("\n").split("\t")
    try: rows.append((int(p[0], 16), p))
    except ValueError: pass
rows.sort(); starts = [r[0] for r in rows]
for a in [x for x in sys.argv[1:] if x != "-p"]:
    i = bisect.bisect_right(starts, int(a, 16)) - 1
    print(a, "->", "\t".join(rows[i][1]))
    if "-p" in sys.argv: print(open(f"out/fof/ghidra/fn/{rows[i][1][0].upper()}.c").read())
