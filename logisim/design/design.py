# NAND-only SN74LS247, derived from function table T1 and following the TI logic diagram structure.
import itertools

# T1 segment patterns, abcdefg, 1 = segment OFF (pin high), from the VHDL model / datasheet
PAT = ["0000001", "1001111", "0010010", "0000110", "1001100", "0100100", "0100000", "0001111",
       "0000000", "0000100", "1110010", "1100110", "1011100", "0110100", "1110000", "1111111"]
SEGS = "abcdefg"
VARS = "DCBA"  # code = 8D + 4C + 2B + A

def off_set(seg):
    i = SEGS.index(seg)
    return {n for n in range(16) if PAT[n][i] == "1"}

# ---- exact minimum SOP over 4 variables (brute force on implicants) ----
def implicants():
    out = []
    for lits in itertools.product((None, 0, 1), repeat=4):   # per var D C B A
        cover = {n for n in range(16)
                 if all(l is None or ((n >> (3 - k)) & 1) == l for k, l in enumerate(lits))}
        out.append((lits, frozenset(cover)))
    return out
IMPL = implicants()

def term_str(lits):
    s = "".join(VARS[k] + ("" if l else "'") for k, l in enumerate(lits) if l is not None)
    return s or "1"

def min_sop(on):
    primes = [(l, c) for l, c in IMPL if c and c <= on]
    best = None
    for k in range(1, 6):
        for combo in itertools.combinations(primes, k):
            if set().union(*[c for _, c in combo]) == on:
                cost = (k, sum(sum(x is not None for x in l) for l, _ in combo),
                        sum(sum(x == 0 for x in l) for l, _ in combo))   # prefer true literals
                if best is None or cost < best[0]:
                    best = (cost, combo)
        if best:
            return [l for l, _ in best[1]]

TERMS = {s: min_sop(off_set(s)) for s in SEGS}

if __name__ == "__main__":
    for s in SEGS:
        print(s, "OFF =", " + ".join(term_str(t) for t in TERMS[s]))
