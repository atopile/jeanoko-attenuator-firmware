# Write PE43703 words over SI=PB11 / CLK=PB12 / LE=PB13 from OpenOCD and measure the result.
import os
import sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gpio import OCD, setup, set_mode, BASE
from vna import s21_db
SI, CLK, LE = 11, 12, 13
o = OCD(); setup(o)
def put(i, v): o.wr(BASE["B"] + 0x10, (1 << i) if v else (1 << (i + 16)))
for i in (SI, CLK, LE): put(i, 0); set_mode(o, "B", i, 0x2)
def send(word):
    for k in range(16): put(SI, (word >> k) & 1); put(CLK, 1); put(CLK, 0)
    put(SI, 0); put(LE, 1); put(LE, 0)
s21 = s21_db
z = s21(); print(f"start: {z:.2f}", flush=True)
for addr in range(8):
    send(64 | addr << 8); a = s21()
    print(f"addr {addr}: set 16 dB -> att {z - a:6.2f}", flush=True)
    if abs(z - a - 16) < 2:
        for db in (0, 12.25, 31.75, 0.25, 0):
            send(round(db * 4) | addr << 8); print(f"   set {db:6.2f} -> att {z - s21():6.2f}", flush=True)
        break
