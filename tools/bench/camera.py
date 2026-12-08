"""Grab a frame of the bench camera that looks at the OLED. Set CAMERA_URL to any URL returning a JPEG snapshot."""
import os
import urllib.request

import cv2
import numpy as np

URL = os.environ.get("CAMERA_URL", "http://127.0.0.1:8080/snap.jpg")


def snap_gray():
    b = urllib.request.urlopen(URL, timeout=10).read()
    return cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_GRAYSCALE)


def mean_in(box, img=None):
    """box = (y0, y1, x0, x1) around the OLED glass in the camera frame."""
    img = snap_gray() if img is None else img
    y0, y1, x0, x1 = box
    return float(img[y0:y1, x0:x1].mean())
