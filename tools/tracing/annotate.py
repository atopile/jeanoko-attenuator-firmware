import cv2, numpy as np, sys
sys.path.insert(0, ".")
from follow import fill, img, pins_hit
from pins import stm_pins, pe_pins
valid = cv2.imread("out/board_valid.png", 0)
out = (img * 0.55).astype(np.uint8)             # dim the board so traces pop
pal = [(0,0,255),(0,140,255),(0,255,255),(0,255,0),(255,255,0),(255,0,255),(255,128,0),(128,0,255),(0,200,128),(200,200,255),(255,80,80),(80,255,180)]
nets = []; seen = np.zeros(img.shape[:2], bool)
def add(mask, label, color=None):
    color = color or pal[len(nets) % len(pal)]
    out[mask] = (0.25 * img[mask] + 0.75 * np.array(color)).astype(np.uint8)
    nets.append((label, color, mask))
# 1) automatic: seed just beyond every MCU pin toe
for n, (name, (x, y), (dx, dy)) in stm_pins().items():
    sx, sy = int(x + dx * 12), int(y + dy * 12)
    if seen[sy, sx]: continue
    m = fill((sx, sy)) & (valid > 0)
    if 400 < m.sum() < 40000:
        seen |= m; add(m, ", ".join(pins_hit(m)) or name)
# 2) PE43703 serial-bus continuations under the silkscreen, coloured to match their nets
known = {"SI": ((1190, 950), (0, 0, 255)), "CLK": ((1229, 950), (255, 0, 255)), "LE": ((1270, 950), (0, 255, 255)), "VDD": ((896, 1000), (0, 255, 0))}
tails = {"SI": [(1185, 1085)], "CLK": [(1225, 1085)], "LE": [(1265, 1085)]}
for k, (s, c) in known.items():
    m = fill(s) & (valid > 0)
    for t in tails.get(k, []):
        mt = fill(t) & (valid > 0)
        if mt.sum() < 20000: m |= mt
    add(m, k, c)
for label, color, m in nets:
    print(f"{label:60s} area {int(m.sum())}")
# labels
def tag(xy, text, color):
    cv2.putText(out, text, xy, cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 4); cv2.putText(out, text, xy, cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
tag((1080, 900), "SI = PB11", (80, 80, 255)); tag((1240, 870), "CLK = PB12", (255, 80, 255)); tag((1285, 990), "LE = PB13", (0, 255, 255))
tag((720, 1000), "3V3 -> PE VDD", (0, 255, 0))
for n, (name, (x, y), d) in pe_pins().items():
    if n in (2, 3, 4, 21, 22, 23, 24, 25):
        cv2.circle(out, (int(x), int(y)), 5, (255, 255, 255), -1)
cv2.imwrite("out/board_traced.png", out)
cv2.imwrite("out/board_traced_small.jpg", cv2.resize(out, None, fx=0.6, fy=0.6), [cv2.IMWRITE_JPEG_QUALITY, 88])
