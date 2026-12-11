"""Shared pixel-art helpers for the kyrofuori profile assets: palette, 5x7 pixel font, SVG wrapper.
Used by build.py (static banner, run locally) and stash.py (auto-generated stash, run by GitHub Actions).
"""

# ── palette ───────────────────────────────────────────────────────────────
BG, PANEL, LINE = "#07060c", "#0c0a14", "#221c35"
TEXT, MUTED, SOFT = "#ece7fb", "#7f779e", "#b3abcf"
VIOLET, LAV, DEEP = "#8b5cff", "#d9c8ff", "#341c78"
CYAN, PINK = "#3df0ff", "#ff3d9a"
MONO = "ui-monospace,'SF Mono','JetBrains Mono','Cascadia Code',Consolas,'DejaVu Sans Mono',monospace"

# ── 5x7 pixel font ────────────────────────────────────────────────────────
F = {
 "A":".###.|#...#|#...#|#####|#...#|#...#|#...#", "B":"####.|#...#|#...#|####.|#...#|#...#|####.",
 "C":".###.|#...#|#....|#....|#....|#...#|.###.", "D":"####.|#...#|#...#|#...#|#...#|#...#|####.",
 "E":"#####|#....|#....|####.|#....|#....|#####", "F":"#####|#....|#....|####.|#....|#....|#....",
 "G":".###.|#...#|#....|#.###|#...#|#...#|.####", "H":"#...#|#...#|#...#|#####|#...#|#...#|#...#",
 "I":".###.|..#..|..#..|..#..|..#..|..#..|.###.", "J":"..###|...#.|...#.|...#.|...#.|#..#.|.##..",
 "K":"#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#", "L":"#....|#....|#....|#....|#....|#....|#####",
 "M":"#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#", "N":"#...#|#...#|##..#|#.#.#|#..##|#...#|#...#",
 "O":".###.|#...#|#...#|#...#|#...#|#...#|.###.", "P":"####.|#...#|#...#|####.|#....|#....|#....",
 "Q":".###.|#...#|#...#|#...#|#.#.#|#..#.|.##.#", "R":"####.|#...#|#...#|####.|#.#..|#..#.|#...#",
 "S":".####|#....|#....|.###.|....#|....#|####.", "T":"#####|..#..|..#..|..#..|..#..|..#..|..#..",
 "U":"#...#|#...#|#...#|#...#|#...#|#...#|.###.", "V":"#...#|#...#|#...#|#...#|#...#|.#.#.|..#..",
 "W":"#...#|#...#|#...#|#.#.#|#.#.#|#.#.#|.#.#.", "X":"#...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#",
 "Y":"#...#|#...#|.#.#.|..#..|..#..|..#..|..#..", "Z":"#####|....#|...#.|..#..|.#...|#....|#####",
 "0":".###.|#...#|#..##|#.#.#|##..#|#...#|.###.", "1":"..#..|.##..|..#..|..#..|..#..|..#..|.###.",
 "2":".###.|#...#|....#|...#.|..#..|.#...|#####", "3":"#####|...#.|..#..|...#.|....#|#...#|.###.",
 "4":"...#.|..##.|.#.#.|#..#.|#####|...#.|...#.", "5":"#####|#....|####.|....#|....#|#...#|.###.",
 "6":"..##.|.#...|#....|####.|#...#|#...#|.###.", "7":"#####|....#|...#.|..#..|.#...|.#...|.#...",
 "8":".###.|#...#|#...#|.###.|#...#|#...#|.###.", "9":".###.|#...#|#...#|.####|....#|...#.|.##..",
 " ":".....|.....|.....|.....|.....|.....|.....", "-":".....|.....|.....|#####|.....|.....|.....",
 "/":"....#|....#|...#.|..#..|.#...|#....|#....", ".":".....|.....|.....|.....|.....|.##..|.##..",
 ":":".....|.##..|.##..|.....|.##..|.##..|.....", "_":".....|.....|.....|.....|.....|.....|#####",
 ">":"#....|.#...|..#..|...#.|..#..|.#...|#....", "#":".#.#.|#####|.#.#.|.#.#.|.#.#.|#####|.#.#.",
 "+":".....|..#..|..#..|#####|..#..|..#..|.....", "'":"..#..|..#..|.....|.....|.....|.....|.....",
 "→":".....|..#..|...#.|#####|...#.|..#..|.....", "·":".....|.....|.....|..#..|.....|.....|.....",
}
GLYPHS = {k: [r for r in v.split("|")] for k, v in F.items()}


