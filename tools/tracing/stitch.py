# Stitch the two microscope frames (raw = rotated 180°) into one board image.
import cv2, numpy as np, sys
g = cv2.imread("photos/micro_g.jpg"); h = cv2.imread("photos/micro_h.jpg")
H_, W_ = g.shape[:2]
def osd_mask(img):
    m = np.full(img.shape[:2], 255, np.uint8)
    m[:20] = 0; m[-20:] = 0                      # black bars
    m[:60, :300] = 0; m[:60, -120:] = 0          # timestamp, wifi
    m[720:790, 140:230] = 0                      # "x1.3"
    return m
sift = cv2.SIFT_create(8000)
kg, dg = sift.detectAndCompute(cv2.cvtColor(g, cv2.COLOR_BGR2GRAY), osd_mask(g))
kh, dh = sift.detectAndCompute(cv2.cvtColor(h, cv2.COLOR_BGR2GRAY), osd_mask(h))
m = cv2.BFMatcher().knnMatch(dh, dg, k=2)
good = [a for a, b in m if a.distance < 0.7 * b.distance]
src = np.float32([kh[a.queryIdx].pt for a in good]); dst = np.float32([kg[a.trainIdx].pt for a in good])
# both frames from the same fixed microscope: similarity transform is enough and robust
A, inl = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=3)
print(f"{len(good)} matches, {int(inl.sum())} inliers\n", A)
corners = cv2.transform(np.float32([[0,0],[W_,0],[0,H_],[W_,H_]]).reshape(-1,1,2), A).reshape(-1,2)
xmin = min(0, corners[:,0].min()); ymin = min(0, corners[:,1].min())
xmax = max(W_, corners[:,0].max()); ymax = max(H_, corners[:,1].max())
T = np.array([[1,0,-xmin],[0,1,-ymin]], np.float64)
size = (int(np.ceil(xmax - xmin)), int(np.ceil(ymax - ymin)))
A2 = A.copy(); A2[:, 2] += T[:, 2]
wh = cv2.warpAffine(h, A2, size); mh = cv2.warpAffine(osd_mask(h), A2, size, flags=cv2.INTER_NEAREST)
wg = cv2.warpAffine(g, T, size);  mg = cv2.warpAffine(osd_mask(g), T, size, flags=cv2.INTER_NEAREST)
# feathered blend in the overlap
dg_ = cv2.distanceTransform((mg > 0).astype(np.uint8), cv2.DIST_L2, 5)
dh_ = cv2.distanceTransform((mh > 0).astype(np.uint8), cv2.DIST_L2, 5)
w = (dg_ / np.maximum(dg_ + dh_, 1e-6))[..., None]
pano = (wg * w + wh * (1 - w)).astype(np.uint8)
pano = cv2.rotate(pano, cv2.ROTATE_180)          # undo microscope rotation
valid = cv2.rotate(((mg > 0) | (mh > 0)).astype(np.uint8) * 255, cv2.ROTATE_180)
cv2.imwrite("out/board.png", pano); cv2.imwrite("out/board_valid.png", valid)
# overlap residual check
ov = (mg > 0) & (mh > 0)
diff = np.abs(wg.astype(int) - wh.astype(int)).mean(axis=2)[ov]
print("pano size", size, "overlap px", int(ov.sum()), "mean abs diff in overlap", round(float(diff.mean()), 1))
