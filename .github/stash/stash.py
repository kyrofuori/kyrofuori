#!/usr/bin/env python3
"""Rebuilds every live part of the profile from the GitHub API: the banner (assets/header.svg),
the specimen strip, THE STASH (a wall of trail-cam feeds, one per public repo) and the footer.

Standard library only, so the GitHub Action needs no installs.
  python .github/stash/stash.py                     (uses config.json "user")
  STASH_USER=someone GITHUB_TOKEN=... python ...    (override user / raise the API limit)

Each feed shows the repo's relic (a pixel object grown from its name) as dithered
night-vision footage, timestamped with the repo's last push. Fresh repos record,
old ones play back like worn archive tape. Newest push first.
Layout: one full-width "prime sighting" (config.json "featured": ["repo"]) and 6 small cameras:
the 5 most recently pushed other repos, and a last slot that always shows NO SIGNAL.
Hide a repo with the topic `no-stash`, or list it in config.json "exclude" (names or patterns like "*-sketchbook").
"""
import datetime as dt
import fnmatch
import hashlib
import json
import math
import os
import random
import re
import sys
import textwrap
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from pixel import *  # noqa: E402,F403
from specimen import kyiv_time, mood_for, specimen  # noqa: E402
from footer import footer  # noqa: E402
from banner import header  # noqa: E402
from subjects import icon_cells, pick, tint  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CFG = json.loads((HERE / "config.json").read_text(encoding="utf-8"))
USER = os.environ.get("STASH_USER") or CFG["user"]
TOKEN = os.environ.get("GITHUB_TOKEN")
OUT = ROOT / "assets" / "stash"
README = ROOT / "README.md"
NOW = dt.datetime.now(dt.timezone.utc)

# same night-vision ramp as the banner portrait
DITHER = {1: "#2e1a6e", 2: "#7d52f0", 3: LAV}
B8 = [[0, 32, 8, 40, 2, 34, 10, 42], [48, 16, 56, 24, 50, 18, 58, 26], [12, 44, 4, 36, 14, 46, 6, 38],
      [60, 28, 52, 20, 62, 30, 54, 22], [3, 35, 11, 43, 1, 33, 9, 41], [51, 19, 59, 27, 49, 17, 57, 25],
      [15, 47, 7, 39, 13, 45, 5, 37], [63, 31, 55, 23, 61, 29, 53, 21]]


# ── GitHub API ────────────────────────────────────────────────────────────
def api(path, with_headers=False):
    req = urllib.request.Request("https://api.github.com" + path, headers={
        "Accept": "application/vnd.github+json", "User-Agent": "stash-builder"})
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body = json.loads(r.read() or b"null")
            return (body, r.headers) if with_headers else body
    except urllib.error.HTTPError as e:
        if e.code in (404, 409):  # 409 = empty repository
            return (None, {}) if with_headers else None
        raise


