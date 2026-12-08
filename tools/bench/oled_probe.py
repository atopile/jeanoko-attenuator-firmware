# Find the OLED's SPI pins by lighting the panel and watching the bench camera.
# Find the OLED's SPI clock / data / reset pins by lighting the panel and watching a camera.
import os, sys, time, itertools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gpio import OCD, setup, set_mode, BASE
from camera import snap_gray, mean_in
import cv2
CAND = [0, 2, 3, 4, 5, 6, 7]                         # PA pins (PA1 = button ADC, left alone)
o = OCD(); setup(o)
A = BASE["A"]
def put(i, v): o.wr(A + 0x10, (1 << i) if v else (1 << (i + 16)))
for i in CAND: put(i, 0); set_mode(o, "A", i, 0x2)
BOX = tuple(int(v) for v in os.environ.get("OLED_BOX", "215,440,330,465").split(","))  # OLED glass in the camera frame (y0,y1,x0,x1)
def snap(): return snap_gray()
def lum(img): return mean_in(BOX, img)
def spi(sck, mosi, data):
    for byte in data:
        for b in range(7, -1, -1):
            put(mosi, (byte >> b) & 1); put(sck, 1); put(sck, 0)
INIT = [0xAE, 0xD5, 0x80, 0xA8, 0x3F, 0xD3, 0x00, 0x40, 0x8D, 0x14, 0x20, 0x00, 0xA1, 0xC8, 0xDA, 0x12, 0x81, 0xFF, 0xD9, 0xF1, 0xDB, 0x40, 0xA4, 0xA6, 0xAF, 0xA5]
for i in CAND: put(i, 0)
time.sleep(0.5)
base = lum(snap()); print(f"baseline (all low, RES held low) OLED luminance {base:.1f}", flush=True)
def trial(sck, mosi, res):
    for i in CAND: put(i, 0)                          # CS, DC (and everything else) low
    put(res, 0); time.sleep(0.01); put(res, 1); time.sleep(0.01)
    spi(sck, mosi, INIT); time.sleep(0.4)
    l = lum(snap()); return l
order = [(5, 7)] + [p for p in itertools.permutations(CAND, 2) if p != (5, 7)]
for sck, mosi in order:
    for res in [r for r in CAND if r not in (sck, mosi)]:
        l = trial(sck, mosi, res)
        hit = l > base + 40
        print(f"SCK=PA{sck} MOSI=PA{mosi} RES=PA{res}: luminance {l:6.1f}{'  <-- LIT' if hit else ''}", flush=True)
        if hit:
            cv2.imwrite("oled_lit.jpg", snap()); print("HIT", flush=True); sys.exit(0)
        for i in CAND: put(i, 0)
        time.sleep(0.3)
print("no hit")
