"""Template-match a design export onto a master design render.

Usage:
    python match.py <asset.png> <master-render> [x0 y0 x1 y1]
                    [--design-width W] [--scales LO HI STEP]

- <master-render>: full-page render of the design screen (any resolution).
- Search region (master px) is optional but strongly recommended.
- --design-width: the app's design canvas width (default 1920). The
  conversion factor K = design-width / master-width.
- Prints best scale + master/design xywh.
"""

import sys

import cv2
import numpy as np


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    asset_path, master_render = args[0], args[1]
    region = tuple(map(int, args[2:6])) if len(args) >= 6 else None

    design_w = 1920.0
    if '--design-width' in sys.argv:
        design_w = float(sys.argv[sys.argv.index('--design-width') + 1])

    scales = np.arange(0.10, 1.05, 0.01)
    if '--scales' in sys.argv:
        i = sys.argv.index('--scales')
        lo, hi, step = map(float, sys.argv[i + 1 : i + 4])
        scales = np.arange(lo, hi + step / 2, step)

    master = cv2.imread(master_render)
    if master is None:
        sys.exit(f'master render not found: {master_render}')
    t = cv2.imread(asset_path, cv2.IMREAD_UNCHANGED)
    if t is None:
        sys.exit(f'asset not found: {asset_path}')
    if t.shape[2] == 3:  # no alpha -> match everything
        t = np.dstack([t, np.full(t.shape[:2], 255, np.uint8)])

    K = design_w / master.shape[1]
    x0, y0, x1, y1 = region or (0, 0, master.shape[1], master.shape[0])
    sub = master[y0:y1, x0:x1].astype(np.float32)
    th, tw = t.shape[:2]

    best = None
    for s in scales:
        w, h = int(tw * s), int(th * s)
        if w < 8 or h < 8 or w > sub.shape[1] or h > sub.shape[0]:
            continue
        tt = cv2.resize(t, (w, h), interpolation=cv2.INTER_AREA)
        alpha = tt[:, :, 3].astype(np.float32) / 255.0
        if alpha.sum() < 16:
            continue
        mask = cv2.merge([alpha, alpha, alpha])
        res = cv2.matchTemplate(sub, tt[:, :, :3].astype(np.float32), cv2.TM_SQDIFF, mask=mask)
        res = res / alpha.sum()  # normalize so scales are comparable
        mn, _, loc, _ = cv2.minMaxLoc(res)
        if best is None or mn < best[0]:
            best = (mn, s, loc, w, h)

    if best is None:
        sys.exit('no valid scale fit inside the search region')
    mn, s, (lx, ly), w, h = best
    mx, my = x0 + lx, y0 + ly
    print(f'K = {K:.4f} (design {design_w:.0f} / master {master.shape[1]})')
    print(f'scale={s:.3f}  score={mn:.1f} (lower=better)')
    print(f'master xywh: {mx} {my} {w} {h}')
    print(f'design xywh: {mx * K:.1f} {my * K:.1f} {w * K:.1f} {h * K:.1f}')
    clean = [r for r in (0.25, 0.5, 1.0, 2.0) if abs(s - r) < 0.02]
    if clean:
        print(f'scale ~= {clean[0]} -> a clean export ratio, trustworthy')
    else:
        print('WARNING: unusual scale -- verify visually / tighten --scales around it')


if __name__ == '__main__':
    main()
