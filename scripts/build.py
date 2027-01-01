"""Draws the profile images in assets/.

  python3 scripts/build.py path/to/snake-dark.svg

The daily grid is read from the snake SVG, the totals from the two stats
services. Nothing is written unless every source answers, so a bad day
leaves the previous images in place.
"""
import base64
import json
import math
import re
import sys
import time
import urllib.request
from datetime import date
from pathlib import Path

USER = "gayashvihangana"
STATS = f"https://github-readme-stats-pi-two-89.vercel.app/api?username={USER}&include_all_commits=true&count_private=true&show=reviews"
LANGS = f"https://github-readme-stats-pi-two-89.vercel.app/api/top-langs/?username={USER}&layout=compact&langs_count=20"
STREAK = f"https://github-readme-streak-stats.herokuapp.com/?user={USER}&type=json"

ROOT = Path(__file__).resolve().parent.parent
FONTS = Path(__file__).resolve().parent / "fonts"

BG, LINE, INK, MUTED, BLUE, GOLD = "#080D1C", "#1E2A4A", "#F0F3F6", "#93A0C0", "#5C78FF", "#FFB627"
LEVELS = ["#141D36", "#2A3C96", "#3F58DB", "#7388F5", "#C3CDFF"]     # contribution level 0-4


# ---------- data ----------

def get(url):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=40) as r:
                return r.read().decode()
        except OSError:
            if attempt == 3:
                raise
            time.sleep(10 * (attempt + 1))


def read_grid(svg):
    """[(week, weekday, level 0-4)] in date order."""
    level = {c: int(n) for c, n in re.findall(r"\.c\.(c\w+)\{fill:var\(--c(\d)\)", svg)}
    cells = re.findall(r'<rect class="c(?: (c\w+))?" x="(\d+)" y="(\d+)"', svg)
    grid = sorted((int(x) // 16, int(y) // 16, level[c] if c else 0) for c, x, y in cells)
    if len(grid) < 300:
        raise ValueError(f"only {len(grid)} days in the contribution grid")
    return grid


def read_data(snake):
    streak = json.loads(get(STREAK))
    card = get(STATS)
    counts = [re.search(p + r"\s*: (\d+)", card) for p in
              ("Total Commits", "Total PRs", "Total PRs Reviewed", "Total Issues", r"Contributed to \(last year\)")]
    langs = re.findall(r"class=['\"]lang-name['\"]>\s*([^<]+?) ([\d.]+)%", get(LANGS))
    if not all(counts) or not langs:
        raise ValueError("stats card did not contain the expected numbers")
    return dict(
        grid=read_grid(Path(snake).read_text()),
        total=streak["totalContributions"],
        since=date.fromisoformat(streak["firstContribution"]).year,
        current=streak["currentStreak"]["length"],
        longest=streak["longestStreak"]["length"],
        **dict(zip(("commits", "prs", "reviews", "issues", "repos"), (int(c[1]) for c in counts))),
        langs=[(n, float(p)) for n, p in langs[:5]],
    )


# ---------- drawing ----------

def text(x, y, s, size, fill, face="b", anchor="start", extra=""):
    s = s.replace("&", "&amp;").replace("<", "&lt;")
    return f'<text class="{face}" x="{x:g}" y="{y:g}" font-size="{size}" fill="{fill}" text-anchor="{anchor}"{extra}>{s}</text>'


def svg(w, h, label, body, css=""):
    faces = "".join(
        f'@font-face{{font-family:{fam};src:url(data:font/woff2;base64,{base64.b64encode((FONTS / f).read_bytes()).decode()})}}'
        for fam, f in (("D", "jetbrains-mono-bold.woff2"), ("B", "jetbrains-mono-regular.woff2")))
    css = faces + ".d{font-family:D,ui-monospace,Menlo,Consolas,monospace;font-weight:700}.b{font-family:B,ui-monospace,Menlo,Consolas,monospace}" + css
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">'
            f"<style>{css}</style>{body}</svg>\n")


def rect(x, y, w, h, r=0, fill="none", stroke="none", sw=1.5):
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r:g}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


def shade(c, k):
    """Mix a colour towards the card, or towards brown for gold."""
    dark = "#7A4300" if c == GOLD else "#0A1130"
    return "#" + "".join(f"{round(int(c[i:i + 2], 16) * k + int(dark[i:i + 2], 16) * (1 - k)):02X}" for i in (1, 3, 5))


