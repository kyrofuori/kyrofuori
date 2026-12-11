"""END OF TAPE: the footer strip (the creature in the brush, and the night tape running out)."""
from pixel import *  # noqa: F403
from specimen import kyiv_time


B8 = [[0, 32, 8, 40, 2, 34, 10, 42], [48, 16, 56, 24, 50, 18, 58, 26], [12, 44, 4, 36, 14, 46, 6, 38],
      [60, 28, 52, 20, 62, 30, 54, 22], [3, 35, 11, 43, 1, 33, 9, 41], [51, 19, 59, 27, 49, 17, 57, 25],
      [15, 47, 7, 39, 13, 45, 5, 37], [63, 31, 55, 23, 61, 29, 53, 21]]


def brush(W, H, P=3):
    """Dithered undergrowth the creature hides behind. Two clumps (around its two hiding spots)
    are separate groups so they can rustle when it moves."""
    import math
    import random
    rnd = random.Random("brush")
    cols = 300 // P
    top = [int(H / P * 0.66 + 4 * math.sin(x / 5.0) + 3 * math.sin(x / 2.3 + 1) + rnd.random() * 2) for x in range(cols)]
    for x in range(26, 64):  # keep the main bush line under the eyes' first hiding spot
        top[x] = max(top[x], 31)
    clumps = {"ra": (30, 58, 31), "rb": (54, 76, 25)}  # x range in cells, crown height in cells
    parts = {"base": [], "ra": [], "rb": []}
    col = {1: "#130e26", 2: "#1f1740", 3: "#2e2358"}
    for x in range(cols):
        for y in range(H // P):
            owner = "base"
            t = 0.0
            if y >= top[x]:
                t = 0.18 + 0.35 * (y - top[x]) / (H / P - top[x] + 1) + 0.15 * rnd.random()
            for k, (x0, x1, crown) in clumps.items():
                if x0 <= x < x1:
                    mid, half = (x0 + x1) / 2, (x1 - x0) / 2
                    cy = crown + 8 * (abs(x - mid) / half) ** 1.6 + 2 * math.sin(x * 1.7)
                    if y >= cy and y < top[x] + 2:
                        owner, t = k, 0.2 + 0.4 * rnd.random() * (1 - abs(x - mid) / half * .5)
            if t <= 0:
                continue
            fade = max(0.0, 1 - x / cols) ** 0.6
            lv = int(t * fade * 3 + B8[y % 8][x % 8] / 64)
            if lv > 0:
                parts[owner].append((x, y, min(3, lv)))
    out = []
    for k, cells in parts.items():
        paths = {1: [], 2: [], 3: []}
        for x, y, lv in cells:
            paths[lv].append(f"M{x * P} {y * P}h{P}v{P}h-{P}z")
        g = "".join(f'<path d="{"".join(d)}" fill="{col[lv]}"/>' for lv, d in paths.items() if d)
        out.append(f'<g class="{k}">{g}</g>' if k != "base" else g)
    return "".join(out)


def cassette(x, y, w, h, year, looping=""):
    """The night tape: a dark cassette whose tape has run out onto the right reel. The reels keep turning,
    a sheen slides across the window, and a sticker says not to erase it."""
    lw, lh = w - 26, h * 0.385
    wx, wy, ww, wh = x + w * 0.2, y + h * 0.53, w * 0.6, h * 0.28
    cy = wy + wh / 2
    r = wh * 0.27
    lx, rx = wx + wh / 2 + 2, wx + ww - wh / 2 - 2
    lp, rp = r * 1.12, wh * 0.47  # tape pack radius: left nearly empty, right full

    def pack(cx, rad):
        rings = []
        k, rr = 0, rad
        while rr > r:
            rings.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rr:.1f}" fill="{("#1a1433", "#211a40")[k % 2]}"/>')
            rr -= 1.6
            k += 1
        return "".join(rings)

    def hub(cx, speed):
        teeth = "".join(f'<rect x="{-r * .17:.1f}" y="{-r * .98:.1f}" width="{r * .34:.1f}" height="{r * .42:.1f}" '
                        f'fill="#6f6496" transform="rotate({a})"/>' for a in (0, 120, 240))
        return (f'<g transform="translate({cx:.1f} {cy:.1f})"><g class="reel" style="animation-duration:{speed}s">'
                f'<circle r="{r:.1f}" fill="#07060d" stroke="#6f6496" stroke-width="1.4"/>{teeth}'
                f'<circle r="{r * .28:.1f}" fill="#07060d"/></g></g>')

    def screw(sx, sy):
        return (f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="2.4" fill="#151029" stroke="#262046" stroke-width=".8"/>'
                f'<path d="M{sx - 1.4:.1f} {sy:.1f}h2.8" stroke="#3a3160" stroke-width=".8"/>')

    label = f"NIGHT TAPES · VOL.{year % 100:02d}"
    if looping:
        # hand-set in config.json "now_looping"; real text, so any script (Cyrillic too) works.
        # A title too long for the label slides side to side, like the long repo names.
        tag = "NOW LOOPING"
        tx0 = x + 30 + ptext_width(tag, .95) + 7  # after the play mark and the tag
        aw = x + 13 + lw - 8 - tx0
        fs = 9.5
        tw = len(looping) * fs * 0.6  # monospace advance
        txt = (f'<text x="{tx0:.1f}" y="{y + 37.4:.1f}" font-family="{MONO}" font-size="{fs}" fill="{SOFT}" '
               f'xml:space="preserve">{esc(looping)}</text>')
        if tw > aw:
            travel = tw - aw
            dur = 2 * (1.8 + travel / 18)
            txt = (f'<clipPath id="loopc"><rect x="{tx0:.1f}" y="{y + 27:.1f}" width="{aw:.1f}" height="14"/></clipPath>'
                   f'<g clip-path="url(#loopc)"><g class="loop" style="--t:-{travel:.1f}px;animation-duration:{dur:.1f}s">{txt}</g></g>')
        second_row = (f'<path d="M{x + 21} {y + 31}v6.6l5.2-3.3z" fill="{PINK}"/>'
                      f'{ptext(tag, x + 30, y + 31, .95, VIOLET)}'
                      + txt)
    else:
        second_row = (ptext("KYRO", x + 21, y + 31, .95, VIOLET)
                      + ptext("SIDE B", x + 13 + lw - 8 - ptext_width("SIDE B", .95), y + 31, .95, MUTED))
    tx, ty = x + w * 0.31, y + h  # bottom head area
    sticker = "DO NOT ERASE"
    sw = ptext_width(sticker, .9) + 10
    return f"""
<g>
<clipPath id="win"><rect x="{wx:.1f}" y="{wy:.1f}" width="{ww:.1f}" height="{wh:.1f}" rx="{wh / 2:.1f}"/></clipPath>
<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#09070f" stroke="#241d3e" stroke-width="1.5"/>
<rect x="{x + 4}" y="{y + 4}" width="{w - 8}" height="{h - 8}" rx="5" stroke="#141026" stroke-width="1"/>
{"".join(f'<path d="M{x + 14} {y + h * .9 - i * 3:.1f}h{w * .14:.1f}M{x + w - 14 - w * .14:.1f} {y + h * .9 - i * 3:.1f}h{w * .14:.1f}" stroke="#16122b" stroke-width="1"/>' for i in range(4))}
{screw(x + 8, y + 8)}{screw(x + w - 8, y + 8)}{screw(x + 8, y + h - 8)}{screw(x + w - 8, y + h - 8)}
<rect x="{x + 13}" y="{y + 11}" width="{lw}" height="{lh:.1f}" rx="2" fill="#100c1d" stroke="#1f1838" stroke-width="1"/>
<rect x="{x + 13}" y="{y + 11 + lh - 7:.1f}" width="{lw}" height="2" fill="{PINK}" opacity=".45"/>
<rect x="{x + 13}" y="{y + 11 + lh - 4:.1f}" width="{lw}" height="1.2" fill="{VIOLET}" opacity=".45"/>
{ptext(label, x + 21, y + 18, 1.15, SOFT)}
{second_row}
<rect x="{wx:.1f}" y="{wy:.1f}" width="{ww:.1f}" height="{wh:.1f}" rx="{wh / 2:.1f}" fill="#040308" stroke="#241d3e" stroke-width="1.2"/>
<g clip-path="url(#win)">
  {pack(lx, lp)}{pack(rx, rp)}
  <path d="M{lx:.1f} {cy + lp:.1f}L{rx:.1f} {cy + rp:.1f}" stroke="#2a2250" stroke-width="1.4"/>
  {hub(lx, 1.5)}{hub(rx, 3.6)}
  <rect class="sheen" x="{wx:.1f}" y="{wy - 10:.1f}" width="14" height="{wh + 20:.1f}" fill="{LAV}" opacity=".09" transform="skewX(-25)"/>
</g>
<path d="M{tx:.1f} {ty}l{w * .04:.1f} -{h * .13:.1f}h{w * .3:.1f}l{w * .04:.1f} {h * .13:.1f}z" fill="#0d0a18" stroke="#241d3e" stroke-width="1.2"/>
<circle cx="{tx + w * .1:.1f}" cy="{ty - h * .065:.1f}" r="2.6" fill="#040308"/><circle cx="{tx + w * .28:.1f}" cy="{ty - h * .065:.1f}" r="2.6" fill="#040308"/>
<rect class="stop" x="{tx + w * .19 - 2:.1f}" y="{ty - h * .08:.1f}" width="4" height="3" fill="{PINK}" opacity=".8"/>
<g transform="translate({x + w - sw - 8:.1f} {y + 2}) rotate(7)"><rect width="{sw:.1f}" height="13" rx="2" fill="#09070f" stroke="{PINK}" stroke-width="1"/>
  {ptext(sticker, 5, 3.4, .9, PINK)}</g>
</g>"""


