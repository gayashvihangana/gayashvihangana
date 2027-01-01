"""Draws the profile images in assets/.

  python3 scripts/build.py path/to/snake-dark.svg
  python3 scripts/build.py projects                 (project cards only, offline)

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


# Which sides of its cell each box-drawing character reaches.
BOX = {"║": "ud", "═": "lr", "╗": "ld", "╔": "rd", "╝": "lu", "╚": "ru"}


def banner(x, y, rows, cw=5, ch=10):
    """Draws ASCII banner text: white blocks with a blue line shadow.

    Everything sits on whole units and the header is drawn at GitHub's own
    width, so edges land on whole pixels.
    """
    blocks, lines = [], []
    box = lambda px, py, w, h: f"M{px} {py}h{w}v{h}h-{w}z"
    for r, row in enumerate(rows):
        py = y + r * ch
        for run in re.finditer("█+", row):
            blocks.append(box(x + run.start() * cw, py, len(run[0]) * cw, ch))
        for c, char in enumerate(row):
            px, sides = x + c * cw, BOX.get(char, "")
            lines += [box(*{"u": (px + 1, py, 2, 6), "d": (px + 1, py + 4, 2, 6),
                            "l": (px, py + 4, 3, 2), "r": (px + 1, py + 4, 4, 2)}[side]) for side in sides]
    return (f'<g shape-rendering="crispEdges"><path d="{"".join(lines)}" fill="{BLUE}"/>'
            f'<path d="{"".join(blocks)}" fill="#fff"/></g>')


def hero():
    """The night-desk artwork (scripts/scene.webp) with live text beside it."""
    w, h, k, ox = 846, 532, .47, 506
    art = base64.b64encode((FONTS.parent / "scene.webp").read_bytes()).decode()
    name = (FONTS.parent / "name.txt").read_text().splitlines()
    stars = "".join(f'<rect class="s" style="animation-delay:{i * .7:.1f}s" x="{x - 4}" y="{y - 4}" width="8" height="8" fill="{INK}"/>'
                    for i, (x, y) in enumerate(STARS))
    body = [f'<clipPath id="c">{rect(1.5, 1.5, w - 3, h - 3, 17, "#fff")}</clipPath>', rect(.75, .75, w - 1.5, h - 1.5, 18, BG, LINE),
            f'<g clip-path="url(#c)"><g transform="scale({k:.5f}) translate({ox} 0)">'
            f'<image width="1312" height="1199" href="data:image/webp;base64,{art}"/>{stars}</g></g>',
            banner(32, 32, name[:6]), banner(32, 98, name[6:]),
            text(32, 194, "Full-stack developer", 21, BLUE, "d"),
            f'<rect class="k" x="290" y="177" width="11" height="21" fill="{BLUE}"/>',
            text(32, 228, "Computer Science, UCSC", 22, INK, "p"), text(32, 256, "Colombo, Sri Lanka", 22, INK, "p")]
    pixel = base64.b64encode((FONTS / "departure-mono.woff2").read_bytes()).decode()
    css = (f"@font-face{{font-family:P;src:url(data:font/woff2;base64,{pixel})}}.p{{font-family:P,ui-monospace,monospace}}"
           "@keyframes k{50%{opacity:0}}@keyframes s{50%{opacity:.1}}.k{animation:k 1.1s step-end infinite}.s{animation:s 4.5s ease-in-out infinite}"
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


# ---------- projects ----------

# file, name, kind, two lines of text, icons, link label (None when the code is private), glow
PROJECTS = [
    ("fixy", "Fixy", "Home-services marketplace, team project",
     "Customers book verified cleaners, plumbers and electricians.",
     "I own the wallet and payments, built on an append-only ledger.",
     ("nestjs", "typescript", "postgresql", "prisma"), None, "#E0457B"),
    ("swifttrack", "SwiftTrack", "Logistics middleware",
     "One order updates billing, route planning and the warehouse.",
     "Load tested at 40 orders a second on one laptop, no errors.",
     ("java", "spring", "rabbitmq", "react", "docker"), None, "#FF7A2F"),
    ("mobilux", "Mobilux", "Repair shop management platform",
     "Customers book repairs online, track them and get invoices.",
     "Built from my own repair business. Shows real profit per job.",
     ("nextjs", "typescript", "postgresql", "prisma"), "Live demo", "#5C78FF"),
    ("agritech", "AgriTech", "Farm-to-market platform, team project",
     "Sri Lankan farmers sell their produce directly to buyers.",
     "I built listings, offers and orders, and set up monitoring.",
     ("spring", "react", "typescript", "postgresql", "prometheus"), "View code", "#37B46B"),
    ("spudger", "Spudger", "Phone diagnostics app for Windows",
     "Reads battery, storage and hardware details over USB.",
     "Works with Android and iPhone, and prints repair reports.",
     ("python", "electron", "react", "typescript", "sqlite"), "Download", "#1FB5C9"),
]


def project(n, name, kind, line1, line2, icons, link, glow):
    w, h = 846, 186
    body = [f'<defs><clipPath id="c">{rect(1.5, 1.5, w - 3, h - 3, 17, "#fff")}</clipPath>'
            f'<radialGradient id="g" cx="1" cy="0" r="1"><stop stop-color="{glow}" stop-opacity=".38"/>'
            f'<stop offset=".62" stop-color="{glow}" stop-opacity="0"/></radialGradient></defs>',
            card(w, h), f'<g clip-path="url(#c)">{rect(0, 0, w, h, 0, "url(#g)")}{rect(0, 0, 7, h, 0, glow)}</g>',
            text(34, 54, f"{n:02}", 33, glow, "p"), text(86, 54, name, 33, INK, "p"),
            text(34, 88, kind, 19, MUTED), text(34, 130, line1, 20, INK), text(34, 158, line2, 20, INK)]
    for i, icon in enumerate(reversed(icons)):      # icon files carry their own gap: 256 of 354 units is icon
        src = base64.b64encode((ROOT / "assets/icons" / f"{icon}.svg").read_bytes()).decode()
        body.append(f'<image x="{w - 30 - 40 - i * 52}" y="24" width="55.3" height="55.3" href="data:image/svg+xml;base64,{src}"/>')
    if link:
        body.append(text(w - 50, 94, link, 19, INK, "d", "end")
                    + f'<path d="M{w - 42} 93l10-10m-8 0h8v8" fill="none" stroke="{INK}" stroke-width="2.2"/>')
    pixel = base64.b64encode((FONTS / "departure-mono.woff2").read_bytes()).decode()
    css = f"@font-face{{font-family:P;src:url(data:font/woff2;base64,{pixel})}}.p{{font-family:P,ui-monospace,monospace}}"
    return svg(w, h, f"{name}. {kind}. {line1} {line2}", "".join(body), css)


def write_projects():
    out = ROOT / "assets" / "projects"
    out.mkdir(parents=True, exist_ok=True)
    for n, (file, *rest) in enumerate(PROJECTS, 1):
        (out / f"{file}.svg").write_text(project(n, *rest))


def main():
    write_projects()
    if sys.argv[1] == "projects":
        return
    d = read_data(sys.argv[1])
    files = {"hero.svg": hero(), "stats.svg": stats(d), "contributions.svg": contributions(d)}
    (ROOT / "assets").mkdir(exist_ok=True)
    for name, body in files.items():
        (ROOT / "assets" / name).write_text(body)
    print({k: v for k, v in d.items() if k != "grid"})


if __name__ == "__main__":
    main()
