"""Measure text in a master design render region -> suggested CSS font-size.

Usage:
    python measure-text.py <master-render> <x0> <y0> <x1> <y1>
                           [--design-width W] [--thresh 200] [--dark]
                           [--cap 0.72] [--full 0.95]

- Region is master px. Use a tight crop around ONE line of text.
- Isolates bright pixels (or dark with --dark), prints the text bbox,
  design-px height/center, mean color, and font-size candidates.
- --cap / --full: cap-height and ascender+descender ratios for the project
  font (defaults suit most grotesks). Calibrate against one known size and
  record the ratio in the project's .claude/place-asset.md.
"""

import sys

import numpy as np
from PIL import Image


def opt(flag, default, cast=float):
    return cast(sys.argv[sys.argv.index(flag) + 1]) if flag in sys.argv else default


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    master_render, x0, y0, x1, y1 = args[0], *map(int, args[1:5])
    design_w = opt('--design-width', 1920.0)
    thresh = opt('--thresh', 200, int)
    cap = opt('--cap', 0.72)
    full = opt('--full', 0.95)
    dark = '--dark' in sys.argv

    im = Image.open(master_render)
    K = design_w / im.width
    a = np.array(im)[y0:y1, x0:x1].astype(int)

    if dark:
        m = (a[:, :, 0] < thresh) & (a[:, :, 1] < thresh) & (a[:, :, 2] < thresh)
    else:
        # white-ish text: green+blue high works even over warm/red fills
        m = (a[:, :, 1] > thresh) & (a[:, :, 2] > thresh)

    if not m.any():
        sys.exit('no text pixels matched -- adjust --thresh or use --dark')

    ys, xs = np.nonzero(m)
    h = ys.max() - ys.min() + 1
    w = xs.max() - xs.min() + 1
    rgb = [round(a[:, :, c][m].mean(), 1) for c in range(3)]

    print(f'K = {K:.4f} (design {design_w:.0f} / master {im.width})')
    print(f'text bbox (master): x {x0 + xs.min()}-{x0 + xs.max()}  y {y0 + ys.min()}-{y0 + ys.max()}  ({w}x{h})')
    print(f'text bbox (design): x {(x0 + xs.min()) * K:.1f}-{(x0 + xs.max()) * K:.1f}  '
          f'y {(y0 + ys.min()) * K:.1f}-{(y0 + ys.max()) * K:.1f}')
    print(f'center (design):    x {(x0 + (xs.min() + xs.max()) / 2) * K:.1f}  '
          f'y {(y0 + (ys.min() + ys.max()) / 2) * K:.1f}')
    print(f'text color (mean RGB): {rgb}')
    dh = h * K
    print(f'height: {h} master px = {dh:.1f} design px')
    print('font-size candidates (design px):')
    print(f'  caps / caps+lowercase, no descenders : {dh / cap:.0f}')
    print(f'  line includes descenders             : {dh / full:.0f}')


if __name__ == '__main__':
    main()