def footer(now, mobile=False, looping=""):
    """mobile=True: the phone layout (creature scene on top, sign-off and next sighting stacked under it)."""
    W, H = (400, 360) if mobile else (1000, 150)
    stripes = "".join(f'<path d="M{x} 0h18l-10 14h-18z" fill="{"#2b2540" if i % 2 else "#0f0d17"}"/>'
                      for i, x in enumerate(range(-36, 1100, 18)))
    style = """
.tail{animation:tl 3s linear infinite} @keyframes tl{to{transform:translateX(-36px)}}
.fl{animation:fl 3s ease-in-out infinite} @keyframes fl{50%{opacity:.6}}
.stop{animation:st 1.6s steps(1) infinite} @keyframes st{50%{opacity:.25}}
.reel{animation:spin linear infinite} @keyframes spin{to{transform:rotate(360deg)}}
.loop{animation:lp ease-in-out infinite} @keyframes lp{0%,18%{transform:translateX(0)}50%,68%{transform:translateX(var(--t))}100%{transform:translateX(0)}}
.sheen{animation:sh 7s ease-in-out infinite} @keyframes sh{0%,55%{transform:skewX(-25deg) translateX(-40px)}85%,100%{transform:skewX(-25deg) translateX(220px)}}
.pos,.vis,.lid,.pup,.wide,.flash,.ra,.rb,.baby{animation-duration:16s;animation-iteration-count:infinite}
.pos{animation-name:pos;animation-timing-function:linear}
@keyframes pos{0%,45.9%{transform:translate(0,0)}46%,73.9%{transform:translate(58px,-17px)}74%,100%{transform:translate(0,0)}}
.vis{animation-name:vis;animation-timing-function:steps(1)}
@keyframes vis{0%{opacity:1}36%{opacity:0}46%{opacity:1}72%{opacity:0}74%{opacity:1}}
.lid{animation-name:lid;animation-timing-function:linear;transform-box:fill-box;transform-origin:center}
@keyframes lid{0%,19%,21.2%,23.5%{transform:scaleY(1)}20%,20.4%{transform:scaleY(.08)}24.5%,34%{transform:scaleY(.42)}
  35.5%{transform:scaleY(.08)}46%,47%{transform:scaleY(.08)}47.6%,48.6%{transform:scaleY(1)}49%{transform:scaleY(.08)}49.6%,87%{transform:scaleY(1)}
  88%,88.4%{transform:scaleY(.08)}89.2%,100%{transform:scaleY(1)}}
.pup{animation-name:pup;animation-timing-function:ease-in-out}
@keyframes pup{0%,4%{transform:translateX(0)}8%,17%{transform:translateX(4px)}22%,34%{transform:translateX(0)}
  51%,57%{transform:translateX(-4px)}61%,69%{transform:translateX(4px)}74%,100%{transform:translateX(0)}}
.wide{animation-name:wide;animation-timing-function:ease-out;transform-box:fill-box;transform-origin:center}
@keyframes wide{0%,73.9%{transform:scale(1)}74%{transform:scale(1.35)}80%,100%{transform:scale(1)}}
.flash{opacity:0;animation-name:fla;animation-timing-function:ease-out}
@keyframes fla{0%,73.9%{opacity:0}74%{opacity:.55}77%,100%{opacity:0}}
.ra,.rb{animation-timing-function:steps(1)}
.ra{animation-name:ra} @keyframes ra{0%,35%,41%,72%,75%,100%{transform:translateX(0)}36%,38%,40%,73%{transform:translateX(3px)}37%,39%,74%{transform:translateX(-3px)}}
.rb{animation-name:rb} @keyframes rb{0%,41%,47%,70%,74%,100%{transform:translateX(0)}42%,44%,46%,71%{transform:translateX(-3px)}43%,45%,72%{transform:translateX(3px)}}
.baby{opacity:0;animation-name:baby;animation-timing-function:steps(1)}
@keyframes baby{0%,57%{opacity:0}58%{opacity:.7}62%{opacity:0}62.6%{opacity:.7}66%,100%{opacity:0}}
"""
    defs = ('<filter id="shine" x="-2" y="-2" width="5" height="5"><feGaussianBlur stdDeviation="5" result="b"/>'
            '<feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            f'<radialGradient id="dark" cx="130" cy="84" r="150" gradientUnits="userSpaceOnUse">'
            f'<stop offset="0" stop-color="#1a1036"/><stop offset="1" stop-color="{BG}" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="flashg" cx="140" cy="75" r="170" gradientUnits="userSpaceOnUse">'
            f'<stop offset="0" stop-color="{LAV}" stop-opacity=".55"/><stop offset="1" stop-color="{LAV}" stop-opacity="0"/></radialGradient>'
            f'<linearGradient id="fadeB" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BG}" stop-opacity="0"/>'
            f'<stop offset="1" stop-color="{BG}"/></linearGradient>'
            f'<clipPath id="c"><rect width="{W}" height="{H}" rx="22"/></clipPath>' + SCANLINES)

    def bracket(x, y, sx, sy, L=12):
        return f'<path d="M{x} {y + sy * L}V{y}H{x + sx * L}" stroke="{LAV}" stroke-opacity=".55" stroke-width="1.5"/>'

    def eyes(cx, cy, r=10, ry=6, op=1.0):
        pair = "".join(f'<ellipse cx="{x}" cy="{cy}" rx="{r}" ry="{ry}" fill="{LAV}"/>' for x in (cx - 22, cx + 22))
        pupils = "".join(f'<ellipse cx="{x}" cy="{cy}" rx="{r * .26:.1f}" ry="{ry * .75:.1f}" fill="#2a1a5c"/>' for x in (cx - 22, cx + 22))
        return (f'<g class="wide"><g class="lid"><g class="fl" filter="url(#shine)" opacity="{op}">{pair}</g>'
                f'<g class="pup">{pupils}</g></g></g>')

    if mobile:
        tape = cassette(70, 240, 260, 96, kyiv_time(now).year, looping)
        text = f"""
{ptext("SEE YOU AFTER DARK.", 24, 164, 2.4, TEXT)}
<text x="24" y="206" font-family="{MONO}" font-size="11" fill="{MUTED}">transmission ends · kyiv, ua · 50.45°N 30.52°E</text>
<rect class="stop" x="24" y="216" width="7" height="7" fill="{PINK}"/>
{ptext("END OF TAPE", 37, 216.5, 1.1, SOFT)}"""
    else:
        tape = cassette(700, 20, 258, 110, kyiv_time(now).year, looping)
        text = f"""
{ptext("SEE YOU AFTER DARK.", 262, 50, 2.6, TEXT)}
<text x="262" y="100" font-family="{MONO}" font-size="14" fill="{MUTED}">transmission ends · kyiv, ua · 50.45°N 30.52°E</text>
<rect class="stop" x="262" y="117" width="8" height="8" fill="{PINK}"/>
{ptext("END OF TAPE", 278, 117.5, 1.2, SOFT)}"""
    body = f"""
<g clip-path="url(#c)">
<rect width="{W}" height="{H}" fill="{BG}"/>
<rect width="{W}" height="{H}" fill="url(#dark)"/>
<rect class="flash" width="300" height="{H}" fill="url(#flashg)"/>
<g class="baby" filter="url(#shine)"><circle cx="46" cy="104" r="2.6" fill="{LAV}"/><circle cx="57" cy="104" r="2.6" fill="{LAV}"/></g>
<g class="pos"><g class="vis">{eyes(130, 80)}</g></g>
{brush(W, 150)}
{f'<rect y="118" width="{W}" height="34" fill="url(#fadeB)"/><rect y="151" width="{W}" height="{H - 151}" fill="{BG}"/>' if mobile else ""}
<g class="tail">{stripes}</g>
<rect width="{W}" height="{H}" fill="url(#scan)"/>
</g>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="21.25" stroke="{LINE}" stroke-width="1.5"/>

{text}

{tape}"""
    return svg(W, H, body, style, defs)