def when(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def hidden(r):
    pats = CFG.get("exclude", [])
    return (any(fnmatch.fnmatch(r["name"].lower(), p.lower()) for p in pats)
            or "no-stash" in (r.get("topics") or []))


def collect():
    repos = api(f"/users/{USER}/repos?per_page=100&type=owner&sort=pushed") or []
    keep = []
    for r in repos:
        if r["fork"] or r["archived"] or r["private"] or r["name"].lower() == USER.lower():
            continue
        if hidden(r):
            continue
        full = r["full_name"]
        first, h = api(f"/repos/{full}/commits?per_page=1", with_headers=True)
        m = re.search(r'[?&]page=(\d+)>; rel="last"', (h or {}).get("Link", "") or "")
        r["commits"] = int(m.group(1)) if m else len(first or [])
        dates = []
        for page in range(1, 4):
            data = api(f"/repos/{full}/commits?per_page=100&page={page}") or []
            dates += [when(c["commit"]["committer"]["date"]) for c in data]
            if len(data) < 100:
                break
        r["dates"] = dates
        r["langs"] = api(f"/repos/{full}/languages") or {}
        keep.append(r)
    return keep



# ── relic: a pixel artifact grown from the repo name ──────────────────────
KINDS = ["orb", "gem", "totem", "critter", "idol"]


def relic(name, kind=None):
    """A made-up artifact, generated from the repo name: recognisable as *something*, never as what."""
    h = int(hashlib.sha256(name.encode()).hexdigest(), 16)
    rnd = random.Random(h)
    kind = kind or KINDS[h % 5]
    N, half = 12, 6
    for _ in range(200):
        solid = set()
        for y in range(N):
            for x in range(half):
                cx = (half - 1 - x) / half
                cy = (y - (N - 1) / 2) / (N / 2)
                ay = abs(cy)
                if kind == "orb":
                    d = math.hypot(cx * 1.05, ay)
                elif kind == "gem":
                    d = cx * 1.05 + ay * 0.75 if cy < 0 else cx * 0.8 + ay * 1.2
                elif kind == "totem":
                    d = max(cx * 1.55, ay * 0.92)
                elif kind == "critter":
                    d = math.hypot(cx * 0.95, (cy + 0.1) * 1.08)
                else:  # idol: wide head, narrow waist, flared base
                    w = 0.95 if cy < -0.1 else (1.5 if cy < 0.5 else 1.05)
                    d = max(cx * w, ay * 0.9)
                if rnd.random() < 1.22 - d * 1.3:
                    solid.add((x, y))
        solid |= {(N - 1 - x, y) for x, y in solid}
        # keep the largest connected piece
        best = set()
        seen = set()
        for c in solid:
            if c in seen:
                continue
            comp, stack = set(), [c]
            while stack:
                p = stack.pop()
                if p in comp or p not in solid:
                    continue
                comp.add(p)
                stack += [(p[0] + 1, p[1]), (p[0] - 1, p[1]), (p[0], p[1] + 1), (p[0], p[1] - 1)]
            seen |= comp
            best = max(best, comp, key=len)
        ys = [y for _, y in best]
        xs = [x for x, _ in best]
        if 40 <= len(best) <= 104 and max(ys) - min(ys) >= 8 and max(xs) - min(xs) >= 6:
            solid = best
            break
    noise = {(x, y): rnd.random() for x in range(half) for y in range(N)}
    cells = {}
    for x, y in solid:
        mx = min(x, N - 1 - x)
        if (x, y - 1) not in solid:
            c = 3 if x < half else 2
        elif (x, y + 1) not in solid:
            c = 0
        elif (x - 1, y) not in solid and x < half:
            c = 2
        else:
            c = 2 if (y < N * 0.45 and noise[(mx, y)] < 0.55) else 1
        if noise[(mx, (y + 3) % N)] < 0.09:
            c = max(0, c - 1)
        cells[(x, y)] = c
    # glowing core / eyes
    if kind == "critter":
        for y in range(2, 8):
            for ex in (3, 4):
                pair = [(ex, y), (N - 1 - ex, y)]
                if all(p in solid and (p[0], p[1] + 1) in solid for p in pair):
                    for p in pair:
                        cells[p] = "E"
                    break
            else:
                continue
            break
    else:
        mid = sorted((y for x, y in solid if x == half - 1), key=lambda y: abs(y - N / 2))
        for y in mid[:2]:
            cells[(half - 1, y)] = cells[(half, y)] = "E"
    outline = set()
    for x, y in solid:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            p = (x + dx, y + dy)
            if p not in solid:
                outline.add(p)
    for p in outline:
        cells[p] = "O"
    return cells, kind



def collect_cached():
    """STASH_CACHE=file.json reuses one fetch across local test runs (not used by the Action)."""
    path = os.environ.get("STASH_CACHE")
    if path and Path(path).exists():
        repos = json.loads(Path(path).read_text(encoding="utf-8"))
        for r in repos:
            r["dates"] = [when(d) for d in r["dates"]]
        return [r for r in repos if not hidden(r)]
    repos = collect()
    if path:
        Path(path).write_text(json.dumps(repos, default=lambda d: d.isoformat()), encoding="utf-8")
    return repos



# ── feed state ────────────────────────────────────────────────────────────
def state(r):
    """Camera state from days since last push."""
    d = (NOW - when(r["pushed_at"])).days
    if d <= 14:
        return "LIVE", d
    if d <= 90:
        return "REC", d
    if d <= 365:
        return "IDLE", d
    return "ARCHIVE", d


def short(text, n):
    text = " ".join((text or "no field notes yet.").split())
    return text if len(text) <= n else text[: n - 1].rstrip(" ,.;:-") + "…"


# ── night-vision footage, dithered in pure python ─────────────────────────
def vnoise(rnd, cols, rows, cell):
    gw, gh = cols // cell + 3, rows // cell + 3
    g = [[rnd.random() for _ in range(gw)] for _ in range(gh)]

    def f(x, y):
        gx, gy = x / cell, y / cell
        x0, y0 = int(gx), int(gy)
        fx, fy = gx - x0, gy - y0
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        a, b, c, d = g[y0][x0], g[y0][x0 + 1], g[y0 + 1][x0], g[y0 + 1][x0 + 1]
        return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy
    return f


SCENES = ("trees", "fence", "wall", "brush")


def subject(r):
    if r.get("_icon"):
        return icon_cells(r["_icon"]), r["_icon"]
    return relic(r["name"], r.get("_kind"))


def footage(r, cols, rows, i=0, center=False):
    """Returns (dither levels grid, eye cells, subject origin, scale) for one feed.
    Every repo gets its own shot: subject, framing (wide/close, left/center/right) and backdrop."""
    rnd = random.Random(r["name"] + "cam")
    cells, _ = subject(r)
    tone = {"O": 0.03, 0: 0.36, 1: 0.52, 2: 0.70, 3: 0.88, "E": 0.98}
    # framing comes from the feed's slot so neighbours never share a shot
    scale = 3
    scene = SCENES[i % len(SCENES)]
    sw = 14 * scale
    ox = int(cols * (0.5 if center else (0.5, 0.28, 0.72)[(i + i // 3) % 3]) - sw / 2)
    oy = 45 - sw
    sx, sy = ox + sw / 2, oy + sw / 2
    n1, n2 = vnoise(rnd, cols, rows, 11), vnoise(rnd, cols, rows, 3)
    horizon = oy + sw - scale
    trunks = [(rnd.randrange(cols), rnd.randint(3, 6)) for _ in range(rnd.randint(3, 5))]
    posts = rnd.randrange(8, 14)
    st, _ = state(r)
    dim = {"LIVE": 1.0, "REC": 0.95, "IDLE": 0.8, "ARCHIVE": 0.62}[st]
    grid, eyes = [], set()
    for y in range(rows):
        row = []
        for x in range(cols):
            t = 0.07 + 0.13 * n1(x, y) + 0.04 * n2(x, y)            # foliage in the dark
            if y <= horizon:                                        # backdrop
                if scene == "trees":
                    t = 0.16 + 0.10 * n1(x, y)
                    if any(abs(x - tx) <= tw / 2 + n2(x, y) for tx, tw in trunks):
                        t = 0.03 + 0.05 * n2(x, y)
                elif scene == "fence":
                    if horizon - 16 <= y <= horizon - 14 or horizon - 8 <= y <= horizon - 6:
                        t += 0.22
                    elif y > horizon - 20 and x % posts < 2:
                        t += 0.18
                elif scene == "wall":
                    t = 0.20 + 0.06 * n2(x, y)
                    if y % 5 == 0 or (x + (y // 5 % 2) * 5) % 10 == 0:
                        t = 0.06
                else:
                    t += 0.10 * (n2(x, y) - 0.5)
            if y > horizon:                                         # ground plane
                t += 0.10 + 0.16 * (y - horizon) / (rows - horizon) * n2(x, y)
            t += 0.30 * math.exp(-(((x - sx) / (cols * 0.32)) ** 2 + ((y - sy) / (rows * 0.42)) ** 2) * 1.4)
            t -= 0.16 * math.exp(-(((x - sx) / (sw * 0.55)) ** 2 + ((y - horizon) / 2.5) ** 2))  # shadow
            c = cells.get(((x - ox) // scale - 1, (y - oy) // scale - 1)) if ox <= x < ox + sw and oy <= y < oy + sw else None
            if c is not None:
                t = tone[c]
                if c == "E":
                    eyes.add(((x - ox) // scale, (y - oy) // scale))
            vx, vy = (x - cols / 2) / (cols / 2), (y - rows / 2) / (rows / 2)
            t *= (1 - 0.5 * (vx * vx * 0.7 + vy * vy * 0.5)) * dim
            t += (rnd.random() - 0.5) * 0.07
            row.append(max(0, min(3, int(t * 3 + B8[y % 8][x % 8] / 64 + 1 / 128))))
        grid.append(row)
    if st == "ARCHIVE":                                             # tape damage: torn rows
        for _ in range(3):
            y0, h, sh = rnd.randrange(rows - 4), rnd.randint(1, 3), rnd.choice([-5, -3, 3, 4, 6])
            for y in range(y0, min(rows, y0 + h)):
                grid[y] = grid[y][-sh:] + grid[y][:-sh] if sh > 0 else grid[y][-sh:] + grid[y][:-sh]
    return grid, eyes, (ox, oy), scale


def level_paths(grid, palette=DITHER):
    out = []
    for level, color in palette.items():
        d = []
        for y, row in enumerate(grid):
            x = 0
            while x < len(row):
                if row[x] == level:
                    s = x
                    while x < len(row) and row[x] == level:
                        x += 1
                    d.append(f"M{s} {y}h{x - s}v1h{s - x}z")
                else:
                    x += 1
        out.append(f'<path d="{"".join(d)}" fill="{color}"/>')
    return "".join(out)


FEED_STYLE = """
.rec{animation:bl 1.4s steps(1) infinite} @keyframes bl{50%{opacity:0}}
.eye{animation:eye 6s steps(1) infinite} @keyframes eye{0%,46%,50%,100%{opacity:1}47%,49%{opacity:0}}
.sl{opacity:0;animation:sl var(--d,6s) steps(1) infinite}
@keyframes sl{0%,71%,100%{opacity:0;transform:translateX(0)}72%{opacity:1;transform:translateX(5px)}74%{opacity:1;transform:translateX(-4px)}76%{opacity:0}}
.sweep{animation:sw 7s linear infinite} @keyframes sw{from{transform:translateY(-90px)}to{transform:translateY(240px)}}
.track{animation:tr 4.5s linear infinite} @keyframes tr{from{transform:translateY(-30px)}to{transform:translateY(230px)}}
"""


def bracket(x, y, sx, sy, L=14):
    return f'<path d="M{x} {y + sy*L}V{y}H{x + sx*L}" stroke="{LAV}" stroke-opacity=".55" stroke-width="1.5"/>'


def ticker(text, x, y, w, px, speed=22, hold=1.8):
    """Title at full size. If it doesn't fit in w, it slides side to side: holds on the start,
    slides until the end is in view, holds, slides back. Returns (markup, defs, style)."""
    tw = ptext_width(text, px)
    if tw <= w:
        return ptext(text, x, y, px, TEXT), "", ""
    travel = tw - w
    move = travel / speed
    half = hold + move  # one direction; `alternate` plays it back
    pct = hold / 2 / half * 100  # half the hold at each end of a pass, so each end holds `hold` in total
    h = 7 * px + 4
    defs = (f'<clipPath id="tk"><rect x="{x}" y="{y - 2}" width="{w}" height="{h}"/></clipPath>')
    style = (f".tick{{animation:tick {half:.2f}s ease-in-out infinite alternate}}"
             f"@keyframes tick{{0%,{pct:.1f}%{{transform:translateX(0)}}"
             f"{100 - pct:.1f}%,100%{{transform:translateX(-{travel:.1f}px)}}}}")
    markup = f'<g clip-path="url(#tk)"><g class="tick">{ptext(text, x, y, px, TEXT)}</g></g>'
    return markup, defs, style


GRID_W, GRID_GAP = 976, 8  # three 320-wide tiles plus two gaps


def tile_w(per):
    return (GRID_W - (per - 1) * GRID_GAP) / per


def feed(r, idx, col=0, last_row=True, per=3):
    W, H, RX = tile_w(per), 210, 12
    cols, rows, scale = round(W / 3.2), 66, 3
    px = W / cols
    grid, eyes, (ox, oy), scale = footage(r, cols, rows, idx - 1)
    pal = tint(r)
    st, days = state(r)
    rnd = random.Random(r["name"])
    pushed = when(r["pushed_at"])
    name = r["name"].upper()
    title = ticker(name, 18, H - 74, W - 36, 2.2)
    lang = (r["language"] or "—").upper()
    meta = f"{lang}  ★{r['stargazers_count']}"
    band = rnd.randrange(8, rows - 20)
    if st in ("LIVE", "REC"):
        status = (f'<rect class="rec" x="{W - 62}" y="17" width="7" height="7" rx="3.5" fill="{PINK}"/>'
                  + ptext(st, W - 50, 17.5, 1.1, TEXT))
    elif st == "IDLE":
        status = ptext("IDLE", W - 16 - ptext_width("IDLE", 1.1), 17.5, 1.1, SOFT)
    else:
        status = ptext("ARCHIVE TAPE", W - 16 - ptext_width("ARCHIVE TAPE", 1.1), 17.5, 1.1, MUTED)
    eye_px = "".join(f'<rect x="{(ox + ex*scale)}" y="{(oy + ey*scale)}" width="{scale}" height="{scale}" fill="{pal[3]}"/>'
                     for ex, ey in eyes)
    track = ""  # no light bands rolling over the small feeds (the prime camera and NO SIGNAL keep theirs)
    defs = (SCANLINES + GLOW
            + f'<clipPath id="f"><rect width="{W}" height="{H}" rx="{RX}"/></clipPath>'
            + f'<clipPath id="band"><rect y="{band}" width="{cols}" height="5"/></clipPath>'
            + f'<linearGradient id="cap" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BG}" stop-opacity="0"/>'
            + f'<stop offset=".55" stop-color="{BG}" stop-opacity=".82"/><stop offset="1" stop-color="{BG}" stop-opacity=".96"/></linearGradient>'
            + f'<linearGradient id="sweepg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{LAV}" stop-opacity="0"/>'
            + f'<stop offset=".5" stop-color="{LAV}" stop-opacity=".08"/><stop offset="1" stop-color="{LAV}" stop-opacity="0"/></linearGradient>'
            + f'<g id="img">{level_paths(grid, pal)}</g>' + title[1])
    body = f"""
<g clip-path="url(#f)">
<rect width="{W}" height="{H}" fill="{BG}"/>
<g transform="scale({px:.4f})" shape-rendering="crispEdges">
  <use href="#img"/>
  <g class="sl" style="--d:{5 + rnd.random()*4:.1f}s;animation-delay:{-rnd.random()*6:.1f}s" clip-path="url(#band)">
    <rect y="{band}" width="{cols}" height="5" fill="{BG}"/><use href="#img"/></g>
  <g class="eye" filter="url(#glow)">{eye_px}</g>
</g>
{track}
<rect y="{H - 86}" width="{W}" height="86" fill="url(#cap)"/>
{bracket(10, 10, 1, 1)}{bracket(W - 10, 10, -1, 1)}{bracket(10, H - 10, 1, -1)}{bracket(W - 10, H - 10, -1, -1)}
{ptext(f"CAM {idx:02d}", 20, 17.5, 1.1, SOFT)}
{status}
{title[0]}
<text x="18" y="{H - 38}" font-family="{MONO}" font-size="11.5" fill="{SOFT}">{esc(short(r["description"], int(42 * W / 320)))}</text>
{ptext(kyiv_time(pushed).strftime("%d.%m.%Y %H:%M"), 18, H - 24, 1.05, MUTED)}
{ptext(meta, W - 18 - ptext_width(meta, 1.05), H - 24, 1.05, MUTED)}
<rect width="{W}" height="{H}" fill="url(#scan)"/>
</g>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="{RX - .75}" stroke="{LINE}" stroke-width="1.5"/>"""
    return tile(body, col, last_row, FEED_STYLE + title[2], defs, per)


def tile(body, col, last_row, style, defs, per=3, H=210):
    # a row of tiles fills exactly 100% of the README with an 8-unit gap between them: each image carries
    # its share of the gap on the inner side, so the outer edges line up with the full-width strips
    W, gap = tile_w(per), GRID_GAP
    wimg = GRID_W / per
    off = col * (W + gap - wimg)
    pad = 0 if last_row else 2
    return svg(round(wimg, 3), H + pad, f'<g transform="translate({off:.3f} 0)">{body}</g>', style, defs)


NOSIG_STYLE = """
.st{animation:st .36s steps(1) infinite} .st2{animation:st .36s steps(1) infinite reverse}
@keyframes st{0%{opacity:1}50%{opacity:0}}
.roll{animation:roll 3.2s linear infinite} @keyframes roll{from{transform:translateY(-40px)}to{transform:translateY(230px)}}
.ns{animation:ns 2.4s steps(1) infinite} @keyframes ns{0%,88%{opacity:1}89%,93%{opacity:.25}94%{opacity:1}}
"""


def no_signal(idx, col, per=3):
    """Empty slot on the last row: a dead camera, so the wall stays a full grid."""
    W, H, RX, rows = tile_w(per), 210, 12, 66
    cols = round(W / 3.2)
    px = W / cols
    layers = []
    for k in range(2):  # two frames of static, flickering against each other
        rnd = random.Random(f"static{idx}{k}")
        grid = [[max(0, min(3, int((0.16 + 0.30 * rnd.random()) * 3 + B8[y % 8][x % 8] / 64)))
                 for x in range(cols)] for y in range(rows)]
        layers.append(level_paths(grid, {1: "#1f1838", 2: "#3f3470", 3: "#7a6cb3"}))
    label = "NO SIGNAL"
    lw = ptext_width(label, 2.4)
    body = f"""
<g clip-path="url(#f)">
<rect width="{W}" height="{H}" fill="{BG}"/>
<g transform="scale({px:.4f})" shape-rendering="crispEdges" opacity=".75">
  <g class="st">{layers[0]}</g><g class="st2">{layers[1]}</g>
</g>
<rect class="roll" width="{W}" height="26" fill="{LAV}" opacity=".06"/>
<rect x="{(W - lw) / 2 - 14}" y="{H / 2 - 20}" width="{lw + 28}" height="36" fill="{BG}" opacity=".88"/>
<g class="ns">{ptext(label, (W - lw) / 2, H / 2 - 10, 2.4, SOFT)}</g>
{bracket(10, 10, 1, 1)}{bracket(W - 10, 10, -1, 1)}{bracket(10, H - 10, 1, -1)}{bracket(W - 10, H - 10, -1, -1)}
{ptext(f"CAM {idx:02d}", 20, 17.5, 1.1, MUTED)}
{ptext("OFFLINE", W - 16 - ptext_width("OFFLINE", 1.1), 17.5, 1.1, MUTED)}
{ptext("--.--.---- --:--", 18, H - 24, 1.05, MUTED)}
<rect width="{W}" height="{H}" fill="url(#scan)"/>
</g>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="{RX - .75}" stroke="{LINE}" stroke-width="1.5"/>"""
    defs = SCANLINES + f'<clipPath id="f"><rect width="{W}" height="{H}" rx="{RX}"/></clipPath>'
    return tile(body, col, True, NOSIG_STYLE, defs, per)


# ── wall header, same HUD language as the banner ──────────────────────────
CLOCK = [".XXXXX.", "X..X..X", "X..X..X", "X..XX.X", "X.....X", "X.....X", ".XXXXX."]


def clock_icon(x, y, px, color):
    """Small steady pixel clock next to the sync time."""
    d = "".join(f"M{x + c * px:.2f} {y + r * px:.2f}h{px}v{px}h-{px}z"
                for r, row in enumerate(CLOCK) for c, ch in enumerate(row) if ch == "X")
    return f'<path d="{d}" fill="{color}" shape-rendering="crispEdges"/>'


def wall_header(online, total):
    W, H = 1000, 70
    stripes = "".join(f'<path d="M{x} 0h18l-10 14h-18z" fill="{"#2b2540" if i % 2 else "#0f0d17"}"/>'
                      for i, x in enumerate(range(-36, 1100, 18)))
    style = (".tail{animation:tl 3s linear infinite} @keyframes tl{to{transform:translateX(-36px)}}"
             ".rec{animation:bl 1.4s steps(1) infinite} @keyframes bl{50%{opacity:0}}")
    sync = "LAST SYNC " + kyiv_time(NOW).strftime("%d.%m.%Y %H:%M") + " KYIV"
    sub = f"TRAIL CAM NETWORK · {online:02d} OF {total:02d} CAMS ONLINE"
    body = f"""
<clipPath id="c"><rect width="{W}" height="{H}" rx="16"/></clipPath>
<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="{BG}"/>
<g transform="translate(0 {H - 10})"><g class="tail">{stripes}</g></g>
<rect width="{W}" height="{H}" fill="url(#scan)"/></g>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="15.25" stroke="{LINE}" stroke-width="1.5"/>
{ptext("// THE STASH", 28, 22, 2.4, TEXT)}
{ptext(sub, 28 + ptext_width("// THE STASH", 2.4) + 20, 26, 1.3, MUTED)}
{clock_icon(W - 28 - ptext_width(sync, 1.2) - 18, 25.8, 1.4, LAV)}
{ptext(sync, W - 28 - ptext_width(sync, 1.2), 26.5, 1.2, SOFT)}"""
    return svg(W, H, body, style, SCANLINES)


# ── README splice ─────────────────────────────────────────────────────────
# ── prime sighting: the hero panel for featured repos (config.json "featured") ──
GENERIC_TOPICS = {"github-pages", "vanilla-javascript", "javascript", "python", "html", "css", "browser-app",
                  "canvas", "webapp", "frontend", "backend", "open-source", "hacktoberfest"}
PRIME_STYLE = FEED_STYLE + """
.cta{animation:cta 2.2s ease-in-out infinite} @keyframes cta{0%,100%{opacity:1}50%{opacity:.55}}
.cur{animation:bl 1.1s steps(1) infinite}
"""


def prime(r):
    """Full-width hero, drawn once and cut into two images: the left half (footage) links to the repo,
    the right half (details + TRY IT LIVE) links to the live demo. Returns (left_svg, right_svg)."""
    W, H, RX, HALF = 1000, 248, 12, 500
    cols, rows, px = 125, 62, 4
    grid, eyes, (ox, oy), scale = footage(r, cols, rows, 0)
    pal = tint(r)
    st, _ = state(r)
    rnd = random.Random(r["name"] + "prime")
    band = rnd.randrange(8, rows - 20)
    pushed = when(r["pushed_at"])
    demo = (r.get("homepage") or "").strip()
    eye_px = "".join(f'<rect x="{ox + ex*scale}" y="{oy + ey*scale}" width="{scale}" height="{scale}" fill="{pal[3]}"/>'
                     for ex, ey in eyes)
    status = (f'<rect class="rec" x="{HALF - 70}" y="19" width="7" height="7" rx="3.5" fill="{PINK}"/>'
              + ptext(st, HALF - 58, 19.5, 1.1, TEXT)) if st in ("LIVE", "REC") else \
        ptext(st if st == "IDLE" else "ARCHIVE TAPE", HALF - 22 - ptext_width(st if st == "IDLE" else "ARCHIVE TAPE", 1.1), 19.5, 1.1, SOFT)
    # right side
    X = HALF + 34
    name = r["name"].upper()
    title = ticker(name, X, 52, W - X - 34, 3.4)
    desc = textwrap.wrap(r.get("description") or "no field notes yet.", 58)[:3]
    tags = [t for t in (r.get("topics") or []) if t not in GENERIC_TOPICS][:4]
    facts = f'{(r["language"] or "—").upper()} · ★{r["stargazers_count"]} · LAST PUSH {kyiv_time(pushed).strftime("%d.%m.%Y")}'
    cta = "TRY IT LIVE" if demo else "VIEW SOURCE"
    cw = ptext_width(cta, 2) + 44
    by = H - 66
    host = re.sub(r"^https?://|/$", "", demo) if demo else f'github.com/{r["full_name"]}'
    lines = "".join(f'<text x="{X}" y="{98 + i*18}" font-family="{MONO}" font-size="13" fill="{SOFT}">{esc(l)}</text>'
                    for i, l in enumerate(desc))
    tag_y = 98 + len(desc) * 18 + 6
    right = f"""
{ptext("// PRIME SIGHTING", X, 26, 1.2, VIOLET)}
{title[0]}
{lines}
<text x="{X}" y="{tag_y}" font-family="{MONO}" font-size="11" fill="{MUTED}">{esc("  ".join("#" + t for t in tags))}</text>
<g class="cta">
  <rect x="{X}" y="{by}" width="{cw}" height="34" fill="{VIOLET}" fill-opacity=".14"/>
  {bracket(X, by, 1, 1, 8)}{bracket(X + cw, by, -1, 1, 8)}{bracket(X, by + 34, 1, -1, 8)}{bracket(X + cw, by + 34, -1, -1, 8)}
  <path d="M{X + 14} {by + 10}v14l11-7z" fill="{LAV}"/>
  {ptext(cta, X + 32, by + 10, 2, TEXT)}
</g>
<rect class="cur" x="{X + cw + 8}" y="{by + 10}" width="8" height="14" fill="{LAV}"/>
<text x="{X + cw + 26}" y="{by + 22}" font-family="{MONO}" font-size="11.5" fill="{MUTED}">{esc(host)}</text>
{ptext(facts, X, H - 24, 1.05, MUTED)}"""
    left = f"""
<g transform="scale({px})" shape-rendering="crispEdges">
  <use href="#img"/>
  <g class="sl" style="--d:7s;animation-delay:-2.3s" clip-path="url(#band)">
    <rect y="{band}" width="{cols}" height="5" fill="{BG}"/><use href="#img"/></g>
  <g class="eye" filter="url(#glow)">{eye_px}</g>
</g>
<rect class="sweep" width="{HALF}" height="90" fill="url(#sweepg)"/>
<rect x="{HALF - 170}" width="170" height="{H}" fill="url(#fadeR)"/>
<rect y="{H - 60}" width="{HALF}" height="60" fill="url(#cap)"/>
{ptext("CAM 00 · PRIME", 22, 19.5, 1.1, SOFT)}
{status}
{ptext("OPEN THE REPO →", 22, H - 24, 1.05, MUTED)}"""
    defs = (SCANLINES + GLOW
            + f'<clipPath id="f"><rect width="{W}" height="{H}" rx="{RX}"/></clipPath>'
            + f'<clipPath id="band"><rect y="{band}" width="{cols}" height="5"/></clipPath>'
            + f'<linearGradient id="cap" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BG}" stop-opacity="0"/>'
            + f'<stop offset="1" stop-color="{BG}" stop-opacity=".9"/></linearGradient>'
            + f'<linearGradient id="fadeR" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{BG}" stop-opacity="0"/>'
            + f'<stop offset="1" stop-color="{BG}"/></linearGradient>'
            + f'<linearGradient id="sweepg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{LAV}" stop-opacity="0"/>'
            + f'<stop offset=".5" stop-color="{LAV}" stop-opacity=".08"/><stop offset="1" stop-color="{LAV}" stop-opacity="0"/></linearGradient>'
            + f'<g id="img">{level_paths(grid, pal)}</g>' + title[1])

    def frame(inner):
        return f"""
<g clip-path="url(#f)">
<rect width="{W}" height="{H}" fill="{BG}"/>
{inner}
{bracket(10, 10, 1, 1)}{bracket(W - 10, 10, -1, 1)}{bracket(10, H - 10, 1, -1)}{bracket(W - 10, H - 10, -1, -1)}
<rect width="{W}" height="{H}" fill="url(#scan)"/>
</g>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="{RX - .75}" stroke="{LINE}" stroke-width="1.5"/>"""
    pad = 2
    l_svg = svg(HALF, H + pad, frame(left), PRIME_STYLE + title[2], defs)
    r_svg = svg(HALF, H + pad, f'<g transform="translate({-HALF} 0)">{frame(right)}</g>', PRIME_STYLE + title[2],
                defs.split('<g id="img">')[0] + title[1])
    return l_svg, r_svg, demo or r["html_url"]


# ── phone versions (served through <picture media="(max-width: 600px)"> in the README) ──
M_GAP, M_W = 4, 160  # phone tiles: 160 wide, 4 gap; three in a row


def wrap_name(name, width, px):
    """Split a repo name into lines at hyphens so each line fits `width` at pixel size px."""
    per = max(1, int((width + px) // (6 * px)))
    lines, cur = [], ""
    for part in re.findall(r"[^-]+-?", name.upper()):
        if cur and len(cur) + len(part) > per:
            lines.append(cur)
            cur = ""
        while len(part) > per:
            lines.append(part[:per])
            part = part[per:]
        cur += part
    if cur:
        lines.append(cur)
    return lines


def m_tile(body, col, style, defs, H):
    wimg = (3 * M_W + 2 * M_GAP) / 3
    off = col * (M_W + M_GAP - wimg)
    return svg(round(wimg, 3), H + 2, f'<g transform="translate({off:.3f} 0)">{body}</g>', style, defs)


def m_wall_header(online, total):
    W, H = 400, 84
    stripes = "".join(f'<path d="M{x} 0h18l-10 14h-18z" fill="{"#2b2540" if i % 2 else "#0f0d17"}"/>'
                      for i, x in enumerate(range(-36, 460, 18)))
    style = (".tail{animation:tl 3s linear infinite} @keyframes tl{to{transform:translateX(-36px)}}"
             ".rec{animation:bl 1.4s steps(1) infinite} @keyframes bl{50%{opacity:0}}")
    sync = "LAST SYNC " + kyiv_time(NOW).strftime("%d.%m.%Y %H:%M") + " KYIV"
    body = f"""
<clipPath id="c"><rect width="{W}" height="{H}" rx="14"/></clipPath>
<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="{BG}"/>
<g transform="translate(0 {H - 10})"><g class="tail">{stripes}</g></g>
<rect width="{W}" height="{H}" fill="url(#scan)"/></g>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="13.25" stroke="{LINE}" stroke-width="1.5"/>
{ptext("// THE STASH", 22, 16, 2.4, TEXT)}
{ptext(f"{online:02d} OF {total:02d} CAMS ONLINE", 22, 42, 1.2, MUTED)}
{clock_icon(22, 56.6, 1.2, LAV)}{ptext(sync, 38, 57, 1.1, SOFT)}"""
    return svg(W, H, body, style, SCANLINES)


def m_feed(r, idx, col):
    W, H, RX = M_W, 230, 10
    cols, rows = 50, 50
    px = W / cols
    grid, eyes, (ox, oy), scale = footage(r, cols, rows, idx - 1, center=True)
    pal = tint(r)
    st, _ = state(r)
    eye_px = "".join(f'<rect x="{ox + ex*scale}" y="{oy + ey*scale}" width="{scale}" height="{scale}" fill="{pal[3]}"/>'
                     for ex, ey in eyes)
    lines = wrap_name(r["name"], W - 20, 1.9)[:3]
    ny = 150 - 18 * max(0, len(lines) - 2)  # long names grow upward, clear of the language line
    name = "".join(ptext(l, 12, ny + i * 18, 1.9, TEXT) for i, l in enumerate(lines))
    dot = PINK if st in ("LIVE", "REC") else (SOFT if st == "IDLE" else MUTED)
    tag = {"LIVE": "LIVE", "REC": "REC", "IDLE": "IDLE"}.get(st, "ARCHIVE")
    lang = (r["language"] or "—").upper()
    defs = (SCANLINES + GLOW + f'<clipPath id="f"><rect width="{W}" height="{H}" rx="{RX}"/></clipPath>'
            + f'<linearGradient id="cap" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BG}" stop-opacity="0"/>'
            + f'<stop offset="1" stop-color="{BG}" stop-opacity=".95"/></linearGradient>')
    body = f"""
<g clip-path="url(#f)">
<rect width="{W}" height="{H}" fill="{BG}"/>
<g transform="scale({px:.4f})" shape-rendering="crispEdges">{level_paths(grid, pal)}<g class="eye" filter="url(#glow)">{eye_px}</g></g>
<rect y="96" width="{W}" height="64" fill="url(#cap)"/>
{bracket(8, 8, 1, 1, 10)}{bracket(W - 8, 8, -1, 1, 10)}{bracket(8, H - 8, 1, -1, 10)}{bracket(W - 8, H - 8, -1, -1, 10)}
<rect class="{"rec" if st in ("LIVE", "REC") else ""}" x="17" y="19" width="7" height="7" rx="3.5" fill="{dot}"/>
{ptext(tag, 29, 19.5, 1.1, SOFT)}
{name}
{ptext(lang, 17, H - 25, 1.1, MUTED)}
<rect width="{W}" height="{H}" fill="url(#scan)"/>
</g>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="{RX - .75}" stroke="{LINE}" stroke-width="1.5"/>"""
    return m_tile(body, col, FEED_STYLE, defs, H)


def m_no_signal(idx, col):
    W, H, RX, cols, rows = M_W, 230, 10, 50, 72
    px = W / cols
    layers = []
    for k in range(2):
        rnd = random.Random(f"static{idx}{k}")
        grid = [[max(0, min(3, int((0.16 + 0.30 * rnd.random()) * 3 + B8[y % 8][x % 8] / 64)))
                 for x in range(cols)] for y in range(rows)]
        layers.append(level_paths(grid, {1: "#1f1838", 2: "#3f3470", 3: "#7a6cb3"}))
    label = ["NO", "SIGNAL"]
    body = f"""
<g clip-path="url(#f)">
<rect width="{W}" height="{H}" fill="{BG}"/>
<g transform="scale({px:.4f})" shape-rendering="crispEdges" opacity=".75">
  <g class="st">{layers[0]}</g><g class="st2">{layers[1]}</g></g>
<rect class="roll" width="{W}" height="26" fill="{LAV}" opacity=".06"/>
<rect x="24" y="{H / 2 - 30}" width="{W - 48}" height="56" fill="{BG}" opacity=".88"/>
<g class="ns">{"".join(ptext(l, (W - ptext_width(l, 2)) / 2, H / 2 - 20 + i * 22, 2, SOFT) for i, l in enumerate(label))}</g>
{bracket(8, 8, 1, 1, 10)}{bracket(W - 8, 8, -1, 1, 10)}{bracket(8, H - 8, 1, -1, 10)}{bracket(W - 8, H - 8, -1, -1, 10)}
{ptext("OFFLINE", 17, 19.5, 1.1, MUTED)}
<rect width="{W}" height="{H}" fill="url(#scan)"/>
</g>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="{RX - .75}" stroke="{LINE}" stroke-width="1.5"/>"""
    defs = SCANLINES + f'<clipPath id="f"><rect width="{W}" height="{H}" rx="{RX}"/></clipPath>'
    return m_tile(body, col, NOSIG_STYLE, defs, H)


def m_prime(r):
    """Phone hero: same idea as prime(), 400x320, cut into two 200-wide halves."""
    W, H, RX, HALF = 400, 320, 12, 200
    cols, rows, px = 50, 80, 4
    grid, eyes, (ox, oy), scale = footage(r, cols, rows, 0, center=True)
    pal = tint(r)
    st, _ = state(r)
    demo = (r.get("homepage") or "").strip()
    eye_px = "".join(f'<rect x="{ox + ex*scale}" y="{oy + ey*scale}" width="{scale}" height="{scale}" fill="{pal[3]}"/>'
                     for ex, ey in eyes)
    X = HALF + 14
    names = wrap_name(r["name"], W - X - 12, 2.0)[:3]
    title = "".join(ptext(l, X, 46 + i * 20, 2.0, TEXT) for i, l in enumerate(names))
    dy = 46 + len(names) * 20 + 14
    desc = textwrap.wrap(r.get("description") or "no field notes yet.", 26)[:6]
    lines = "".join(f'<text x="{X}" y="{dy + i * 15}" font-family="{MONO}" font-size="10.5" fill="{SOFT}">{esc(l)}</text>'
                    for i, l in enumerate(desc))
    ty0 = dy + len(desc) * 15 + 10
    tags = [t for t in (r.get("topics") or []) if t not in GENERIC_TOPICS][:4]
    tags = [t for k, t in enumerate(tags) if ty0 + k * 14 < H - 76]
    lines += "".join(f'<text x="{X}" y="{ty0 + k * 14}" font-family="{MONO}" font-size="9.5" fill="{VIOLET}">#{esc(t)}</text>'
                     for k, t in enumerate(tags))
    cta = "TRY IT LIVE" if demo else "VIEW SOURCE"
    cw = ptext_width(cta, 1.6) + 36
    by = H - 62
    rec = (f'<rect class="rec" x="{HALF - 52}" y="16" width="7" height="7" rx="3.5" fill="{PINK}"/>'
           + ptext(st, HALF - 41, 16.5, 1.0, TEXT)) if st in ("LIVE", "REC") else ""
    right = f"""
{ptext("// PRIME SIGHTING", X, 22, 1.0, VIOLET)}
{title}
{lines}
<g class="cta">
  <rect x="{X}" y="{by}" width="{cw}" height="30" fill="{VIOLET}" fill-opacity=".14"/>
  {bracket(X, by, 1, 1, 7)}{bracket(X + cw, by, -1, 1, 7)}{bracket(X, by + 30, 1, -1, 7)}{bracket(X + cw, by + 30, -1, -1, 7)}
  <path d="M{X + 11} {by + 9}v12l9-6z" fill="{LAV}"/>
  {ptext(cta, X + 26, by + 9.5, 1.6, TEXT)}
</g>
{ptext((r["language"] or "—").upper() + f" · ★{r['stargazers_count']}", X, H - 22, 1.0, MUTED)}"""
    left = f"""
<g transform="scale({px})" shape-rendering="crispEdges"><use href="#img"/><g class="eye" filter="url(#glow)">{eye_px}</g></g>
<rect class="sweep" width="{HALF}" height="90" fill="url(#sweepg)"/>
<rect x="{HALF - 70}" width="70" height="{H}" fill="url(#fadeR)"/>
<rect y="{H - 70}" width="{HALF}" height="70" fill="url(#cap)"/>
{ptext("CAM 00 · PRIME", 16, 16.5, 1.0, SOFT)}
{rec}
{ptext("OPEN THE REPO →", 16, H - 22, 1.0, MUTED)}"""
    defs = (SCANLINES + GLOW
            + f'<clipPath id="f"><rect width="{W}" height="{H}" rx="{RX}"/></clipPath>'
            + f'<linearGradient id="cap" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BG}" stop-opacity="0"/>'
            + f'<stop offset="1" stop-color="{BG}" stop-opacity=".9"/></linearGradient>'
            + f'<linearGradient id="fadeR" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{BG}" stop-opacity="0"/>'
            + f'<stop offset="1" stop-color="{BG}"/></linearGradient>'
            + f'<linearGradient id="sweepg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{LAV}" stop-opacity="0"/>'
            + f'<stop offset=".5" stop-color="{LAV}" stop-opacity=".08"/><stop offset="1" stop-color="{LAV}" stop-opacity="0"/></linearGradient>'
            + f'<g id="img">{level_paths(grid, pal)}</g>')

    def frame(inner):
        return f"""
<g clip-path="url(#f)">
<rect width="{W}" height="{H}" fill="{BG}"/>
{inner}
{bracket(8, 8, 1, 1, 12)}{bracket(W - 8, 8, -1, 1, 12)}{bracket(8, H - 8, 1, -1, 12)}{bracket(W - 8, H - 8, -1, -1, 12)}
<rect width="{W}" height="{H}" fill="url(#scan)"/>
</g>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="{RX - .75}" stroke="{LINE}" stroke-width="1.5"/>"""
    l_svg = svg(HALF, H + 2, frame(left), PRIME_STYLE, defs)
    r_svg = svg(HALF, H + 2, f'<g transform="translate({-HALF} 0)">{frame(right)}</g>', PRIME_STYLE,
                defs.split('<g id="img">')[0])
    return l_svg, r_svg


def pic(src, width, alt, mobile_src=None):
    """<img>, or a <picture> that swaps in the phone version on narrow screens."""
    img = f'<img src="{src}" width="{width}" alt="{alt}" />'
    if not mobile_src:
        return img
    return f'<picture><source media="(max-width: 600px)" srcset="{mobile_src}" />{img}</picture>'


def readme_block(items, primes=()):
    lines = ["<!-- STASH:START (auto-generated by .github/stash/stash.py, edits here get overwritten) -->",
             pic("assets/stash/_header.svg", "100%", "The stash: trail-cam feeds of Kyro's public projects, newest first",
                 "assets/stash/m/_header.svg")]
    for r, lf, rf, link in primes:
        alt = esc(f'{r["name"]}: {r["description"] or ""}')
        lines.append(f'<a href="{r["html_url"]}">{pic(f"assets/stash/{lf}", "50%", alt, f"assets/stash/m/{lf}")}</a>'
                     f'<a href="{link}">{pic(f"assets/stash/{rf}", "50%", ("Try " + esc(r["name"]) + " live in your browser" if link != r["html_url"] else "View the source of " + esc(r["name"])), f"assets/stash/m/{rf}")}</a>')
    feeds = []
    for r, file, width in items:
        if r is None:
            feeds.append(pic(f"assets/stash/{file}", width, "empty camera slot", f"assets/stash/m/{file}"))
            continue
        alt = esc(f'{r["name"]}: {r["description"] or "no description"}')
        feeds.append(f'<a href="{r["html_url"]}">{pic(f"assets/stash/{file}", width, alt, f"assets/stash/m/{file}")}</a>')
    lines.append("".join(feeds))  # one line, no whitespace: gaps live inside the images
    lines.append("<!-- STASH:END -->")
    # line breaks are hidden inside comments: real whitespace between full-width images would wrap
    # onto its own line on GitHub and add an empty ~20px row
    return "<!--\n-->".join(lines)


def fetch_user():
    path = os.environ.get("STASH_CACHE")
    cache = Path(path + ".user.json") if path else None
    if cache and cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    try:
        user = api(f"/users/{USER}")
    except urllib.error.HTTPError:
        return None
    if cache and user:
        cache.write_text(json.dumps(user), encoding="utf-8")
    return user


def fetch_events():
    """Public activity anywhere on GitHub (last ~90 days, up to 300 events): PRs, issues, pushes to
    other people's repos... Only public events exist here; private work never shows."""
    path = os.environ.get("STASH_CACHE")
    cache = Path(path + ".events.json") if path else None
    if cache and cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    events = []
    for page in (1, 2, 3):
        try:
            batch = api(f"/users/{USER}/events/public?per_page=100&page={page}") or []
        except urllib.error.HTTPError:
            break
        events += batch
        if len(batch) < 100:
            break
    if cache:
        cache.write_text(json.dumps(events), encoding="utf-8")
    return events


SHIPPING = {"PushEvent", "PullRequestEvent", "CreateEvent", "ReleaseEvent",
            "PullRequestReviewEvent", "PullRequestReviewCommentEvent"}


def last_activity(repos):
    """(time, repo label, is_code) of the latest public activity: own pushes and commits, plus events
    anywhere (starring doesn't count)."""
    acts = [(when(r["pushed_at"]), r["name"], True) for r in repos]
    acts += [(d, r["name"], True) for r in repos for d in r["dates"]]
    for e in fetch_events():
        if e.get("type") == "WatchEvent":
            continue
        full = (e.get("repo") or {}).get("name", "")
        owner, _, name = full.partition("/")
        label = name if owner.lower() == USER.lower() else full
        acts.append((when(e["created_at"]), label, e["type"] in SHIPPING))
    acts = [a for a in acts if a[0] <= NOW]
    latest = max(acts, key=lambda a: a[0])
    code = max((a for a in acts if a[2]), key=lambda a: a[0], default=latest)
    return latest, code


SLOTS = 6  # small cameras under the prime one


def main():
    repos = collect_cached()
    if not repos:
        print("no public repos found; leaving the stash as it is")
        return
    latest, code = last_activity(repos)
    hours = lambda t: (NOW - t).total_seconds() / 3600
    mood = os.environ.get("STASH_MOOD") or mood_for(hours(latest[0]), hours(code[0]))  # STASH_MOOD: local preview only
    print(f"mood: {mood}")
    user = fetch_user()
    (ROOT / "assets" / "m").mkdir(parents=True, exist_ok=True)
    for path, mob in ((ROOT / "assets" / "specimen.svg", False), (ROOT / "assets" / "m" / "specimen.svg", True)):
        path.write_text(specimen(repos, user, NOW, seen=(latest[1], latest[0]), mood=mood, mobile=mob), encoding="utf-8")
    looping = os.environ.get("STASH_LOOPING", CFG.get("now_looping", "")).strip()
    (ROOT / "assets" / "footer.svg").write_text(footer(NOW, looping=looping), encoding="utf-8")
    (ROOT / "assets" / "m" / "footer.svg").write_text(footer(NOW, mobile=True, looping=looping), encoding="utf-8")
    shipping = (NOW - code[0]).total_seconds() <= 48 * 3600
    (ROOT / "assets" / "header.svg").write_text(header(latest[0], NOW, shipping), encoding="utf-8")
    (ROOT / "assets" / "m").mkdir(exist_ok=True)
    (ROOT / "assets" / "m" / "header.svg").write_text(header(latest[0], NOW, shipping, mobile=True), encoding="utf-8")
    repos.sort(key=lambda r: r["pushed_at"], reverse=True)
    # the wall: one prime camera (first repo in config "featured") + 6 small slots, the last always NO SIGNAL
    names = [n.lower() for n in CFG.get("featured", [])]
    prime_repo = next((r for n in names for r in repos if r["name"].lower() == n), None)
    grid = [r for r in repos if r is not prime_repo][:SLOTS - 1]
    repos = sorted(([prime_repo] if prime_repo else []) + grid, key=lambda r: r["pushed_at"], reverse=True)
    # clear matches get a pictogram; the rest get relics, kinds spread over the wall: each repo starts at its own kind, all 5 are used before any repeats
    used = []
    for r in repos:
        r["_icon"] = pick(r, CFG.get("subjects"))
        if r["_icon"]:
            continue
        start = int(hashlib.sha256(r["name"].encode()).hexdigest(), 16) % len(KINDS)
        ring = KINDS[start:] + KINDS[:start]
        free = [k for k in ring if k not in used[-(len(KINDS) - 1):]]
        r["_kind"] = free[0] if free else ring[0]
        used.append(r["_kind"])
    MOB = OUT / "m"  # phone versions
    MOB.mkdir(parents=True, exist_ok=True)
    for old in list(OUT.glob("*.svg")) + list(MOB.glob("*.svg")):
        old.unlink()
    online = len(grid) + (1 if prime_repo else 0)  # cameras showing a repo; the rest say NO SIGNAL
    total = SLOTS + (1 if prime_repo else 0)
    (OUT / "_header.svg").write_text(wall_header(online, total), encoding="utf-8")
    (MOB / "_header.svg").write_text(m_wall_header(online, total), encoding="utf-8")
    primes = []
    for r in [prime_repo] if prime_repo else []:
        slug = re.sub(r'[^a-z0-9-]+', '-', r['name'].lower())
        l_svg, r_svg, link = prime(r)
        (OUT / f"00-{slug}-a.svg").write_text(l_svg, encoding="utf-8")
        (OUT / f"00-{slug}-b.svg").write_text(r_svg, encoding="utf-8")
        for half, content in zip("ab", m_prime(r)):
            (MOB / f"00-{slug}-{half}.svg").write_text(content, encoding="utf-8")
        primes.append((r, f"00-{slug}-a.svg", f"00-{slug}-b.svg", link))
        print(f"PRIME    {r['name']:38s} {(len(l_svg) + len(r_svg)) / 1024:5.1f} KB")
    repos = grid
    items = []
    per = 3
    width = f"{100 / per:.2f}%"
    for i, r in enumerate(repos):
        file = f"{i + 1:02d}-{re.sub(r'[^a-z0-9-]+', '-', r['name'].lower())}.svg"
        content = feed(r, i + 1, col=i % per, last_row=i >= SLOTS - per, per=per)
        (OUT / file).write_text(content, encoding="utf-8")
        (MOB / file).write_text(m_feed(r, i + 1, i % per), encoding="utf-8")
        items.append((r, file, width))
        print(f"{state(r)[0]:8s} {r['name']:38s} {len(content) / 1024:5.1f} KB")
    for i in range(len(repos), SLOTS):  # empty slots, and always the last one, are dead cameras
        file = f"{i + 1:02d}-no-signal.svg"
        (OUT / file).write_text(no_signal(i + 1, i % per, per), encoding="utf-8")
        (MOB / file).write_text(m_no_signal(i + 1, i % per), encoding="utf-8")
        items.append((None, file, width))
    text = README.read_text(encoding="utf-8")
    if "STASH:START" not in text:
        raise SystemExit("README.md has no <!-- STASH:START --> ... <!-- STASH:END --> markers")
    text = re.sub(r"<!-- STASH:START.*?<!-- STASH:END -->", lambda _: readme_block(items, primes), text, flags=re.S)
    README.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
