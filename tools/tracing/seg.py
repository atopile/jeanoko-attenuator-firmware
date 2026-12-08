# Copper segmentation for green-solder-mask boards photographed through mask.
import cv2, numpy as np
def segment(img, valid, bh_kernel=21, bh_thresh=14):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    Hh, S, V = [hsv[..., i].astype(np.int16) for i in range(3)]
    g = cv2.GaussianBlur(img[..., 1], (3, 3), 0)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (bh_kernel, bh_kernel))
    bh = cv2.morphologyEx(g, cv2.MORPH_BLACKHAT, k).astype(np.int16)   # thin dark lines
    green = (Hh > 35) & (Hh < 90) & (S > 90)
    gap = green & (bh > bh_thresh)
    dark = V < 70                                  # chip bodies, holes, shadows
    light = (S < 90) & (V > 150)                   # silkscreen + tinned metal
    cond = green & ~gap & (valid > 0)
    return dict(cond=cond, gap=gap, dark=dark, light=light, bh=bh)

def regions(img, valid, close_gap=2, min_area=300, **kw):
    s = segment(img, valid, **kw)
    barrier = s["gap"] | s["dark"] | s["light"] | (valid == 0)
    if close_gap:
        barrier = cv2.dilate(barrier.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*close_gap+1,)*2)) > 0
    cond = s["cond"] & ~barrier
    n, lab, stats, _ = cv2.connectedComponentsWithStats(cond.astype(np.uint8), connectivity=4)
    keep = stats[:, cv2.CC_STAT_AREA] >= min_area; keep[0] = False
    lab[~keep[lab]] = 0
    return lab, stats, s

def colorize(img, lab, alpha=0.65, seed=1):
    rng = np.random.default_rng(seed)
    pal = rng.integers(40, 255, (lab.max() + 1, 3)).astype(np.uint8); pal[0] = 0
    out = img.copy(); m = lab > 0
    out[m] = (img[m] * (1 - alpha) + pal[lab[m]] * alpha).astype(np.uint8)
    return out
