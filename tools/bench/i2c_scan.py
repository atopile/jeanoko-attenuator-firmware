# Bit-banged I2C address probe on every ordered pin pair (SCL, SDA). Open-drain style:
# "high" = input with pull-up, "low" = open-drain output driving 0.
import os, sys, itertools, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gpio import OCD, setup, set_mode, BASE
FREE = ([("A", p) for p in (0, 2, 3, 4, 5, 6, 7, 8, 11, 12, 15)] + [("B", p) for p in range(16) if p not in (11, 12, 13)]
        + [("C", p) for p in (13, 14, 15)])
o = OCD(); setup(o)
def rel(p, i): o.wr(BASE[p] + 0x10, 1 << i); set_mode(o, p, i, 0x8)          # pull-up input
def low(p, i): o.wr(BASE[p] + 0x10, 1 << (i + 16)); set_mode(o, p, i, 0x6)   # open-drain low
def rd(p, i): return (o.rd(BASE[p] + 8) >> i) & 1
for p, i in FREE: rel(p, i)
idle = {q: rd(*q) for q in FREE}
print("pins reading high at idle (pull-up):", [f"P{p}{i}" for (p, i), v in idle.items() if v])
def probe(scl, sda, addr):
    rel(*scl); rel(*sda)
    if not (rd(*scl) and rd(*sda)): return None
    low(*sda); low(*scl)                                   # START
    for b in range(7, -1, -1):
        (rel if ((addr << 1) >> b) & 1 else low)(*sda)
        rel(*scl); low(*scl)
    rel(*sda); rel(*scl); ack = rd(*sda) == 0; low(*scl)   # ACK bit
    low(*sda); rel(*scl); rel(*sda)                        # STOP
    return ack
t = time.time(); hits = []
cands = [q for q in FREE if idle[q]]
for scl, sda in itertools.permutations(cands, 2):
    for a in (0x3C, 0x3D):
        r = probe(scl, sda, a)
        if r: hits.append((scl, sda, hex(a))); print("ACK", f"SCL=P{scl[0]}{scl[1]} SDA=P{sda[0]}{sda[1]} addr {hex(a)}", flush=True)
    if r is True and probe(scl, sda, 0x55): print("   (also ACKs 0x55: likely a stuck-low/false positive)")
print(f"done in {time.time()-t:.0f}s, hits: {hits}")
