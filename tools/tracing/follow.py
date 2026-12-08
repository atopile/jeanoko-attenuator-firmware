# Flood-fill a single trace from a seed on a locally-thresholded copper map and report pins it reaches.
import cv2, numpy as np, sys
sys.path.insert(0, ".")
from pins import stm_pins, pe_pins
img = cv2.imread("out/board.png")
hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
G = cv2.GaussianBlur(img[..., 1], (5, 5), 0)
def cu_map(block=31, C=-2):
    cu = cv2.adaptiveThreshold(G, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, block, C) > 0
    light = (hsv[..., 1] < 110) & (hsv[..., 2] > 140)       # tinned pads / silk: allow (pads are conductive)
    dark = hsv[..., 2] < 70
    return (cu | light) & ~dark, light
def fill(seed, block=31, C=-2, erode=1):
    cu, light = cu_map(block, C)
    m = cu.astype(np.uint8)
    if erode: m = cv2.erode(m, np.ones((2 * erode + 1,) * 2, np.uint8))
    n, lab = cv2.connectedComponents(m, connectivity=4)
    l = lab[seed[1], seed[0]]
    return (lab == l) if l else np.zeros_like(m, bool)
def pins_hit(mask, r=6):
    hits = []
    for chip, P in (("STM", stm_pins()), ("PE", pe_pins())):
        for n, (name, (x, y), (dx, dy)) in P.items():
            # sample along the pin from 25px inside the toe to 6px outside
            ok = sum(mask[int(y + dy * t), int(x + dx * t)] for t in range(-25, 7) if 0 <= int(y + dy * t) < mask.shape[0])
            if ok >= 4: hits.append(f"{chip} {name}")
    return hits
if __name__ == "__main__":
    for arg in sys.argv[1:]:
        x, y = map(int, arg.split(","))
        m = fill((x, y)); ys, xs = np.nonzero(m)
        print(f"seed {x},{y}: area {m.sum()}, bbox x{xs.min()}-{xs.max()} y{ys.min()}-{ys.max()}  pins: {pins_hit(m)}")
