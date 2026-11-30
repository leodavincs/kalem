"""Unicode-safe OpenCV image I/O. cv2.imread/cv2.imwrite cannot open non-ASCII paths on Windows."""
import os
import cv2
import numpy as np


def imread(path, flags=cv2.IMREAD_COLOR):
    try:
        data = np.fromfile(os.fspath(path), dtype=np.uint8)
    except OSError:
        return None
    return cv2.imdecode(data, flags) if data.size else None


def imwrite(path, image, params=None):
    ok, data = cv2.imencode(os.path.splitext(os.fspath(path))[1], image, [] if params is None else params)
    if ok:
        data.tofile(os.fspath(path))
    return ok
