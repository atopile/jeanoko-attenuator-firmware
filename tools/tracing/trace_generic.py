# Generic trace renderer: adaptive-threshold copper map -> connected regions -> bold colours + IDs.
import cv2, numpy as np, sys
PAL = [(0,0,255),(0,140,255),(0,255,255),(0,255,0),(255,255,0),(255,0,255),(255,128,0),(128,0,255),(0,200,128),(180,180,255),(255,80,80),(80,255,180),(40,90,255),(200,255,0),(255,0,128),(0,128,255)]
def trace_regions(img, valid, block=61, C=-3, min_area=400, max_area=120000):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV); G = cv2.GaussianBlur(img[..., 1], (5, 5), 0)
    cu = cv2.adaptiveThreshold(G, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, block, C) > 0
    green = (hsv[..., 0] > 35) & (hsv[..., 0] < 90) & (hsv[..., 1] > 90)
    m = cv2.morphologyEx((cu & green & (valid > 0)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, st, cen = cv2.connectedComponentsWithStats(m, connectivity=4)
    ids = [i for i in range(1, n) if min_area <= st[i, 4] <= max_area]
    return lab, st, ids
def render(img, lab, st, ids, dim=0.45, thick=1):
    out = (img * dim).astype(np.uint8)
    for k, i in enumerate(ids):
        m = lab == i
        if thick: m = cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        out[m] = PAL[k % len(PAL)]
    for k, i in enumerate(ids):
        ys, xs = np.nonzero(lab == i); j = len(xs) // 2
        o = np.argsort(ys)[j]
        cv2.putText(out, str(i), (int(xs[o]) + 6, int(ys[o])), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 5)
        cv2.putText(out, str(i), (int(xs[o]) + 6, int(ys[o])), cv2.FONT_HERSHEY_SIMPLEX, 0.9, PAL[k % len(PAL)], 2)
    return out
if __name__ == "__main__":
    name = sys.argv[1]
    img = cv2.imread(f"out/{name}.png"); valid = cv2.imread(f"out/{name}_valid.png", 0)
    lab, st, ids = trace_regions(img, valid)
    for i in ids:
        x, y, w, h, a = st[i]; print(f"region {i}: bbox x{x}-{x+w} y{y}-{y+h} area {a}")
    out = render(img, lab, st, ids)
    cv2.imwrite(f"out/{name}_traced.png", out)
    f = 1100 / max(out.shape[:2]); cv2.imwrite(f"out/{name}_traced_small.jpg", cv2.resize(out, None, fx=f, fy=f))
    np.save(f"out/{name}_tlab.npy", lab)
