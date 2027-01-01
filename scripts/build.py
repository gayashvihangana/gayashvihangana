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

# The stack, drawn as the layers of a phone from the glass down.
LAYERS = [
    ("Display", "Frontend", ["React, Vite", "TypeScript, JavaScript"]),
    ("Logic board", "Backend", ["Java, Spring Boot", "Node.js, Express"]),
    ("Storage", "Databases", ["PostgreSQL, MongoDB"]),
    ("Battery", "Data and systems", ["Python, scikit-learn", "XGBoost, C"]),
    ("Back cover", "Tools", ["Git, GitHub, Linux", "Cloudflare"]),
]

COBALT, NAVY, GOLD, WHITE = "#2F4BE0", "#101A5C", "#FFB627", "#FFFFFF"
PALE = "#D5DCFF"

THEMES = {
    "light": dict(bg="#F6F8FA", border="#D1D9E0", ink="#14161C", muted="#59636E", track="#E1E6EC",
                  levels=["#E1E6EC", "#B4BFF7", "#7F90F0", "#4A63E6", "#2438B8"], bar="#2F4BE0", gold="#F0A000"),
    "dark": dict(bg="#161B22", border="#30363D", ink="#F0F3F6", muted="#9DA7B3", track="#262C35",
                 levels=["#262C35", "#2C3D99", "#3F58DB", "#7388F5", "#B3BFFF"], bar="#7388F5", gold="#FFB627"),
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


def svg(w, h, label, body, css=""):
    faces = "".join(
        f'@font-face{{font-family:{fam};src:url(data:font/woff2;base64,{base64.b64encode((FONTS / f).read_bytes()).decode()})}}'
        for fam, f in (("D", "archivo-display.woff2"), ("B", "archivo-body.woff2")))
    css = faces + ".d{font-family:D,system-ui,sans-serif;font-weight:700}.b{font-family:B,system-ui,sans-serif}" + css
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">'
            f"<style>{css}</style>{body}</svg>\n")


def rect(x, y, w, h, r=0, fill="none", stroke="none", sw=1.5):
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r:g}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


PW, PH = 136, 272          # phone size before projection
IX, IY = 0.86, 0.37        # isometric slopes


def part(i):
    """Artwork for layer i, lying flat in phone coordinates."""
    a = []
    if i == 0:      # display: glass showing a small web page
        a += [rect(0, 0, PW, PH, 20, NAVY, WHITE, 2), rect(7, 7, PW - 14, PH - 14, 14, "#1B2A8A"),
              rect(50, 13, 36, 8, 4, NAVY), rect(18, 36, 62, 11, 3, WHITE), rect(18, 55, 100, 5, 2, "#8FA0FF"),
              rect(18, 66, 80, 5, 2, "#8FA0FF"), rect(18, 84, 46, 18, 5, GOLD),
              rect(18, 120, 46, 58, 6, "#3D57EA"), rect(72, 120, 46, 58, 6, "#3D57EA"),
              rect(18, 187, 46, 58, 6, "#3D57EA"), rect(72, 187, 46, 58, 6, "#3D57EA")]
    elif i == 1:    # logic board: chips, traces, gold contacts
        a += [rect(4, 4, PW - 8, PH - 8, 12, "#1A2878", WHITE)]
        for y in (34, 46, 58):
            a.append(f'<path d="M84 {y}H112V{y + 120}" fill="none" stroke="#6F84F5" stroke-width="2"/>')
        a += [rect(20, 22, 64, 64, 5, NAVY, WHITE), rect(34, 36, 36, 36, 3, GOLD),
              rect(20, 104, 40, 50, 4, NAVY, WHITE), rect(70, 104, 30, 30, 4, NAVY, WHITE),
              rect(20, 172, 82, 30, 4, NAVY, WHITE)]
        a += [rect(20 + k * 12, 232, 7, 20, 1.5, GOLD) for k in range(8)]
    elif i == 2:    # storage: two memory packages
        a += [rect(14, 30, PW - 28, PH - 60, 10, "#1A2878", WHITE)]
        for y in (48, 142):
            a += [rect(32, y, 72, 78, 5, NAVY, WHITE)]
            a += [f'<circle cx="{44 + c * 12}" cy="{y + 15 + r * 12}" r="2.6" fill="{GOLD}"/>' for r in range(5) for c in range(5)]
    elif i == 3:    # battery
        a += [rect(18, 14, PW - 36, PH - 28, 8, PALE, WHITE), rect(18, 14, PW - 36, 24, 8, NAVY, WHITE),
              rect(42, 20, 14, 11, 2, GOLD), rect(80, 20, 14, 11, 2, GOLD),
              rect(34, 62, 68, 8, 2, COBALT), rect(34, 80, 48, 5, 2, "#8FA0FF"), rect(34, 92, 56, 5, 2, "#8FA0FF"),
              '<path d="M74 140 48 186h17l-5 40 28-50H70z" fill="%s"/>' % COBALT]
    else:           # back cover with cameras
        a += [rect(0, 0, PW, PH, 20, "#4962EC", WHITE, 2), rect(12, 12, 58, 58, 14, NAVY, WHITE)]
        a += [f'<circle cx="{x}" cy="{y}" r="10" fill="#1B2A8A" stroke="{GOLD}" stroke-width="2.5"/>' for x, y in ((29, 29), (53, 53))]
        a += ['<circle cx="53" cy="29" r="4" fill="#fff"/>']
    return "".join(a)


