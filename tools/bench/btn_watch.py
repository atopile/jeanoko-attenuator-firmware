import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gpio import OCD, setup, set_mode, BASE
o = OCD(); setup(o)
FREE = ([("A", p) for p in (0, 2, 3, 8, 11, 12, 15)] + [("B", p) for p in range(16) if p not in (11, 12, 13)] + [("C", p) for p in (13, 14, 15)])
def pulls(up):
    for p, i in FREE:
        o.wr(BASE[p] + 0x10, (1 << i) if up else (1 << (i + 16))); set_mode(o, p, i, 0x8)
t0 = time.time(); up = None; base = {}
while time.time() - t0 < 40:
    want = int((time.time() - t0) // 5) % 2 == 0
    if want != up:
        up = want; pulls(up); time.sleep(0.05)
        base = {p: o.rd(BASE[p] + 8) & 0xFFFF for p in "ABC"}
        print(f"{time.time()-t0:5.1f}s  pull-{'up' if up else 'down'}  idle IDR A={base['A']:04x} B={base['B']:04x} C={base['C']:04x}", flush=True)
    for p in "ABC":
        cur = o.rd(BASE[p] + 8) & 0xFFFF; d = cur ^ base[p]
        mine = [i for (q, i) in FREE if q == p and (d >> i) & 1]
        if mine: print(f"{time.time()-t0:5.1f}s  CHANGE P{p}{mine} -> {[(cur >> i) & 1 for i in mine]}", flush=True)
    time.sleep(0.03)
