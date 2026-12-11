"""SPECIMEN DATA: the live about strip (habitat, diet, last sighting, nocturnal index, Kyiv skyline)."""
import datetime as dt
import math
import random

from pixel import *  # noqa: F403

HABITAT = "Kyiv, UA"
COORDS = "50.45°N 30.52°E"
LAT, LON = 50.45, 30.52
UA_BLUE, UA_YELLOW = "#0057b7", "#ffd700"


def kyiv_time(t):
    """UTC -> Kyiv local time (EET/EEST: UTC+2, UTC+3 from last Sunday of March to last Sunday of October)."""
    def last_sunday(month):
        d = dt.datetime(t.year, month, 31, 1, tzinfo=dt.timezone.utc)
        return d - dt.timedelta(days=(d.weekday() + 1) % 7)
    return t + dt.timedelta(hours=3 if last_sunday(3) <= t < last_sunday(10) else 2)


def sun_utc(day):
    """Approximate Kyiv sunrise/sunset for a date, in UTC hours (NOAA simplified, includes refraction)."""
    n = day.timetuple().tm_yday
    b = math.radians(360 / 365 * (n - 81))
    decl = math.radians(23.44) * math.sin(b)
    eot = 9.87 * math.sin(2 * b) - 7.53 * math.cos(b) - 1.5 * math.sin(b)
    lat = math.radians(LAT)
    cos_ha = (math.sin(math.radians(-0.833)) - math.sin(lat) * math.sin(decl)) / (math.cos(lat) * math.cos(decl))
    ha = math.degrees(math.acos(max(-1, min(1, cos_ha)))) / 15
    noon = 12 - LON / 15 - eot / 60
    return noon - ha, noon + ha


def after_dark(t):
    sunrise, sunset = sun_utc(t.date())
    h = t.hour + t.minute / 60
    return h < sunrise or h > sunset


def darkness_by_hour(year):
    """Share of the year each Kyiv local hour is dark: shades the chart."""
    dark = [0] * 24
    for d in range(0, 365, 3):
        day = dt.datetime(year, 1, 1, tzinfo=dt.timezone.utc) + dt.timedelta(days=d)
        off = kyiv_time(day + dt.timedelta(hours=12)) - (day + dt.timedelta(hours=12))
        for h in range(24):
            t = day + dt.timedelta(hours=h, minutes=30) - off
            dark[h] += after_dark(t)
    total = len(range(0, 365, 3))
    return [v / total for v in dark]


def ago(days):
    if days < 1:
        return "today"
    if days < 14:
        return f"{days} day{'s' * (days > 1)} ago"
    if days < 60:
        return f"{days // 7} weeks ago"
    if days < 365:
        return f"{days // 30} months ago"
    return f"{days // 365} year{'s' * (days >= 730)} ago"


# ── skyline ───────────────────────────────────────────────────────────────
MOTHERLAND = ["..........#", "..........#", ".........#.", "##.......#.", "###.....#..", "###.##.#...",
              ".#######...", "...###.....", "...###.....", "...####....", "...####....", "..#####....",
              "..######...", ".#######...", ".########..", "..#######..", "..#######..", ".#########.",
              ".#########.", "###########", "###########", "###########"]
DOME = ["...#...", "..###..", "...#...", "..###..", ".#####.", "#######", "#######", ".#####.", "..###..",
        ".#####.", ".#####.", ".##.##.", ".##.##.", ".#####.", "#######", "#######"]


def skyline(W, base, px=3, seed="kyiv"):
    rnd = random.Random(seed)
    cols = int(W / px)
    height = [0] * cols
    lit = []
    x = 0
    while x < cols:                                   # panel blocks
        w, h = rnd.randint(7, 16), rnd.randint(4, 11)
        for i in range(x, min(cols, x + w)):
            height[i] = h
        for wy in range(1, h - 1, 2):
            for wx in range(x + 1, min(cols, x + w) - 1, 2):
                if rnd.random() < 0.09:
                    lit.append((wx, wy))
        x += w + rnd.choice([0, 0, 1, 2])
    shapes = [(MOTHERLAND, int(cols * 0.615)), (DOME, int(cols * 0.43)), (DOME, int(cols * 0.08))]
    extra = []
    for shape, sx in shapes:
        for r, row in enumerate(shape):
            for c, v in enumerate(row):
                if v == "#":
                    extra.append((sx + c, len(shape) - 1 - r))
    d = []
    for i, h in enumerate(height):
        if h:
            d.append(f"M{i * px} {base - h * px}h{px}v{h * px}h{-px}z")
    for cx, cy in extra:
        d.append(f"M{cx * px} {base - (cy + 1) * px}h{px}v{px}h{-px}z")
    # city glow: dithered haze above the roofs
    haze = []
    for y in range(14):
        for i in range(cols):
            top = height[i]
            if y >= top and (B8[y % 8][i % 8] / 64) < 0.28 * (1 - (y - top) / 14) ** 2 and y > top:
                haze.append(f"M{i * px} {base - (y + 1) * px}h{px}v{px}h{-px}z")
    wins = "".join(f'<rect class="win" style="animation-delay:{-rnd.uniform(0, 9):.1f}s;--d:{rnd.uniform(6, 14):.1f}s" '
                   f'x="{wx * px}" y="{base - (wy + 1) * px}" width="{px}" height="{px}" '
                   f'fill="{rnd.choice([LAV, LAV, "#ffd9a0"])}"/>' for wx, wy in lit)
    return (f'<path d="{"".join(haze)}" fill="#2e1a6e" opacity=".55"/>'
            f'<path d="{"".join(d)}" fill="#120d22"/>{wins}')


