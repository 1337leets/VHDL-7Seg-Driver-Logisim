# Compares the truth table printed by "logisim-evolution -t table" with function table T1.
import sys
import netlist

rows = open(sys.argv[1]).read().split("\n")
idx = {h: i for i, h in enumerate(rows[0].split())}
n = bad = 0
for r in rows[1:]:
    v = r.split()
    if not v:
        continue
    g = {k: v[i] for k, i in idx.items()}
    A, B, C, D, LT, RBI, BI = (int(g[k]) for k in ["A", "B", "C", "D", "LT", "RBI", "BI"])
    seg, rbo = netlist.reference(A, B, C, D, LT, RBI, None if BI else 0)
    n += 1
    if "".join(g[f"seg_{s}"] for s in "abcdefg") != seg or g["RBO"] != str(rbo):
        bad += 1
        print("MISMATCH", g, seg, rbo)
print(f"Logisim: {n} rows, {bad} mismatches")
sys.exit(1 if bad or n != 128 else 0)
