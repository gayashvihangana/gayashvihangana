"""Turns a photo into the "+" portrait used in the header. Needs Pillow.

  curl -L https://avatars.githubusercontent.com/gayashvihangana -o avatar.jpg
  python3 scripts/portrait.py avatar.jpg

Run it again only when the profile photo changes, then run build.py.
"""
import sys
from collections import defaultdict
from pathlib import Path

from PIL import Image, ImageFilter

N, STEP = 84, 4.6                       # marks per side, spacing
CROP = (0.17, 0.13, 0.83, 0.79)         # head and shoulders, as fractions of the photo

im = Image.open(sys.argv[1]).convert("RGB")
W, H = im.size
im = im.crop((int(CROP[0] * W), int(CROP[1] * H), int(CROP[2] * W), int(CROP[3] * H)))
im = im.resize((N, N), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.2, 120, 0))
px = im.load()

# Flood the plain wall from the top corners so it can be dimmed.
wall, todo = set(), [(0, 0), (N - 1, 0)]
while todo:
    c = todo.pop()
    if c in wall or not (0 <= c[0] < N and 0 <= c[1] < N) or sum(px[c]) < 440:
        continue
    wall.add(c)
    todo += [(c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)]

marks = defaultdict(list)
r = N / 2
for y in range(N):
    for x in range(N):
        if (x + .5 - r) ** 2 + (y + .5 - r) ** 2 > r * r:
            continue
        if (x, y) in wall:
            col = (24, 34, 68)
        else:       # lift the shadows so dark hair and suit read on navy
            col = tuple(min(255, int(lo + (255 - lo) * (v / 255) ** .55 // 20 * 20)) for v, lo in zip(px[x, y], (30, 44, 88)))
        marks["#%02x%02x%02x" % col].append((x, y))

out = []
for col, cells in marks.items():
    d = "".join(f"M{x * STEP:.1f} {y * STEP + 1.9:.1f}h3.8m-1.9-1.9v3.8" for x, y in cells)
    out.append(f'<path d="{d}" stroke="{col}"/>')
Path(__file__).with_name("portrait.svg.txt").write_text(f'<g stroke-width="1.5" fill="none">{"".join(out)}</g>')
print(len(marks), "colours")