def skyline(grid, ox, oy, streak, wx=15.6, dx=9.5, sy=5.6, g=0.86):
    """Isometric contribution calendar, climbing left to right.

    Height and shade both show the day's level. The current streak is gold.
    """
    first = grid[0][0]
    lit = set()
    for w, d, lv in reversed(grid if grid[-1][2] else grid[:-1]):      # today may still be empty
        if not lv or len(lit) >= streak:
            break
        lit.add((w, d))

    def poly(points, fill):
        return f'<polygon points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in points)}" fill="{fill}"/>'

    out = []
    for w, d, lv in sorted(grid, key=lambda c: c[1] - c[0]):
        k = w - first
        x, y = ox + k * wx + d * dx, oy + (d - k) * sy
        left, back = (x, y), (x + wx * g, y - sy * g)
        front, right = (x + dx * g, y + sy * g), (x + (wx + dx) * g, y)
        up = (0, 10, 22, 36, 52)[lv]
        col = GOLD if (w, d) in lit else LEVELS[lv]
        lift = lambda q: (q[0], q[1] - up)
        if up:
            out.append(poly([lift(left), lift(front), front, left], shade(col, .35)))
            out.append(poly([lift(front), lift(right), right, front], shade(col, .6)))
        out.append(poly([lift(left), lift(back), lift(right), lift(front)], col))
    return "".join(out)


def card(w, h):
    """Dark panel with a faint grid."""
    lines = "".join(f"M{x} 0V{h}" for x in range(40, w, 40)) + "".join(f"M0 {y}H{w}" for y in range(40, h, 40))
    return (rect(.75, .75, w - 1.5, h - 1.5, 18, BG, LINE)
            + f'<path d="{lines}" stroke="#5C78FF" stroke-opacity=".07"/>')


STARS = [(826, 173), (855, 211), (808, 252), (957, 335), (1030, 399), (1034, 118), (871, 301)]


# Block capitals for the name: 11 rows above the baseline, 3 below.
BLOCK = {
    "G": "..####.. .######. ##....## ##...... ##...... ##..#### ##..#### ##....## ##....## .######. ..####..",
    "V": "##....## ##....## ##....## ##....## .##..##. .##..##. .##..##. .##..##. ..####.. ..####.. ..####..",
    "a": ". . . .#####. .###### .....## .###### ####### ##...## ####### .######",
    "g": ". . . .###### ####### ##...## ##...## ##...## ####### .###### .....## .....## ######. #####..",
    "h": "##..... ##..... ##..... ######. ####### ##...## ##...## ##...## ##...## ##...## ##...##",
    "i": "## ## . ## ## ## ## ## ## ## ##",
    "n": ". . . ######. ####### ##...## ##...## ##...## ##...## ##...## ##...##",
    "s": ". . . .###### ####### ##..... ######. .###### .....## ####### ######.",
    "y": ". . . ##...## ##...## ##...## ##...## ##...## ####### .###### .....## .....## ######. #####..",
}


def block_text(x, y, s, px):
    """Chunky white letters perforated with a fine mesh."""
    solid, holes, m = [], [], px / 2
    for ch in s:
        rows = BLOCK[ch].split()
        for r, row in enumerate(rows):
            for c, on in enumerate(row):
                if on == "#":
                    px0, py0 = x + c * px, y + r * px
                    solid.append(f"M{px0:.2f} {py0:.2f}h{px + .05:.2f}v{px + .05:.2f}h-{px + .05:.2f}z")
                    holes += [f"M{px0 + i * m + m * .3:.2f} {py0 + j * m + m * .3:.2f}h{m * .45:.2f}v{m * .45:.2f}h-{m * .45:.2f}z"
                              for i in (0, 1) for j in (0, 1)]
        x += (max(map(len, rows)) + 1.5) * px
    return f'<path d="{"".join(solid)}" fill="#fff"/><path d="{"".join(holes)}" fill="{BG}"/>'


def pixel_text(x, y, s, px, fill):
    """Thin terminal lettering, one square per pixel. y is the baseline."""
    glyphs = json.loads((FONTS / "pixel.json").read_text())
    d = "".join(f"M{x + (n * 9 + c) * px:.2f} {y + (r - 15) * px:.2f}h{px * .92:.2f}v{px * .92:.2f}h-{px * .92:.2f}z"
                for n, ch in enumerate(s) for r, row in enumerate(glyphs[ch]) for c, on in enumerate(row) if on == "#")
    return f'<path d="{d}" fill="{fill}"/>'