B8 = [[0, 32, 8, 40, 2, 34, 10, 42], [48, 16, 56, 24, 50, 18, 58, 26], [12, 44, 4, 36, 14, 46, 6, 38],
      [60, 28, 52, 20, 62, 30, 54, 22], [3, 35, 11, 43, 1, 33, 9, 41], [51, 19, 59, 27, 49, 17, 57, 25],
      [15, 47, 7, 39, 13, 45, 5, 37], [63, 31, 55, 23, 61, 29, 53, 21]]


# ── activity by hour ──────────────────────────────────────────────────────
def hours_chart(x, y, w, counts, dark, levels=8, sq=4):
    peak = max(counts) or 1
    cw = w / 24
    night_bg, on_n, on_d, off = [], [], [], []
    for hcol in range(24):
        bx = x + hcol * cw
        if dark[hcol] > 0.02:                         # dithered night, denser where it is dark more often
            for yy in range(0, levels * (sq + 1) + 6, 2):
                for xx in range(0, int(cw), 2):
                    if B8[(yy // 2) % 8][(xx // 2 + hcol) % 8] < 18 * dark[hcol]:
                        night_bg.append(f"M{bx + xx:.1f} {y - yy - 2}h1v1h-1z")
        n = math.ceil(counts[hcol] / peak * levels) if counts[hcol] else 0
        if not n:
            off.append(f"M{bx + 2:.1f} {y - sq}h{cw - 4:.1f}v{sq}h{-(cw - 4):.1f}z")
        for lv in range(n):
            (on_n if dark[hcol] >= 0.5 else on_d).append(
                f"M{bx + 2:.1f} {y - (lv + 1) * (sq + 1) + 1}h{cw - 4:.1f}v{sq}h{-(cw - 4):.1f}z")
    labels = "".join(ptext(f"{h:02d}", x + h * cw + cw / 2 - ptext_width("00", 1.1) / 2, y + 8, 1.1, MUTED)
                     for h in (0, 6, 12, 18))
    return (f'<path d="{"".join(night_bg)}" fill="{VIOLET}" opacity=".35"/>'
            f'<path d="{"".join(off)}" fill="{LINE}"/><path d="{"".join(on_d)}" fill="#4b3f86"/>'
            f'<path d="{"".join(on_n)}" fill="{LAV}"/>{labels}')


STAMP = "BEST FED AFTER 3AM"


MOODS = {  # mood -> what the label says
    "HYPED": "HYPED", "CURIOUS": "CURIOUS", "CHILL": "CHILL", "DROWSY": "DROWSY", "HIBERNATING": "HIBERNATING"}


def mood_for(hours_seen, hours_code):
    """Mascot mood from real activity: hours since any public activity / since the last code shipped."""
    if hours_code <= 48:
        return "HYPED"
    if hours_seen <= 48:
        return "CURIOUS"
    if hours_seen <= 14 * 24:
        return "CHILL"
    if hours_seen <= 60 * 24:
        return "DROWSY"
    return "HIBERNATING"


def id_photo(x, y, px, mood="CHILL"):
    """Lineup mugshot of the specimen, acting out its mood. Ears flick now and then (even asleep), awake
    moods sniff the air, drowsy ones yawn, hibernating ones snore Z's.
    Frame 0 is always a plain, readable portrait of the mood."""
    def cells(pred, col, extra=""):
        d = "".join(f"M{c} {r}h1v1h-1z" for r, row in enumerate(RACCOON) for c, v in enumerate(row) if pred(v))
        return f'<path{extra} d="{d}" fill="{col}"/>'

    def pts(coords):
        return "".join(f"M{c} {r}h1v1h-1z" for c, r in coords)
    EAR_L = {(c, r) for r in (0, 1) for c in range(0, 6)}
    EAR_R = {(c, r) for r in (0, 1) for c in range(10, 16)}

    def region(keep):
        out = []
        for k, col in RCOL.items():
            if k == "E":
                continue
            d = "".join(f"M{c} {r}h1v1h-1z" for r, row in enumerate(RACCOON) for c, v in enumerate(row)
                        if v == k and keep((c, r)))
            if d:
                out.append(f'<path d="{d}" fill="{col if k != "N" else RCOL["W"]}"/>')  # under the nose: muzzle
        return "".join(out)
    body = region(lambda p: p not in EAR_L and p not in EAR_R)
    ears = (f'<g class="earl">{region(lambda p: p in EAR_L)}</g>'
            f'<g class="earr">{region(lambda p: p in EAR_R)}</g>')
    nose = f'<path class="{"sniff" if mood in ("HYPED", "CURIOUS", "CHILL") else ""}" d="M7 10h2v1h-2z" fill="{RCOL["N"]}"/>'

    E = RCOL["E"]
    if mood == "HYPED":  # star eyes
        eyes = (f'<path class="twinkle" d="{pts(((3, 6), (2, 7), (4, 7), (3, 8), (12, 6), (11, 7), (13, 7), (12, 8)))}" fill="{VIOLET}"/>'
                f'<path filter="url(#eyeglow)" d="{pts(((3, 7), (12, 7)))}" fill="#ffffff"/>')
    elif mood == "DROWSY":  # heavy lids, dim eyes, long slow blinks
        eyes = (f'<g class="slowblink"><path d="{pts(((3, 7), (12, 7)))}" fill="{E}" opacity=".55"/></g>'
                f'<path d="{pts(((2, 6), (3, 6), (4, 6), (11, 6), (12, 6), (13, 6)))}" fill="{RCOL["G"]}"/>')
    elif mood == "HIBERNATING":  # closed
        eyes = (f'<path d="{pts(((2, 7), (3, 7), (4, 7), (11, 7), (12, 7), (13, 7)))}" fill="#5a5278"/>'
                f'<path d="{pts(((2, 6), (3, 6), (4, 6), (11, 6), (12, 6), (13, 6)))}" fill="{RCOL["G"]}"/>')
    else:
        eyes = cells(lambda v: v == "E", E, ' class="blink" filter="url(#eyeglow)"')
        if mood == "CURIOUS":
            eyes = f'<g class="glance">{eyes}</g>'
    yawn = pts(((6, 10), (7, 10), (8, 10), (9, 10), (6, 11), (7, 11), (8, 11), (9, 11)))
    extra_face = f'<path class="yawn" d="{yawn}" fill="{RCOL["M"]}"/>' if mood == "DROWSY" else ""
    sprite = (f'<g transform="translate({x} {y}) scale({px})" shape-rendering="crispEdges">{body}{ears}{nose}'
              f'<g class="eyes">{eyes}</g>{extra_face}</g>')
    around = ""
    if mood == "HYPED":
        around = "".join(f'<path class="spark" style="animation-delay:{dl}s" d="M{sx} {sy - 6}v4M{sx} {sy + 2}v4M{sx - 6} {sy}h4M{sx + 2} {sy}h4" '
                         f'stroke="{LAV}" stroke-width="2"/>' for sx, sy, dl in ((34, 44, 0), (150, 52, -0.7), (146, 116, -1.3)))
    elif mood == "CURIOUS":
        around = f'<g class="ask">{ptext("?", 146, 28, 2.2, LAV)}</g>'
    elif mood == "HIBERNATING":
        around = "".join(f'<g class="zz" style="animation-delay:{dl}s">{ptext("Z", zx, zy, zp, SOFT)}</g>'
                         for zx, zy, zp, dl in ((128, 44, 1.4, 0), (128, 44, 1.4, -1.2), (128, 44, 1.4, -2.4)))
    wrap = {"HYPED": "bobfast", "DROWSY": "breathe", "HIBERNATING": "breathe"}.get(mood, "bob")
    lines = "".join(f'<path d="M30 {yy}h124" stroke="#221c35" stroke-width="{1.2 if i % 4 == 0 else .7}"/>'
                    + (f'<path d="M30 {yy}h6" stroke="#7f779e" stroke-width="1"/>' if i % 4 == 0 else "")
                    for i, yy in enumerate(range(30, 148, 7)))
    return f'<g>{lines}</g><g class="{wrap}">{sprite}</g>{around}'


def specimen(repos, user, now, seen=None, mood="CHILL", mobile=False):
    """seen: (label, aware datetime) of the latest public activity anywhere; defaults to own pushes.
    mobile=True: the phone layout (ID + sunset stat on top, data rows and chart stacked under them)."""
    W, H = (400, 470) if mobile else (1000, 210)
    dates = [d for r in repos for d in r["dates"]]
    counts = [0] * 24
    for d in dates:
        counts[kyiv_time(d).hour] += 1
    index = round(100 * sum(after_dark(d) for d in dates) / len(dates)) if dates else 0

    langs = {}
    for r in repos:
        for k, v in r["langs"].items():
            langs[k] = langs.get(k, 0) + v
    total = sum(langs.values()) or 1
    diet = " · ".join(f"{k} {100 * v / total:.0f}%" for k, v in sorted(langs.items(), key=lambda kv: -kv[1])[:3])
    newest = max(repos, key=lambda r: r["pushed_at"])
    seen_label, seen_t = seen or (newest["name"], dt.datetime.fromisoformat(newest["pushed_at"].replace("Z", "+00:00")))
    seen_days = (now - seen_t).days
    since = user["created_at"][:4] if user else min(r["created_at"][:4] for r in repos)
    n_repos = user["public_repos"] if user else len(repos)

    style = """
.blink{animation:bk 5s steps(1) infinite} @keyframes bk{0%,62%,66%,100%{opacity:1}63%,65%{opacity:0}}
.bob{animation:bob 3.2s ease-in-out infinite} @keyframes bob{50%{transform:translateY(-3px)}}
.earl,.earr,.sniff{animation-duration:12s;animation-iteration-count:infinite;animation-timing-function:steps(1)}
.earr{animation-name:er} @keyframes er{0%,19.9%,21%,22.4%,23.5%,100%{transform:translateX(0)}20%,22.5%{transform:translateX(1px)}}
.earl{animation-name:el} @keyframes el{0%,79.9%,81%,100%{transform:translateX(0)}80%{transform:translateX(-1px)}}
.sniff{animation-name:sn} @keyframes sn{0%,54.9%,56%,57.4%,58.5%,59.9%,61%,100%{transform:translateY(0)}55%,57.5%,60%{transform:translateY(-1px)}}
.bobfast{animation:bob 1.3s ease-in-out infinite}
.breathe{animation:br 4.5s ease-in-out infinite;transform-box:fill-box;transform-origin:center bottom}
@keyframes br{50%{transform:scaleY(.965)}}
.twinkle{animation:tw .9s steps(1) infinite} @keyframes tw{50%{opacity:.35}}
.spark{animation:sp 2s ease-in-out infinite;transform-box:fill-box;transform-origin:center}
@keyframes sp{0%,100%{opacity:0;transform:scale(.4)}40%,60%{opacity:1;transform:scale(1)}}
.glance{animation:gl 6s steps(1) infinite} @keyframes gl{0%,30%,60%,100%{transform:translateX(0)}31%,45%{transform:translateX(-1px)}46%,59%{transform:translateX(1px)}}
.ask{animation:ask 3s ease-in-out infinite} @keyframes ask{0%,100%{transform:translateY(0);opacity:1}50%{transform:translateY(-4px);opacity:.6}}
.slowblink{animation:sb 7s ease-in-out infinite} @keyframes sb{0%,55%,100%{opacity:1}65%,85%{opacity:0}}
.yawn{opacity:0;animation:yw 9s steps(1) infinite} @keyframes yw{0%,59.9%{opacity:0}60%,74.9%{opacity:1}75%,100%{opacity:0}}
.zz{opacity:0;animation:zz 3.6s linear infinite}
@keyframes zz{0%{opacity:0;transform:translate(0,0)}15%{opacity:1}100%{opacity:0;transform:translate(16px,-22px)}}
.win{animation:win var(--d,9s) steps(1) infinite} @keyframes win{0%,70%,100%{opacity:.9}71%,88%{opacity:.15}}
.rec{animation:bl 1.4s steps(1) infinite} @keyframes bl{50%{opacity:0}}
"""
    defs = ('<filter id="eyeglow" x="-1" y="-1" width="3" height="3"><feGaussianBlur stdDeviation=".35" result="b"/>'
            '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            f'<clipPath id="c"><rect width="{W}" height="{H}" rx="22"/></clipPath>' + SCANLINES)

    def bracket(x, y, sx, sy, L=12):
        return f'<path d="M{x} {y + sy * L}V{y}H{x + sx * L}" stroke="{LAV}" stroke-opacity=".55" stroke-width="1.5"/>'

    rows = [("HABITAT", None), ("DIET", diet), ("LAST SEEN", f"{seen_label}, {ago(seen_days)}"),
            ("ACTIVE", f"since {since} · {n_repos} public repos")]
    kx, vx, ry, fs = (24, 120, 214, 11.5) if mobile else (196, 300, 66, 14)
    row_svg = []
    for i, (k, v) in enumerate(rows):
        y = ry + i * 27
        row_svg.append(ptext(k, kx, y - 9, 1.3, VIOLET))
        if v is None:
            row_svg.append(f'<rect x="{vx}" y="{y - 11}" width="15" height="5.5" fill="{UA_BLUE}"/>'
                           f'<rect x="{vx}" y="{y - 5.5}" width="15" height="5.5" fill="{UA_YELLOW}"/>'
                           f'<text x="{vx + 24}" y="{y}" font-family="{MONO}" font-size="{fs}" fill="{TEXT}">{HABITAT}'
                           f'<tspan fill="{MUTED}">  ·  {COORDS}</tspan></text>')
        else:
            row_svg.append(f'<text x="{vx}" y="{y}" font-family="{MONO}" font-size="{fs}" fill="{TEXT}">{esc(v)}</text>')

    hx, hw = 664, 312
    idx_txt = f"{index}%"
    upd = "LIVE · " + kyiv_time(now).strftime("%d.%m.%Y")
    dark = darkness_by_hour(now.year)
    if mobile:
        rx = 184
        top_right = f"""
{ptext("// SPECIMEN", rx, 24, 1.8, TEXT)}{ptext("DATA", rx, 46, 1.8, TEXT)}
<rect class="rec" x="{rx}" y="70" width="7" height="7" rx="3.5" fill="{PINK}"/>{ptext(upd, rx + 13, 70, 1.1, MUTED)}
{ptext(idx_txt, rx, 96, 4.2, LAV)}
{ptext("COMMITS AFTER", rx, 136, 1.1, MUTED)}{ptext("KYIV SUNSET", rx, 148, 1.1, MUTED)}
{ptext("ACTIVITY BY HOUR", 24, 328, 1.3, TEXT)}{ptext("KYIV TIME", 24 + ptext_width("ACTIVITY BY HOUR ", 1.3), 329, 1.1, MUTED)}
{hours_chart(24, 410, 352, counts, dark)}"""
    else:
        top_right = f"""
{ptext("// SPECIMEN DATA", 196, 22, 1.8, TEXT)}
<rect class="rec" x="{196 + ptext_width('// SPECIMEN DATA', 1.8) + 16}" y="24" width="7" height="7" rx="3.5" fill="{PINK}"/>
{ptext(upd, 196 + ptext_width('// SPECIMEN DATA', 1.8) + 29, 24, 1.1, MUTED)}
{ptext("ACTIVITY BY HOUR", hx, 22, 1.3, TEXT)}
{ptext("KYIV TIME", hx, 38, 1.1, MUTED)}
{ptext(idx_txt, hx + hw - ptext_width(idx_txt, 3.2), 18, 3.2, LAV)}
{ptext("COMMITS AFTER", hx + hw - ptext_width(idx_txt, 3.2) - 12 - ptext_width("COMMITS AFTER", 1.1), 22, 1.1, MUTED)}
{ptext("KYIV SUNSET", hx + hw - ptext_width(idx_txt, 3.2) - 12 - ptext_width("KYIV SUNSET", 1.1), 34, 1.1, MUTED)}
{hours_chart(hx, 116, hw, counts, dark)}"""
    body = f"""
<g clip-path="url(#c)">
<rect width="{W}" height="{H}" fill="{BG}"/>
<g opacity=".95">{skyline(W, H)}</g>
<rect width="{W}" height="{H}" fill="url(#scan)"/>
</g>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="21.25" stroke="{LINE}" stroke-width="1.5"/>

{bracket(24, 22, 1, 1)}{bracket(160, 22, -1, 1)}{bracket(24, 150, 1, -1)}{bracket(160, 150, -1, -1)}
{id_photo(36, 38, 7, mood)}
{ptext("MOOD:", 34, 132, 1.0, MUTED)}{ptext(MOODS[mood], 34 + ptext_width("MOOD: ", 1.0), 132, 1.0, LAV)}
<g transform="translate(30 163) rotate(-3)"><rect width="{ptext_width(STAMP, .95) + 10}" height="15" rx="3"
  fill="{BG}" stroke="{PINK}" stroke-width="1.2"/>{ptext(STAMP, 5, 4.2, .95, PINK)}</g>

{"".join(row_svg)}
{top_right}"""
    return svg(W, H, body, style, defs)