def ptext_width(s, px, track=1):
    return len(s) * (5 + track) * px - track * px


def ptext(s, x, y, px, fill, track=1, gap=0.0, extra=""):
    """Pixel text as one <path>. gap>0 leaves a hairline between pixels (LED look)."""
    d = []
    cx = x
    for ch in s.upper():
        g = GLYPHS.get(ch, GLYPHS[" "])
        for r, row in enumerate(g):
            c = 0
            while c < 5:
                if row[c] == "#":
                    s0 = c
                    while c < 5 and row[c] == "#":
                        c += 1
                    w = (c - s0) * px - gap
                    d.append(f"M{cx + s0*px:.2f} {y + r*px:.2f}h{w:.2f}v{px-gap:.2f}h{-w:.2f}z")
                else:
                    c += 1
        cx += (5 + track) * px
    return f'<path d="{"".join(d)}" fill="{fill}" {extra}/>'


def pixel_cells(s, px, track=1):
    """List of (x, y) pixel origins for text, used for per-pixel effects."""
    cells, cx = [], 0
    for ch in s.upper():
        for r, row in enumerate(GLYPHS.get(ch, GLYPHS[" "])):
            for c, v in enumerate(row):
                if v == "#":
                    cells.append((cx + c * px, r * px))
        cx += (5 + track) * px
    return cells


def svg(w, h, body, style="", defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'fill="none">\n<style>{style}</style>\n<defs>{defs}</defs>\n{body}\n</svg>\n')


GLYPHS.update({k: v.split("|") for k, v in {
 "★": "..#..|..#..|#####|.###.|.#.#.|#...#|.....", "●": ".....|.###.|#####|#####|#####|.###.|.....",
 "%": "##..#|##..#|...#.|..#..|.#...|#..##|#..##", "(": "...#.|..#..|.#...|.#...|.#...|..#..|...#.",
 ")": ".#...|..#..|...#.|...#.|...#.|..#..|.#...", "!": "..#..|..#..|..#..|..#..|..#..|.....|..#..",
 "?": ".###.|#...#|....#|...#.|..#..|.....|..#..", ",": ".....|.....|.....|.....|.##..|..#..|.#...",
}.items()})


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")

SCANLINES = ('<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse">'
             '<rect width="4" height="1.3" fill="#000" opacity=".35"/></pattern>')
GRAIN = ('<filter id="grain" x="0" y="0" width="100%" height="100%">'
         '<feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="7"/>'
         '<feColorMatrix values="0 0 0 0 .8  0 0 0 0 .7  0 0 0 0 1  0 0 0 .9 0"/></filter>')
GLOW = ('<filter id="glow" x="-200%" y="-200%" width="500%" height="500%">'
        '<feGaussianBlur stdDeviation="4" result="b"/><feMerge><feMergeNode in="b"/>'
        '<feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')




# ── pixel raccoon ─────────────────────────────────────────────────────────
RACCOON = [
    "..KK........KK..", ".KGGK......KGGK.", ".KGPGKKKKKKGPGK.", ".KGGGGGGGGGGGGK.",
    "KGGWWWGGGGWWWGGK", "KGWWWWWGGWWWWWGK", "KMMMMMMWWMMMMMMK", "KMMEMMMWWMMMEMMK",
    "KGMMMMGWWGMMMMGK", ".KGGGGWWWWGGGGK.", "..KGGWWNNWWGGK..", "...KKWWWWWWKK...",
    ".....KKKKKK.....",
]
RCOL = {"K": "#2a2440", "G": "#7a7394", "P": VIOLET, "W": "#e9e4f7", "M": "#030206", "N": "#0b0a10", "E": LAV}


def raccoon(x, y, px, blink=True):
    parts = []
    for key, col in RCOL.items():
        d = "".join(f"M{c} {r}h1v1h-1z" for r, row in enumerate(RACCOON) for c, v in enumerate(row) if v == key)
        cls = ' class="blink"' if key == "E" and blink else ""
        f = ' filter="url(#eyeglow)"' if key == "E" else ""
        parts.append(f'<path{cls}{f} d="{d}" fill="{col}"/>')
    return f'<g transform="translate({x} {y}) scale({px})" shape-rendering="crispEdges">{"".join(parts)}</g>'
