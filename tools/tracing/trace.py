import cv2, numpy as np, sys, collections
sys.path.insert(0, ".")
from seg import regions
from pins import stm_pins, pe_pins
img = cv2.imread("out/board.png"); valid = cv2.imread("out/board_valid.png", 0)
lab, stats, s = regions(img, valid, min_area=150)
def touch(toe, d, near=4, far=40, half=6):
    (x, y), (dx, dy) = toe, d
    cnt = collections.Counter()
    for t in range(near, far):
        for o in range(-half, half + 1):
            px, py = int(round(x + dx * t - dy * o)), int(round(y + dy * t + dx * o))
            if 0 <= py < lab.shape[0] and 0 <= px < lab.shape[1] and lab[py, px]: cnt[int(lab[py, px])] += 1
    return cnt
area = stats[:, cv2.CC_STAT_AREA]
rows = []
for chip, pins in (("STM", stm_pins()), ("PE", pe_pins())):
    for n, (name, toe, d) in pins.items():
        c = touch(toe, d)
        best = [(r, k) for r, k in c.most_common(2) if k >= 25]
        rows.append((chip, name, best))
by_region = collections.defaultdict(list)
for chip, name, best in rows:
    for r, k in best: by_region[r].append(f"{chip} {name}({k})")
for r in sorted(by_region, key=lambda r: -area[r]):
    print(f"region {r:3d} area {area[r]:7d}: " + ", ".join(by_region[r]))
