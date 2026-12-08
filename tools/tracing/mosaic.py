# Multi-frame mosaic: pairwise SIFT + similarity RANSAC, max-spanning-tree, feathered composite.
import cv2, numpy as np, glob, sys, itertools, json
def osd_mask(img):
    h, w = img.shape[:2]; m = np.full((h, w), 255, np.uint8)
    m[:22] = 0; m[-22:] = 0; m[:60, :300] = 0; m[:60, -120:] = 0; m[700:800, 120:240] = 0
    return m
def run(files, out, rot180=False, edges=None):
    imgs = [cv2.imread(f) for f in files]
    sift = cv2.SIFT_create(15000, contrastThreshold=0.02)
    feats = [sift.detectAndCompute(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), osd_mask(im)) for im in imgs]
    bf = cv2.BFMatcher(); E = {}
    for i, j in (edges or itertools.combinations(range(len(imgs)), 2)):
        (ki, di), (kj, dj) = feats[i], feats[j]
        m = [a for a, b in bf.knnMatch(dj, di, k=2) if a.distance < 0.8 * b.distance]
        if len(m) < 12: continue
        src = np.float32([kj[a.queryIdx].pt for a in m]); dst = np.float32([ki[a.trainIdx].pt for a in m])
        A, inl = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=4, maxIters=20000, confidence=0.999)
        if A is None: continue
        n = int(inl.sum()); s = np.hypot(A[0, 0], A[1, 0])
        if n >= 20 and 0.9 < s < 1.1: E[(i, j)] = (n, A)            # A maps j -> i
        print(f"pair {i}-{j}: {len(m)} matches, {n} inliers, scale {s:.3f}")
    # max spanning tree from the best-connected node
    deg = {k: sum(v[0] for e, v in E.items() if k in e) for k in range(len(imgs))}
    root = max(deg, key=deg.get); T = {root: np.eye(3)}; frontier = True
    while frontier:
        frontier = False; best = None
        for (i, j), (n, A) in E.items():
            for a, b, M in ((i, j, A), (j, i, None)):
                if a in T and b not in T and (best is None or n > best[0]):
                    if M is None: M = cv2.invertAffineTransform(A)
                    best = (n, a, b, M)
        if best:
            n, a, b, M = best; M3 = np.vstack([M, [0, 0, 1]]); T[b] = T[a] @ M3; frontier = True
    used = sorted(T); print("placed frames:", used, "unplaced:", [k for k in range(len(imgs)) if k not in T])
    h, w = imgs[0].shape[:2]
    pts = np.vstack([cv2.transform(np.float32([[0,0],[w,0],[0,h],[w,h]]).reshape(-1,1,2), T[k][:2]).reshape(-1,2) for k in used])
    x0, y0 = pts.min(0); x1, y1 = pts.max(0); size = (int(x1 - x0) + 1, int(y1 - y0) + 1)
    off = np.array([[1, 0, -x0], [0, 1, -y0], [0, 0, 1]])
    acc = np.zeros((size[1], size[0], 3), np.float32); wsum = np.zeros((size[1], size[0]), np.float32)
    for k in used:
        M = (off @ T[k])[:2]
        wim = cv2.warpAffine(imgs[k], M, size).astype(np.float32)
        d = cv2.distanceTransform((osd_mask(imgs[k]) > 0).astype(np.uint8), cv2.DIST_L2, 5)
        wd = cv2.warpAffine(d, M, size) ** 2
        acc += wim * wd[..., None]; wsum += wd
    pano = (acc / np.maximum(wsum, 1e-6)[..., None]).astype(np.uint8)
    valid = (wsum > 0).astype(np.uint8) * 255
    if rot180: pano = cv2.rotate(pano, cv2.ROTATE_180); valid = cv2.rotate(valid, cv2.ROTATE_180)
    cv2.imwrite(out, pano); cv2.imwrite(out.replace(".png", "_valid.png"), valid)
    print(out, size)
if __name__ == "__main__":
    fs = sorted(glob.glob("photos/oled/*.jpg"))
    sel = [int(x) for x in sys.argv[2].split(",")]
    run([fs[i] for i in sel], sys.argv[1], rot180="--rot" in sys.argv, edges=[(k, k + 1) for k in range(len(sel) - 1)])