def hero():
    """The night-desk artwork (scripts/scene.webp) with live text beside it."""
    w, h, k, ox = 1000, 656, 1000 / 1720, 408
    art = base64.b64encode((FONTS.parent / "scene.webp").read_bytes()).decode()
    stars = "".join(f'<rect class="s" style="animation-delay:{i * .7:.1f}s" x="{x - 4}" y="{y - 4}" width="8" height="8" fill="{INK}"/>'
                    for i, (x, y) in enumerate(STARS))
    body = [f'<clipPath id="c">{rect(1.5, 1.5, w - 3, h - 3, 17, "#fff")}</clipPath>', rect(.75, .75, w - 1.5, h - 1.5, 18, BG, LINE),
            f'<g clip-path="url(#c)"><g transform="scale({k:.5f}) translate({ox} 0)">'
            f'<image width="1312" height="1199" href="data:image/webp;base64,{art}"/>{stars}</g></g>',
            block_text(44, 44, "Gayash", 5.3), block_text(44, 130, "Vihangana", 5.3),
            pixel_text(44, 250, "Full-stack developer", 1.9, "#8CA0FF"),
            f'<rect class="k" x="392" y="230" width="12" height="22" fill="#8CA0FF"/>',
            pixel_text(44, 288, "Computer Science, UCSC", 1.9, INK), pixel_text(44, 326, "Colombo, Sri Lanka", 1.9, INK)]
    css = ("@keyframes k{50%{opacity:0}}@keyframes s{50%{opacity:.1}}.k{animation:k 1.1s step-end infinite}.s{animation:s 4.5s ease-in-out infinite}"
           "@media(prefers-reduced-motion:reduce){.k,.s{animation:none}}")
    return svg(w, h, "Gayash Vihangana, full-stack developer, working at a desk by a window at night", "".join(body), css)


def radar(d, cx, cy, r):
    """Five counts on a log scale, so 7 issues and 1,500 commits both show."""
    axes = [("Commits", d["commits"]), ("PRs", d["prs"]), ("Issues", d["issues"]), ("Repos", d["repos"]), ("Reviews", d["reviews"])]
    top = math.log(max(v for _, v in axes) + 1)
    at = lambda i, k: (cx + r * k * math.sin(i * math.tau / 5), cy - r * k * math.cos(i * math.tau / 5))
    ring = lambda ks: " ".join("%.1f,%.1f" % at(i, k) for i, k in enumerate(ks))
    out = [f'<polygon points="{ring([k] * 5)}" fill="none" stroke="#33436F" stroke-width="1.3"/>' for k in (.25, .5, .75, 1)]
    out += ['<path d="M%s %sL%.1f %.1f" stroke="#33436F" stroke-width="1.3"/>' % (cx, cy, *at(i, 1)) for i in range(5)]
    ks = [math.log(v + 1) / top for _, v in axes]
    out.append(f'<polygon points="{ring(ks)}" fill="{BLUE}" fill-opacity=".28" stroke="{BLUE}" stroke-width="2.5" stroke-linejoin="round"/>')
    out += ['<circle cx="%.1f" cy="%.1f" r="4.5" fill="%s"/>' % (*at(i, k), INK) for i, k in enumerate(ks)]
    for i, (label, v) in enumerate(axes):
        x, y = at(i, 1)
        x, y, anchor = [(x, y - 42, "middle"), (x + 16, y - 4, "start"), (x + 14, y + 14, "start"), (x - 14, y + 14, "end"), (x - 16, y - 4, "end")][i]
        out += [text(x, y, label, 20, MUTED, anchor=anchor), text(x, y + 24, f"{v:,}", 22, INK, "d", anchor)]
    return "".join(out)


def stats(d):
    w, h = 1000, 400
    body = [card(w, h), radar(d, 270, 222, 128), text(574, 82, "Most used languages", 23, INK, "d")]
    peak = d["langs"][0][1]
    for i, (name, pct) in enumerate(d["langs"]):
        y = 128 + i * 46
        body += [text(574, y, name, 20, MUTED), text(956, y, f"{pct:.0f}%", 20, INK, "d", "end"),
                 rect(574, y + 9, 382, 9, 4, "#1A2442"), rect(574, y + 9, max(5, 382 * pct / peak), 9, 4, BLUE)]
    alt = (f"{d['commits']:,} commits, {d['prs']} pull requests, {d['reviews']} reviews, {d['issues']} issues, contributed to {d['repos']} repositories in the last year. "
           "Most used languages: " + ", ".join(f"{n} {p:.0f}%" for n, p in d["langs"]))
    return svg(w, h, alt, "".join(body))


def contributions(d):
    w, h = 1000, 440
    body = [card(w, h), skyline(d["grid"], 44, 368, d["current"]),
            text(44, 82, f"{d['total']:,}", 52, INK, "d"), text(44, 112, f"contributions since {d['since']}", 21, MUTED),
            text(956, 350, f"{d['current']} day streak", 27, GOLD, "d", "end"), text(956, 380, f"longest: {d['longest']} days", 21, MUTED, anchor="end"),
            text(956, 408, "past year, day by day", 21, MUTED, anchor="end")]
    return svg(w, h, f"{d['total']:,} contributions since {d['since']}. Current streak {d['current']} days, longest {d['longest']} days.", "".join(body))


def main():
    d = read_data(sys.argv[1])
    files = {"hero.svg": hero(), "stats.svg": stats(d), "contributions.svg": contributions(d)}
    (ROOT / "assets").mkdir(exist_ok=True)
    for name, body in files.items():
        (ROOT / "assets" / name).write_text(body)
    print({k: v for k, v in d.items() if k != "grid"})


if __name__ == "__main__":
    main()
