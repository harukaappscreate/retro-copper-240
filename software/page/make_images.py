#!/usr/bin/env python3
"""Cuts the front of the board, lights off, out of KiCad's 3D picture for the page: make_images.py 3d_top_off.png ../../docs
Copyright (c) 2026 haruka_apps. MIT License."""
import sys, numpy as np, cv2
W, H = 187.325, 82.55
im = cv2.imread(sys.argv[1], cv2.IMREAD_UNCHANGED); a = im[:, :, 3] > 127; h, w = a.shape
row = a[int(h * .55):int(h * .7)]; x0 = np.median(row.argmax(1)); x1 = w - np.median(row[:, ::-1].argmax(1)); s = (x1 - x0) / W   # both edges, where nothing sticks out
col = a[:, int(w * .4):int(w * .6)]; y0 = h - np.median(col[::-1].argmax(0)) - H * s
k = 1800 / W; o = cv2.warpAffine(im, np.array([[k / s, 0, -x0 * k / s], [0, k / s, -y0 * k / s]]), (1800, round(H * k)), flags=cv2.INTER_AREA)
cv2.imwrite(sys.argv[2] + '/front.webp', o, [cv2.IMWRITE_WEBP_QUALITY, 90]); print('front.webp', o.shape, '%.3f px/mm in the picture, left %.1f, top %.1f' % (s, x0, y0))
