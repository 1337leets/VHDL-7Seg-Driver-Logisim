# Gate-level NAND netlist of the SN74LS247 and an exhaustive check against table T1.
import itertools
from design import TERMS, PAT, SEGS, VARS

# gate list: (name, kind, inputs). kind: "nand" push-pull, "od" open-drain NAND (74HC03)
G = []
def nand(name, *ins, kind="nand"):
    G.append((name, kind, list(ins))); return name

# input stage, as in the TI diagram
for x in "ABC":
    nand(f"{x}n", x, "LT")            # complement line, forced 1 by lamp test
nand("Dn", "D", "D")                  # D only has an inverter
for x in "ABCD":
    nand(f"{x}p", f"{x}n", "BIRBO")   # true line, forced 1 by blanking
nand("RBIn", "RBI", "RBI")            # RBI inverter
# ripple blanking output: 6-input NAND, made open-drain with the same polarity
nand("RBOpp", "LT", "RBIn", "An", "Bn", "Cn", "Dn")
nand("RBOi", "RBOpp", "RBOpp")
nand("RBOod", "RBOi", "RBOi", kind="od")

lit = lambda v, pol: f"{v}p" if pol else f"{v}n"
for s in SEGS:
    tnames = []
    for k, t in enumerate(TERMS[s]):
        ins = [lit(VARS[i], pol) for i, pol in enumerate(t) if pol is not None]
        if s == "g" and all(pol in (None, 0) for pol in t):
            ins.append("LT")                       # D'C'B' is gated by LT, like the TI diagram
        if len(ins) == 1:
            ins = ins * 2                          # single literal: NAND used as inverter
        tnames.append(nand(f"{s}t{k+1}", *ins))
    nand(f"{s}or", *tnames)                        # OR of the terms (segment OFF)
    nand(f"{s}nor", f"{s}or", f"{s}or")            # NOR, as in the TI diagram
    nand(f"{s}out", f"{s}nor", f"{s}nor", kind="od")  # inverting open-drain output

def simulate(A, B, C, D, LT, RBI, BI_ext):
    """BI_ext: None = pin released (pull-up), 0 = driven low externally."""
    v = dict(A=A, B=B, C=C, D=D, LT=LT, RBI=RBI)
    node = 1
    for _ in range(4):                      # settle the wired-AND BI/RBO node
        v["BIRBO"] = node
        for name, kind, ins in G:
            v[name] = 0 if all(v[i] for i in ins) else 1
        node = v["RBOod"] & (1 if BI_ext is None else BI_ext)
    seg = "".join(str(v[f"{s}out"]) for s in SEGS)
    return seg, node

def reference(A, B, C, D, LT, RBI, BI_ext):
    code = 8 * D + 4 * C + 2 * B + A
    if BI_ext == 0:
        return "1111111", 0
    ripple = RBI == 0 and LT == 1 and code == 0
    if LT == 0:
        return "0000000", 1
    if ripple:
        return "1111111", 0
    return PAT[code], 1

errors = 0; n = 0
for A, B, C, D, LT, RBI in itertools.product((0, 1), repeat=6):
    for BI in (None, 0):
        n += 1
        got, ref = simulate(A, B, C, D, LT, RBI, BI), reference(A, B, C, D, LT, RBI, BI)
        if got != ref:
            errors += 1
            print("MISMATCH", dict(A=A, B=B, C=C, D=D, LT=LT, RBI=RBI, BI=BI), got, ref)
print(f"{n} cases, {errors} errors")

from collections import Counter
size = Counter((kind, len(ins)) for _, kind, ins in G)
print("gates:", dict(size), "total", len(G))
