# 1) save/restore across a reset, 2) VNA sweep of every attenuation step driven over serial.
import os, sys, time, json, numpy as np, serial
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gpio import OCD
from vna import s21_db
s = serial.Serial(os.environ.get("PORT", "/dev/ttyUSB0"), 115200, timeout=0.5)
def q(cmd):
    s.reset_input_buffer(); s.write((cmd + "\r\n").encode())
    t = time.time(); buf = b""
    while time.time() - t < 1 and not buf.endswith(b"\n"): buf += s.read(1)
    return buf.decode(errors="replace").strip()
time.sleep(0.3)
print("*IDN? ->", q("*IDN?"), flush=True)
print("ATT 7.5 ->", q("ATT 7.5"), flush=True); time.sleep(2.0)            # > 1.5 s so it is saved
o = OCD(); o.cmd("reset run"); time.sleep(1.0)
s.reset_input_buffer(); print("after reset: ATT? ->", q("ATT?"), flush=True)
def meas():
    return s21_db(), None
q("ATT 0"); ref, nref = meas()
rows = []
for c in range(128):
    db = c / 4; r = q(f"ATT {db}")
    a, n = meas()
    rows.append((db, ref - a, r))
    if c % 8 == 0 or c == 127: print(f"set {db:6.2f}  measured {ref - a:6.2f}  reply {r!r}", flush=True)
err = [m - d for d, m, _ in rows]; bad = [r for r in rows if not r[2].startswith("OK")]
steps = np.diff([m for _, m, _ in rows])
print(f"max |error| {max(map(abs, err)):.2f} dB at {rows[int(np.argmax(np.abs(err)))][0]} dB; worst step {steps.min():.3f}..{steps.max():.3f} dB; monotonic: {bool((steps > 0).all())}; bad replies: {len(bad)}")
json.dump(rows, open("sweep.json", "w"))
q("ATT 0")
