"""Draws the profile images in assets/.

  python3 scripts/build.py path/to/snake-dark.svg

The daily grid is read from the snake SVG, the totals from the two stats
services. Nothing is written unless every source answers, so a bad day
leaves the previous images in place.
"""
import base64
import json
import re
import sys
import time
import urllib.request
from datetime import date
from pathlib import Path

USER = "gayashvihangana"
STATS = f"https://github-readme-stats-pi-two-89.vercel.app/api?username={USER}&include_all_commits=true&count_private=true"
LANGS = f"https://github-readme-stats-pi-two-89.vercel.app/api/top-langs/?username={USER}&layout=compact&langs_count=20"
STREAK = f"https://github-readme-streak-stats.herokuapp.com/?user={USER}&type=json"

ROOT = Path(__file__).resolve().parent.parent
FONTS = Path(__file__).resolve().parent / "fonts"

COBALT, GOLD, WHITE, PALE = "#2F4BE0", "#FFB627", "#FFFFFF", "#D5DCFF"
SKYLINE = ["#3C57E8", "#8698F5", "#B0BCFA", "#DCE2FF", "#FFFFFF"]     # contribution level 0-4

THEMES = {
    "light": dict(bg="#F6F8FA", border="#D1D9E0", ink="#14161C", muted="#59636E", track="#E1E6EC", bar="#2F4BE0", gold="#F0A000"),
    "dark": dict(bg="#161B22", border="#30363D", ink="#F0F3F6", muted="#9DA7B3", track="#262C35", bar="#7388F5", gold="#FFB627"),
}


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
    prs = re.search(r"Total PRs: (\d+)", get(STATS))
    langs = re.findall(r"class=['\"]lang-name['\"]>\s*([^<]+?) ([\d.]+)%", get(LANGS))
    if not prs or not langs:
        raise ValueError("stats card did not contain the expected numbers")
    return dict(
        grid=read_grid(Path(snake).read_text()),
        total=streak["totalContributions"],
        since=date.fromisoformat(streak["firstContribution"]).year,
        current=streak["currentStreak"]["length"],
        longest=streak["longestStreak"]["length"],
        prs=int(prs[1]),
        langs=[(n, float(p)) for n, p in langs[:5]],
    )


# ---------- drawing ----------

def text(x, y, s, size, fill, face="b", anchor="start", extra=""):
    s = s.replace("&", "&amp;").replace("<", "&lt;")
    return f'<text class="{face}" x="{x:g}" y="{y:g}" font-size="{size}" fill="{fill}" text-anchor="{anchor}"{extra}>{s}</text>'


def svg(w, h, label, body):
    faces = "".join(
        f'@font-face{{font-family:{fam};src:url(data:font/woff2;base64,{base64.b64encode((FONTS / f).read_bytes()).decode()})}}'
        for fam, f in (("D", "archivo-display.woff2"), ("B", "archivo-body.woff2")))
    css = faces + ".d{font-family:D,system-ui,sans-serif;font-weight:700}.b{font-family:B,system-ui,sans-serif}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">'
            f"<style>{css}</style>{body}</svg>\n")


def rect(x, y, w, h, r=0, fill="none", stroke="none", sw=1.5):
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r:g}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


def shade(c, k):
    """Mix a colour towards navy, or towards brown for gold."""
    dark = "#7A4300" if c == GOLD else "#16248F"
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
        col = GOLD if (w, d) in lit else SKYLINE[lv]
        lift = lambda q: (q[0], q[1] - up)
        if up:
            out.append(poly([lift(left), lift(front), front, left], shade(col, .25)))
            out.append(poly([lift(front), lift(right), right, front], shade(col, .6)))
        out.append(poly([lift(left), lift(back), lift(right), lift(front)], col))
    return "".join(out)


def hero(d):
    w, h = 1000, 480
    body = [rect(0, 0, w, h, 16, COBALT), skyline(d["grid"], 44, 398, d["current"]),
            text(44, 92, "Gayash", 62, WHITE, "d"), text(44, 154, "Vihangana", 62, WHITE, "d"),
            text(956, 384, "Full-stack developer", 30, WHITE, "d", "end"),
            text(956, 416, "Computer Science, UCSC, Sri Lanka", 23, PALE, anchor="end"),
            text(956, 446, "Skyline: my past year on GitHub", 23, PALE, anchor="end")]
    return svg(w, h, "Gayash Vihangana, full-stack developer. The skyline is my past year of GitHub contributions.", "".join(body))


def stat(x, y, value, label, t, mark=None):
    number, _, unit = value.partition(" ")
    unit = f'<tspan dx="6" font-size="20">{unit}</tspan>' if unit else ""
    dot = rect(x, y + 16, 13, 13, 2, mark) if mark else ""
    return (text(x, y, number, 44, t["ink"], "d").replace("</text>", unit + "</text>") + dot
            + text(x + (20 if mark else 0), y + 29, label, 19, t["muted"]))


def languages(x, y, w, d, t, row=35):
    peak, full, out = d["langs"][0][1], w - 176, []
    for i, (name, pct) in enumerate(d["langs"]):
        yy = y + i * row
        out += [text(x, yy, name, 19, t["muted"]), rect(x + 114, yy - 12, full, 12, 4, t["track"]),
                rect(x + 114, yy - 12, max(5, full * pct / peak), 12, 4, t["bar"]),
                text(x + w, yy, f"{pct:.0f}%", 19, t["ink"], anchor="end")]
    return "".join(out)


def activity(d, t):
    w, h = 1000, 236
    alt = (f"{d['total']:,} contributions since {d['since']}, {d['prs']} pull requests, current streak {d['current']} days, "
           f"longest streak {d['longest']} days. Most used languages: " + ", ".join(f"{n} {p:.0f}%" for n, p in d["langs"]) + ".")
    body = [rect(.75, .75, w - 1.5, h - 1.5, 16, t["bg"], t["border"]),
            stat(44, 76, f"{d['total']:,}", f"contributions since {d['since']}", t),
            stat(320, 76, f"{d['prs']:,}", "pull requests", t),
            stat(44, 170, f"{d['current']} days", "current streak", t, t["gold"]),
            stat(320, 170, f"{d['longest']} days", "longest streak", t),
            languages(536, 56, 420, d, t)]
    return svg(w, h, alt, "".join(body))


def main():
    d = read_data(sys.argv[1])
    files = {"hero.svg": hero(d)}
    for name, t in THEMES.items():
        files[f"activity-{name}.svg"] = activity(d, t)
    (ROOT / "assets").mkdir(exist_ok=True)
    for name, body in files.items():
        (ROOT / "assets" / name).write_text(body)
    print({k: v for k, v in d.items() if k != "grid"})


if __name__ == "__main__":
    main()
