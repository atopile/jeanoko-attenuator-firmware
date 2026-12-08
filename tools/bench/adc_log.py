import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gpio import OCD, setup, set_mode
o = OCD(); setup(o)
RCC_APB2ENR, ADC1 = 0x40021018, 0x40012400
o.wr(RCC_APB2ENR, o.rd(RCC_APB2ENR) | (1 << 9))        # ADC1 clock
set_mode(o, "A", 1, 0x0)                                 # PA1 analog
o.wr(ADC1 + 0x0C, 7 << 3)                                # SMPR2: ch1 239.5 cycles
o.wr(ADC1 + 0x34, 1)                                     # SQR3: first conversion = ch1
o.wr(ADC1 + 0x2C, 0)                                     # SQR1: 1 conversion
o.wr(ADC1 + 0x08, 1); time.sleep(0.01)                   # ADON
o.wr(ADC1 + 0x08, 1 | 4); time.sleep(0.02)               # calibrate
def read():
    o.wr(ADC1 + 0x08, 1)                                 # start conversion
    for _ in range(50):
        if o.rd(ADC1) & 2: break
    return o.rd(ADC1 + 0x4C) & 0xFFF
t0 = time.time(); last = None; seg = []
while time.time() - t0 < 60:
    v = read(); seg.append(v)
    b = round(v / 40)
    if last is None or abs(b - last) > 1:
        print(f"{time.time()-t0:5.1f}s  {v:4d}  ({v*3.3/4095:.2f} V)", flush=True); last = b
    time.sleep(0.05)