SIDES = [(0, 0, PW, PH, 20, 7), (4, 4, PW - 8, PH - 8, 12, 4), (14, 30, PW - 28, PH - 60, 10, 4),
         (18, 14, PW - 36, PH - 28, 8, 9), (0, 0, PW, PH, 20, 8)]


def phone(ox, oy, gap, label_x, size, scale=1.0):
    """Exploded phone, back layers first, with a leader to each label."""
    out, labels = [], []
    m = f"{IX * scale:g} {IY * scale:g} {-IX * scale:g} {IY * scale:g}"
    for i in reversed(range(len(LAYERS))):
        y0 = oy + i * gap
        x, y, w, h, r, thick = SIDES[i]
        edge = "".join(f'<g transform="matrix({m} 0 {t})">{rect(x, y, w, h, r, "#0B1244", "#0B1244", 2)}</g>' for t in range(thick, 0, -1))
        out.append(f'<g transform="translate({ox} {y0})"><g class="l" style="--y:{(2 - i) * (gap - 9)}px">'
                   f'{edge}<g transform="matrix({m} 0 0)">{part(i)}</g></g></g>')
    for i, (name, role, items) in enumerate(LAYERS):
        x, y, w, h, r, _ = SIDES[i]
        cx, cy = x + w - r * 0.3, y + r * 0.3         # corner nearest the labels
        px, py = ox + (cx - cy) * IX * scale, oy + i * gap + (cx + cy) * IY * scale
        labels.append(f'<path d="M{px:.1f} {py:.1f}H{label_x - 10}" stroke="{GOLD}" stroke-width="1.5"/>'
                      f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.5" fill="{GOLD}"/>')
        labels.append(text(label_x, py + size * 0.35, role, size + 1, WHITE, "d"))
        labels += [text(label_x, py + size * (1.65 + 1.25 * k), s, size, PALE) for k, s in enumerate(items)]
    return "".join(out) + f'<g class="t">{"".join(labels)}</g>'


HERO_CSS = ("@keyframes open{from{transform:translateY(var(--y))}}@keyframes show{from{opacity:0}}"
            ".l{animation:open 1.3s .5s cubic-bezier(.2,.8,.2,1) both}.t{animation:show .6s 1.5s both}"
            "@media(prefers-reduced-motion:reduce){.l,.t{animation:none}}")
HERO_ALT = ("Gayash Vihangana, full-stack developer. An exploded phone whose layers are the stack. "
            + " ".join(f"{role}: {', '.join(items)}." for _, role, items in LAYERS))


def mat(w, h, step):
    """Repair-mat background."""
    lines = "".join(f"M{x} 0V{h}" for x in range(step, w, step)) + "".join(f"M0 {y}H{w}" for y in range(step, h, step))
    return (f'<clipPath id="c">{rect(0, 0, w, h, 16, "#fff")}</clipPath>{rect(0, 0, w, h, 16, COBALT)}'
            f'<path clip-path="url(#c)" d="{lines}" stroke="#fff" stroke-opacity=".07"/>')


def hero_desktop():
    w, h = 1000, 540
    b = [mat(w, h, 40), text(44, 96, "Gayash", 53, WHITE, "d"), text(44, 151, "Vihangana", 53, WHITE, "d"),
         text(44, 198, "Full-stack developer", 21, WHITE),
         text(44, 440, "I repair phones.", 21, WHITE, "d"), text(44, 468, "I build software.", 21, WHITE, "d"),
         text(44, 500, "Computer Science, UCSC, Sri Lanka", 16, PALE),
         phone(640, 50, 78, 786, 16)]
    return svg(w, h, HERO_ALT, "".join(b), HERO_CSS)


def hero_mobile():
    w, h = 420, 760
    b = [mat(w, h, 35), text(26, 68, "Gayash", 46, WHITE, "d"), text(26, 116, "Vihangana", 46, WHITE, "d"),
         text(26, 152, "Full-stack developer", 20, WHITE),
         f'<g clip-path="url(#c)">{phone(112, 190, 92, 232, 16, 0.9)}</g>',
         text(26, 732, "I repair phones. I build software.", 18, WHITE, "d")]
    return svg(w, h, HERO_ALT, "".join(b), HERO_CSS)


def shade(c, k):
    return "#" + "".join(f"{int(int(c[i:i + 2], 16) * k):02X}" for i in (1, 3, 5))


def city(grid, ox, oy, t, streak, wx, dx, sy):
    """Isometric contribution calendar. Height and shade both show the level."""
    first = grid[0][0]
    lit = set()
    days = grid if grid[-1][2] else grid[:-1]      # today may still be empty
    for w, d, lv in reversed(days):
        if not lv or len(lit) >= streak:
            break
        lit.add((w, d))
    out = []
    g = 0.86
    for w, d, lv in sorted(grid, key=lambda c: (c[0] + c[1], c[0])):
        k = w - first
        x, y = ox + k * wx - d * dx, oy + (k + d) * sy
        top = [(x, y), (x + wx * g, y + sy * g), (x + (wx - dx) * g, y + 2 * sy * g), (x - dx * g, y + sy * g)]
        up = (0, 9, 18, 29, 42)[lv]
        col = t["gold"] if (w, d) in lit else t["levels"][lv]
        pts = lambda p: " ".join(f"{a:.1f},{b:.1f}" for a, b in p)
        raised = [(a, b - up) for a, b in top]
        if up:
            out.append(f'<polygon points="{pts([raised[3], raised[2], top[2], top[3]])}" fill="{shade(col, .62)}"/>')
            out.append(f'<polygon points="{pts([raised[2], raised[1], top[1], top[2]])}" fill="{shade(col, .8)}"/>')
        out.append(f'<polygon points="{pts(raised)}" fill="{col}"/>')
    return "".join(out)


def stat(x, y, value, label, t, mark=None):
    dot = rect(x, y + 13, 11, 11, 2, mark) if mark else ""
    number, _, unit = value.partition(" ")
    unit = f'<tspan dx="6" font-size="18">{unit}</tspan>' if unit else ""
    return text(x, y, number, 38, t["ink"], "d").replace("</text>", unit + "</text>") + dot + text(x + (17 if mark else 0), y + 24, label, 15.5, t["muted"])


def languages(x, y, w, d, t, row=27):
    out = [text(x, y, "Most used languages", 16, t["ink"], "d")]
    peak = d["langs"][0][1]
    for i, (name, pct) in enumerate(d["langs"]):
        yy = y + 29 + i * row
        full = w - 160
        out += [text(x, yy, name, 15.5, t["muted"]), rect(x + 92, yy - 10, full, 10, 3, t["track"]),
                rect(x + 92, yy - 10, max(4, full * pct / peak), 10, 3, t["bar"]),
                text(x + w, yy, f"{pct:.0f}%", 15.5, t["ink"], anchor="end")]
    return "".join(out)


def stats(d, t, spots):
    items = [(f"{d['total']:,}", f"contributions since {d['since']}", None), (f"{d['prs']:,}", "pull requests", None),
             (f"{d['current']} days", "current streak", t["gold"]), (f"{d['longest']} days", "longest streak", None)]
    return "".join(stat(x, y, v, l, t, m) for (x, y), (v, l, m) in zip(spots, items))


def activity_alt(d):
    return (f"{d['total']:,} contributions since {d['since']}, {d['prs']} pull requests, current streak {d['current']} days, "
            f"longest streak {d['longest']} days. Most used languages: " + ", ".join(f"{n} {p:.0f}%" for n, p in d["langs"]) + ".")


def activity_desktop(d, t):
    w, h = 1000, 470
    b = [rect(.75, .75, w - 1.5, h - 1.5, 16, t["bg"], t["border"]),
         city(d["grid"], 108, 70, t, d["current"], 15.4, 9.5, 5.6),
         stats(d, t, [(520, 66), (780, 66), (520, 142), (780, 142)]),
         languages(40, 292, 360, d, t)]
    return svg(w, h, activity_alt(d), "".join(b))


def activity_mobile(d, t):
    w, h = 420, 625
    last = d["grid"][-1][0]
    half = [c for c in d["grid"] if c[0] > last - 26]
    b = [rect(.75, .75, w - 1.5, h - 1.5, 16, t["bg"], t["border"]),
         stats(d, t, [(26, 62), (248, 62), (26, 144), (248, 144)]),
         city(half, 82, 222, t, d["current"], 11.9, 8.2, 5.8),
         languages(26, 462, 368, d, t)]
    return svg(w, h, activity_alt(d), "".join(b))


def main():
    d = read_data(sys.argv[1])
    files = {"hero.svg": hero_desktop(), "hero-mobile.svg": hero_mobile()}
    for name, t in THEMES.items():
        files[f"activity-{name}.svg"] = activity_desktop(d, t)
        files[f"activity-mobile-{name}.svg"] = activity_mobile(d, t)
    (ROOT / "assets").mkdir(exist_ok=True)
    for name, body in files.items():
        (ROOT / "assets" / name).write_text(body)
    print({k: v for k, v in d.items() if k != "grid"})


if __name__ == "__main__":
    main()
