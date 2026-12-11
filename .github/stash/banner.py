"""The top banner: trail-cam capture of the dithered portrait silhouette, with live state.

Timestamp = your latest commit or push (Kyiv time). Status pill: AWAKE (activity in the last 48h),
PROWLING (last 2 weeks) or ASLEEP. portrait.svgpart is baked locally from the photo by build.py.
"""
from pathlib import Path

from pixel import *  # noqa: F403
from specimen import kyiv_time

HERE = Path(__file__).resolve().parent


def span(hours):
    d = int(hours // 24)
    if hours < 24:
        return f"{max(int(hours), 1)}H"
    if d < 14:
        return f"{d}D"
    if d < 60:
        return f"{d // 7}W"
    if d < 365:
        return f"{d // 30}MO"
    return f"{d // 365}Y"


# ── header: trail-cam capture ─────────────────────────────────────────────
INTERESTS = [
    "> making games in unity / c#",
    "> building bots that talk back",
    "> tools for the ukrainian language",
    "> always with music on",
]
SUBLINE = "unity · c# · bots · language tech · music · kyiv"


def header(last, now, shipping=True, mobile=False):
    """mobile=True: the phone layout (portrait on top, identity stacked under it), served to narrow
    screens through <picture> in the README."""
    if mobile:
        W, H, size, ox, oy = 400, 700, 400, 0, 0
        L = dict(nb_y=418, nb_px=1.6, word_x=28, word_y=444, word_px=12, fuori_px=2.6, tag_y=598, tag_font=16,
                 CW=9.0, sub_y=626, sub_font=11.5, pill_y=644, pill_px=1.15, hud=1.1, br=16)
    else:
        W, H, size, ox, oy = 1000, 460, 460, 540, 0
        L = dict(nb_y=66, nb_px=2.2, word_x=58, word_y=118, word_px=19, fuori_px=3.2, tag_y=324, tag_font=19,
                 CW=10.6, sub_y=360, sub_font=15, pill_y=392, pill_px=1.25, hud=1.3, br=22)
    n = 128
    px = size / n
    PB = oy + size  # bottom of the camera frame
    portrait = (HERE / "portrait.svgpart").read_text(encoding="utf-8")
    hours = (now - last).total_seconds() / 3600
    seen = span(hours)
    stamp = kyiv_time(last).strftime("%d.%m.%Y %H:%M") + " KYIV"
    if hours <= 48:
        pill = "AWAKE / SHIPPING SOMETHING" if shipping else "AWAKE / PROWLING AROUND"
        dot, dot_cls = "#5dffa5", "pulse"
        motion = ptext("MOTION DETECTED", ox + size - 34 - ptext_width("MOTION DETECTED", L["hud"]), PB - 56, L["hud"], LAV,
                       extra='class="rec"')
    else:
        pill = ("PROWLING" if hours <= 14 * 24 else "ASLEEP") + f" / SEEN {seen} AGO"
        dot, dot_cls = (LAV, "pulse") if hours <= 14 * 24 else (MUTED, "slow")
        txt = f"LAST MOTION {seen} AGO"
        motion = ptext(txt, ox + size - 34 - ptext_width(txt, L["hud"]), PB - 56, L["hud"], SOFT)
    pill_w = 32 + ptext_width(pill, L["pill_px"]) + 16

    # glitch slice: a band of the portrait that jumps sideways now and then
    defs = SCANLINES + GRAIN + GLOW + f"""
<clipPath id="frame"><rect width="{W}" height="{H}" rx="22"/></clipPath>
<clipPath id="slice"><rect x="0" y="62" width="{n}" height="9"/></clipPath>
<clipPath id="slice2"><rect x="0" y="95" width="{n}" height="5"/></clipPath>
<radialGradient id="halo" cx="{ox + 0.32*size}" cy="{oy + 0.42*size}" r="420" gradientUnits="userSpaceOnUse">
  <stop offset="0" stop-color="#5a2fd6" stop-opacity=".38"/><stop offset="1" stop-color="#5a2fd6" stop-opacity="0"/></radialGradient>
<linearGradient id="sweep" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="{LAV}" stop-opacity="0"/><stop offset=".5" stop-color="{LAV}" stop-opacity=".09"/>
  <stop offset="1" stop-color="{LAV}" stop-opacity="0"/></linearGradient>
<g id="portrait">{portrait}</g>"""

    word_px, word_x, word_y = L["word_px"], L["word_x"], L["word_y"]  # desktop 19: ~60px gap to the camera frame
    word = "KYRO"
    ww = ptext_width(word, word_px)
    cells = pixel_cells(word, word_px)
    dead = [cells[i] for i in (3, 17, 29, 44, 58) if i < len(cells)]
    dead_px = "".join(f'<rect class="dead d{i}" x="{word_x+x}" y="{word_y+y}" width="{word_px-2}" height="{word_px-2}" fill="{BG}"/>'
                      for i, (x, y) in enumerate(dead))

    # interests, typed out one after another like a terminal (SMIL); without animation the first one shows
    CW = L["CW"]  # forced advance per character (textLength), so the cursor can follow the text
    ty = L["tag_y"]
    T, SLOT = 4.0 * len(INTERESTS), 4.0
    tag_svg, tag_defs = [], []
    cur_t, cur_x = [0.0], [word_x + 4]
    for i, phrase in enumerate(INTERESTS):
        nch, full = len(phrase), len(phrase) * CW
        pts = [(0.0, 0.0)]
        t0 = i * SLOT
        for k in range(1, nch + 1):
            pts.append((t0 + 0.06 * k, CW * k))
        pts.append((t0 + SLOT - 0.35, 0.0))
        pts = sorted(set(pts))
        kt = ";".join(f"{t / T:.4f}" for t, _ in pts)
        vals = ";".join(f"{w:.1f}" for _, w in pts)
        tag_defs.append(f'<clipPath id="ty{i}"><rect x="{word_x - 2}" y="{ty - 24}" height="34" width="{full + 4 if i == 0 else 0}">'
                        f'<animate attributeName="width" dur="{T}s" repeatCount="indefinite" calcMode="discrete" '
                        f'keyTimes="{kt}" values="{vals}"/></rect></clipPath>')
        tag_svg.append(f'<text clip-path="url(#ty{i})" x="{word_x}" y="{ty}" textLength="{full:.1f}" lengthAdjust="spacingAndGlyphs" '
                       f'font-family="{MONO}" font-size="{L["tag_font"]}" fill="{TEXT}" xml:space="preserve">{esc(phrase)}</text>')
        cur_t += [t for t, _ in pts[1:]]
        cur_x += [word_x + w + 4 for _, w in pts[1:]]
    defs += "".join(tag_defs)
    cpts = sorted(zip(cur_t, cur_x))
    ch = L["tag_font"] + 1
    cursor = (f'<rect x="{word_x + len(INTERESTS[0]) * CW + 4:.1f}" y="{ty - ch + 4}" width="{ch / 2:.0f}" height="{ch}" fill="{VIOLET}" class="rec">'
              f'<animate attributeName="x" dur="{T}s" repeatCount="indefinite" calcMode="discrete" '
              f'keyTimes="{";".join(f"{t / T:.4f}" for t, _ in cpts)}" values="{";".join(f"{x:.1f}" for _, x in cpts)}"/></rect>')
    cam_x = ox + 26
    pill_y = L["pill_y"]

    style = f"""
.rgb{{mix-blend-mode:screen}}
.c{{animation:gc 7s steps(1) infinite}} .m{{animation:gm 7s steps(1) infinite}}
@keyframes gc{{0%,88%,100%{{transform:translate(-2px,0)}}89%{{transform:translate(-9px,3px)}}90%{{transform:translate(6px,-2px)}}91%{{transform:translate(-4px,0)}}93%{{transform:translate(-2px,0)}}}}
@keyframes gm{{0%,88%,100%{{transform:translate(2px,0)}}89%{{transform:translate(8px,-3px)}}90%{{transform:translate(-7px,2px)}}91%{{transform:translate(4px,0)}}93%{{transform:translate(2px,0)}}}}
.sl{{animation:sl 5.3s steps(1) infinite;opacity:0}}
@keyframes sl{{0%,71%,100%{{opacity:0;transform:translateX(0)}}72%{{opacity:1;transform:translateX(7px)}}74%{{opacity:1;transform:translateX(-5px)}}76%{{opacity:0}}}}
.sl2{{animation:sl2 6.1s steps(1) infinite;opacity:0}}
@keyframes sl2{{0%,40%,100%{{opacity:0}}41%{{opacity:1;transform:translateX(-6px)}}43%{{opacity:0}}}}
.sweep{{animation:sw 6s linear infinite}}
@keyframes sw{{from{{transform:translateY(-160px)}}to{{transform:translateY({H}px)}}}}
.dead{{opacity:0;animation:dd 4s steps(1) infinite}}
.d1{{animation-delay:-1.3s}}.d2{{animation-delay:-2.1s}}.d3{{animation-delay:-.6s}}.d4{{animation-delay:-3.2s}}
@keyframes dd{{0%,90%,100%{{opacity:0}}91%{{opacity:.85}}94%{{opacity:0}}96%{{opacity:.85}}}}
.rec{{animation:bl 1.4s steps(1) infinite}} @keyframes bl{{50%{{opacity:0}}}}
.pulse{{animation:pu 2.4s ease-in-out infinite;transform-box:fill-box;transform-origin:center}}
@keyframes pu{{50%{{opacity:.35;transform:scale(.7)}}}}
.slow{{animation:pu 6s ease-in-out infinite;transform-box:fill-box;transform-origin:center}}
.eye{{animation:eye 6s steps(1) infinite}}
@keyframes eye{{0%,46%,50%,100%{{opacity:1}}47%,49%{{opacity:0}}}}
.tail{{animation:tl 3s linear infinite}} @keyframes tl{{to{{transform:translateX(-36px)}}}}
"""
    mask_bar = (f'<g transform="translate({ox + 46*px:.1f} {oy + 50.2*px:.1f}) rotate(-5)">'
                f'<rect width="{44*px:.1f}" height="{6.2*px:.1f}" fill="#050409"/>'
                f'<rect class="eye" x="{11*px:.1f}" y="{2.4*px:.1f}" width="{1.6*px:.1f}" height="{1.5*px:.1f}" fill="{LAV}" filter="url(#glow)"/>'
                f'</g>')

    def bracket(x, y, sx, sy, n_=L["br"]):
        return f'<path d="M{x} {y+sy*n_}V{y}H{x+sx*n_}" stroke="{LAV}" stroke-opacity=".55" stroke-width="2"/>'

    stripes = "".join(f'<path d="M{x} 0h18l-10 14h-18z" fill="{c}"/>'
                      for x, c in ((i * 18, "#2b2540" if i % 2 else "#0f0d17") for i in range(-2, 62)))

    body = f"""
<g clip-path="url(#frame)">
<rect width="{W}" height="{H}" fill="{BG}"/>
<rect width="{W}" height="{H}" fill="url(#halo)"/>
<g transform="translate({ox} {oy}) scale({px})" shape-rendering="crispEdges">
  <use href="#portrait"/>
  <g class="sl" clip-path="url(#slice)"><rect y="62" width="{n}" height="9" fill="{BG}"/><use href="#portrait" x="0"/></g>
  <g class="sl2" clip-path="url(#slice2)"><rect y="95" width="{n}" height="5" fill="{BG}"/><use href="#portrait"/></g>
</g>
{mask_bar}
<rect class="sweep" x="{ox}" width="{size}" height="160" fill="url(#sweep)"/>

<!-- trail-cam HUD -->
{bracket(ox+18, oy+18, 1, 1)}{bracket(ox+size-18, oy+18, -1, 1)}{bracket(ox+18, PB-34, 1, -1)}{bracket(ox+size-18, PB-34, -1, -1)}
<rect class="rec" x="{ox+size-128}" y="{oy+34}" width="9" height="9" rx="4.5" fill="{PINK}"/>
{ptext("REC", ox+size-112, oy+35, L["hud"], TEXT)}
{ptext("TRAIL CAM 02", cam_x+14, oy+35, L["hud"], SOFT)}
{ptext(stamp, cam_x+14, PB-56, L["hud"], SOFT)}
{motion}

<!-- left: identity -->
<g class="fade">{ptext("// NOCTURNAL BUILDER", word_x, L["nb_y"], L["nb_px"], MUTED)}</g>
<g class="fade f2">
  <g class="rgb c">{ptext(word, word_x, word_y, word_px, CYAN, gap=2, extra='opacity=".75"')}</g>
  <g class="rgb m">{ptext(word, word_x, word_y, word_px, PINK, gap=2, extra='opacity=".75"')}</g>
  {ptext(word, word_x, word_y, word_px, TEXT, gap=2)}
  {dead_px}
  {ptext("/FUORI", word_x + ww - ptext_width("/FUORI", L["fuori_px"]), word_y + 7*word_px + 14, L["fuori_px"], VIOLET)}
</g>
<g>{"".join(tag_svg)}</g>
{cursor}
<g class="fade f3"><text x="{word_x}" y="{L["sub_y"]}" font-family="{MONO}" font-size="{L["sub_font"]}" fill="{MUTED}">{esc(SUBLINE)}</text></g>
<g class="fade f4">
  <rect x="{word_x}" y="{pill_y}" width="{pill_w:.1f}" height="30" rx="15" stroke="{LINE}" stroke-width="1.5" fill="{PANEL}"/>
  <circle class="{dot_cls}" cx="{word_x+18}" cy="{pill_y+15}" r="4.5" fill="{dot}"/>
  {ptext(pill, word_x+32, pill_y + 15 - 3.5 * L["pill_px"], L["pill_px"], SOFT)}
</g>

<rect width="{W}" height="{H}" fill="url(#scan)"/>
<rect width="{W}" height="{H}" filter="url(#grain)" opacity=".07"/>
<g transform="translate(0 {H-14})"><g class="tail">{stripes}</g></g>
</g>
<rect x=".75" y=".75" width="{W-1.5}" height="{H-1.5}" rx="21.5" stroke="{LINE}" stroke-width="1.5"/>"""
    return svg(W, H, body, style, defs)

