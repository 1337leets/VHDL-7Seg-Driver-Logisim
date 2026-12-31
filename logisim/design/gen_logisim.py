# Writes ls247_nand.circ (Logisim-evolution 4.1) from the NAND netlist in netlist.py.
# Layout follows the TI logic diagram: input stage on the left, vertical lines for the true and
# complement inputs, one column of product-term gates, then the OR and output stage on the right.
import sys
from collections import defaultdict
import netlist  # runs the 128-case table check on import

GATES = {name: (kind, ins) for name, kind, ins in netlist.G}
SIZE = 50
comps = []            # xml strings
wires = []            # ((x1,y1),(x2,y2),net)
pins = defaultdict(set)  # point -> nets of component ports there

def W(net, *pts):
    for p, q in zip(pts, pts[1:]):
        if p != q:
            wires.append((p, q, net))

def in_off(n, i):
    """Input pin offset of a size-50 NAND facing east, relative to its output point."""
    if n <= 3:
        a, d, lo = -10, 20, 20
    else:
        a, d, lo = -5, 10, 10
    dy = a * (n - 1) + d * i if n % 2 else a * n + d * i + (lo if i >= n // 2 else 0)
    return (-(SIZE + 10), dy)

def nand(name, x, y, od=False):
    kind, ins = GATES[name]
    n = len(ins)
    attrs = f'<a name="inputs" val="{n}"/><a name="size" val="{SIZE}"/>'
    if kind == "od" or od:
        attrs += '<a name="out" val="0Z"/>'
    comps.append(f'<comp lib="1" loc="({x},{y})" name="NAND Gate">{attrs}<a name="label" val=""/></comp>')
    pins[(x, y)].add(name)
    pts = []
    for i, net in enumerate(ins):
        dx, dy = in_off(n, i)
        p = (x + dx, y + dy)
        pins[p].add(net)
        pts.append((p, net))
    return pts

def pin(label, x, y, output=False):
    a = f'<a name="label" val="{label}"/><a name="appearance" val="classic"/>'
    if output:
        a += '<a name="facing" val="west"/><a name="output" val="true"/>'
    comps.append(f'<comp lib="0" loc="({x},{y})" name="Pin">{a}</comp>')

def pullup(x, y, net):
    comps.append(f'<comp lib="0" loc="({x},{y})" name="Pull Resistor"><a name="pull" val="1"/></comp>')
    pins[(x, y)].add(net)

def text(s, x, y, size=16):
    comps.append(f'<comp lib="9" loc="({x},{y})" name="Text"><a name="text" val="{s}"/>'
                 f'<a name="font" val="SansSerif bold {size}"/></comp>')

def tie2(src_pt, net, gx, gy):
    """Gate at (gx,gy) whose two inputs are both `net`, fed from src_pt on the same row."""
    (p0, _), (p1, _) = nand_pts[(gx, gy)]
    tx = p0[0] - 20
    W(net, src_pt, (tx, gy))
    W(net, (tx, p0[1]), (tx, p1[1]))
    W(net, (tx, p0[1]), p0)
    W(net, (tx, p1[1]), p1)

nand_pts = {}
def place(name, x, y):
    nand_pts[(x, y)] = nand(name, x, y)
    return nand_pts[(x, y)]

# ---------------- input stage ----------------
X1, X2 = 300, 420            # output x of the two input-stage columns
LTX, BIX = 200, 350          # vertical LT line and vertical BI/RBO line
BUS = ["An", "Ap", "Bn", "Bp", "Cn", "Cp", "Dn", "Dp", "LT", "RBIn"]
BX = {s: 470 + 20 * i for i, s in enumerate(BUS)}
taps = defaultdict(list)      # bus net -> y of every tap

text("SN74LS247 built from NAND gates only", 560, 40, 22)
pinno = {"A": 7, "B": 1, "C": 2, "D": 6}
for k, v in enumerate("ABCD"):
    yb = 100 + 130 * k
    pin(v, 100, yb + 20)
    text(f"pin {pinno[v]}", 60, yb + 45, 11)
    c1 = place(f"{v}n", X1, yb + 40)
    if v == "D":
        W("D", (100, yb + 20), (220, yb + 20), c1[0][0])
        W("D", (220, yb + 20), (220, yb + 60), c1[1][0])
    else:
        W(v, (100, yb + 20), c1[0][0])
        W("LT", (LTX, yb + 60), c1[1][0]); taps["LTv"].append(yb + 60)
    c2 = place(f"{v}p", X2, yb + 60)
    W(f"{v}n", (X1, yb + 40), (330, yb + 40), c2[0][0])
    W(f"{v}n", (330, yb + 40), (330, yb), (BX[f"{v}n"], yb)); taps[f"{v}n"].append(yb)
    W("BIRBO", (BIX, yb + 80), c2[1][0]); taps["BIv"].append(yb + 80)
    W(f"{v}p", (X2, yb + 60), (BX[f"{v}p"], yb + 60)); taps[f"{v}p"].append(yb + 60)

# ---------------- product terms, OR, output ----------------
TX, OX, NX, DX, OUTX = 760, 910, 1010, 1110, 1210
y = 100
seg_rows = {}
for s in "abcdefg":
    terms = [g for g in GATES if g.startswith(f"{s}t")]
    k = len(terms)
    ys = [y + 60 * j for j in range(k)]
    yc = (ys[0] + ys[-1]) // 2
    yc -= yc % 10
    orp = place(f"{s}or", OX, yc)
    for j, (tname, ty) in enumerate(zip(terms, ys)):
        for p, net in place(tname, TX, ty):
            W(net, (BX[net], p[1]), p); taps[net].append(p[1])
        ip = orp[j][0]
        xj = 780 + 20 * j
        W(tname, (TX, ty), (xj, ty), (xj, ip[1]), ip)
    place(f"{s}nor", NX, yc)
    tie2((OX, yc), f"{s}or", NX, yc)
    place(f"{s}out", DX, yc)
    tie2((NX, yc), f"{s}nor", DX, yc)
    W(f"{s}out", (DX, yc), (OUTX, yc))
    pullup(1160, yc, f"{s}out")
    pin(f"seg_{s}", OUTX, yc, output=True)
    text(f"pin { {'a':13,'b':12,'c':11,'d':10,'e':9,'f':15,'g':14}[s] }", OUTX + 40, yc + 25, 11)
    seg_rows[s] = yc
    y = ys[-1] + 90

# ---------------- ripple blanking ----------------
yr = y + 30
for p, net in place("RBOpp", TX, yr):
    W(net, (BX[net], p[1]), p); taps[net].append(p[1])
place("RBOi", 860, yr)
tie2((TX, yr), "RBOpp", 860, yr)
place("RBOod", 960, yr)
tie2((860, yr), "RBOi", 960, yr)
pins[(960, yr)] = {"BIRBO"}
NODE = (1060, yr)
W("BIRBO", (960, yr), NODE, (OUTX, yr))
pullup(1060, yr, "BIRBO")
pin("RBO", OUTX, yr, output=True)
text("pin 4 (BI/RBO node)", OUTX + 70, yr + 25, 11)
# external open-collector driver for the BI input (test fixture, not part of the chip)
yfx = yr + 200
pin("BI", 100, yfx)
text("BI input, pin 4", 75, yfx + 25, 11)
GATES["FXi"] = ("nand", ["BIin", "BIin"]); GATES["FXod"] = ("od", ["FXi", "FXi"])
place("FXi", 860, yfx)
W("BIin", (100, yfx), (780, yfx))
tie2((780, yfx), "BIin", 860, yfx)
place("FXod", 960, yfx)
tie2((860, yfx), "FXi", 960, yfx)
pins[(960, yfx)] = {"BIRBO"}
W("BIRBO", (960, yfx), (1060, yfx), NODE)
text("test fixture: open-collector driver for BI, not part of the chip", 760, yfx + 50, 12)
# BI/RBO line back to the input stage
ybot = yfx + 80
W("BIRBO", (1060, yfx), (1060, ybot), (BIX, ybot)); taps["BIv"].append(ybot)
# LT and RBI pins
yLT, yRBI = yr - 40, yr + 40
pin("LT", 100, yLT)
text("pin 3", 60, yLT + 25, 11)
W("LT", (100, yLT), (LTX, yLT), (BX["LT"], yLT)); taps["LTv"].append(yLT); taps["LT"].append(yLT)
pin("RBI", 100, yRBI + 60)
text("pin 5", 60, yRBI + 85, 11)
rp = place("RBIn", 420, yRBI + 60)
W("RBI", (100, yRBI + 60), (340, yRBI + 60))
tie2((340, yRBI + 60), "RBI", 420, yRBI + 60)
W("RBIn", (420, yRBI + 60), (BX["RBIn"], yRBI + 60)); taps["RBIn"].append(yRBI + 60)

# vertical lines, split at every tap
def vline(net, x, ys):
    ys = sorted(set(ys))
    for a, b in zip(ys, ys[1:]):
        W(net, (x, a), (x, b))
for net in BUS:
    vline(net, BX[net], taps[net])
vline("LT", LTX, taps["LTv"])
vline("BIRBO", BIX, taps["BIv"])
NAMES = {'An': "A'", 'Ap': 'A', 'Bn': "B'", 'Bp': 'B', 'Cn': "C'", 'Cp': 'C', 'Dn': "D'", 'Dp': 'D', 'LT': 'LT', 'RBIn': "RBI'"}
for i, (s, xx) in enumerate(BX.items()):
    text(NAMES[s], xx, 72 if i % 2 else 86, 11)

# ---------------- seven-segment display ----------------
DXp, DYp = 1360, 40
comps.append(f'<comp lib="6" loc="({DXp},{DYp})" name="7-Segment Display"><a name="active" val="false"/></comp>')
SEGPIN = {"g": (0, 0), "f": (10, 0), "a": (20, 0), "b": (30, 0), "e": (0, 60), "d": (10, 60), "c": (20, 60)}
top_i = 0
for s in "abcdefg":
    px, py = SEGPIN[s]
    p = (DXp + px, DYp + py)
    pins[p].add(f"{s}out")
    yc = seg_rows[s]
    if py == 60:   # bottom pin, approach from below
        W(f"{s}out", (1190, yc), (1190, yc - 30), (p[0], yc - 30), p)
    else:          # top pin, go round the right side and come down from above
        xr = 1440 + 10 * top_i
        ya = DYp - 10 - 10 * top_i
        W(f"{s}out", (1190, yc), (1190, yc - 30), (xr, yc - 30), (xr, ya), (p[0], ya), p)
        top_i += 1

# ---------------- connectivity check and wire splitting ----------------
def on_seg(p, a, b):
    (x, y), (x1, y1), (x2, y2) = p, a, b
    if x1 == x2 == x:
        return min(y1, y2) < y < max(y1, y2)
    if y1 == y2 == y:
        return min(x1, x2) < x < max(x1, x2)
    return False

points = defaultdict(set)
for a, b, n in wires:
    assert a[0] == b[0] or a[1] == b[1], (a, b, n)
    points[a].add(n); points[b].add(n)
for p, ns in pins.items():
    points[p] |= ns
bad = [(p, ns) for p, ns in points.items() if len(ns) > 1]
final = []
for a, b, n in wires:
    cuts = [a, b]
    for p, ns in points.items():
        if on_seg(p, a, b):
            if ns - {n}:
                bad.append((p, ns | {n}))
            else:
                cuts.append(p)
    cuts.sort()
    final += [(p, q, n) for p, q in zip(cuts, cuts[1:])]
# colinear overlaps between different nets
for i, (a, b, n) in enumerate(final):
    for c, d, m in final[i + 1:]:
        if n != m and (on_seg(c, a, b) or on_seg(d, a, b) or on_seg(a, c, d) or on_seg(b, c, d)
                       or {a, b} == {c, d}):
            bad.append(((a, b), {n, m}))
if bad:
    for x in bad[:30]:
        print("CONFLICT", x)
    sys.exit(1)

body = "\n".join("    " + c for c in comps) + "\n" + "\n".join(
    f'    <wire from="({a[0]},{a[1]})" to="({b[0]},{b[1]})"/>' for a, b, _ in final)
xml = f'''<?xml version="1.0" encoding="UTF-8" standalone="no"?>
<project source="4.1.0" version="1.0">
  This file is intended to be loaded by Logisim-evolution v4.1.0(https://github.com/logisim-evolution/).
  <lib desc="#Wiring" name="0"/>
  <lib desc="#Gates" name="1"/>
  <lib desc="#I/O" name="6"/>
  <lib desc="#Base" name="9"/>
  <main name="main"/>
  <options>
    <a name="gateUndefined" val="ignore"/>
    <a name="simlimit" val="1000"/>
    <a name="simrand" val="0"/>
  </options>
  <circuit name="main">
    <a name="circuit" val="main"/>
{body}
  </circuit>
</project>
'''
out = sys.argv[1] if len(sys.argv) > 1 else "ls247_nand.circ"
open(out, "w", encoding="utf-8").write(xml)
print("wrote", out, len(comps), "components", len(final), "wires")
