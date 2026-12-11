"""What each trail cam has caught.

Rule: never a wrong picture.
  1. A repo topic `stash-<icon>` (e.g. stash-book) or config.json "subjects": {"repo": "book"} sets it.
  2. A specific pictogram only on a confident match: the keyword is in the repo name, or the
     description and topics hit at least twice.
  3. Otherwise None: the feed shows the repo's generated relic, a mysterious artifact that can't mismatch.
Tones: 1 dark, 2 mid, 3 light, E glowing (blinks). An outline is added automatically.
"""

ICONS = {
    "book": [  # dictionaries, language tech
        ".2222..2222.", "233332233332", "231132231132", "233332233332", "231132231132",
        "233332233332", "231132231132", "233332233332", ".1111111111.", "..11111111.."],
    "scissors": [  # cutting tools, sprites, images
        "2.........2.", "32.......23.", ".32.....23..", "..32...23...", "...32.23....", "....323.....",
        "....2E2.....", "...3...3....", "..111.111...", ".1...1...1..", ".1...1...1..", "..111.111..."],
    "ship": [  # space games
        ".....33.....", "....3223....", "....2EE2....", "...322223...", "...222222...", "..32222223..",
        ".3221111223.", "322111111223", "22.111111.22", "2..1....1..2", "...E....E..."],
    "jar": [  # simulations, terrariums, living things
        "...111111...", "...222222...", "..2......2..", ".2...3....2.", ".2..323...2.", ".2...3.3..2.",
        ".2.3.3323.2.", ".2.323.3..2.", ".2..3.3.E.2.", ".2111111112.", ".2111111112.", "..22222222.."],
    "chart": [  # trackers, dashboards, data viz
        "..........3E", "2...........", "2.......32..", "2.......32..", "2....32.32..", "2....32.32..",
        "2.32.32.32..", "2.32.32.32..", "2.32.32.32..", "222222222222"],
    "blocks": [  # blockchain
        "2222........", "23E2........", "2332........", "2222........", "....2222....", "....23E2....",
        "....2332....", "....2222....", "........2222", "........23E2", "........2332", "........2222"],
    "rack": [  # high-performance computing, servers
        ".2222222222.", ".2111111E12.", ".2333333332.", ".2111111E12.", ".2333333332.", ".21111E1112.",
        ".2333333332.", ".2111111E12.", ".2222222222.", "..2......2.."],
    "graph": [  # semantic web, knowledge graphs
        ".....33.....", ".....3E.....", "....1..1....", "...1....1...", "33.1....1.33", "3E1..22..1E3",
        "33..1221..33", "...1....1...", "....1..1....", ".....33.....", ".....3E....."],
    "devices": [  # cross-platform, mobile
        "22222222....", "21111112....", "21333312.222", "21333312.212", "21333312.232", "21111112.232",
        "22222222.212", "...22....2E2", "..2222...222"],
    "notebook": [  # sketchbooks, notes, experiments
        ".1.1.1.1.1..", "2222222222..", "2333333332..", "2311111132..", "2333333332..", "2311113332..",
        "2333333332..", "2311111132..", "2333333332..", "2222222222.."],
}

RULES = [  # icon -> keywords; ties go to the earlier (more specific) rule
    ("blocks", ("blockchain", "crypto", "ledger", "web3", "smart contract")),
    ("rack", ("high-performance", "hpc", "parallel", "cluster", "cuda", "mpi", "server")),
    ("graph", ("semantic", "rdf", "ontology", "knowledge graph", "sparql")),
    ("devices", ("cross-platform", "mobile", "xamarin", "maui", "android", "ios")),
    ("book", ("dictionary", "nlp", "morpholog", "lexic", "linguist", "language")),
    ("scissors", ("sprite", "sticker", "image", "crop")),
    ("ship", ("space", "spaceship", "galaxy", "asteroid", "shooter", "starship")),
    ("jar", ("terrarium", "simulation", "ecosystem", "creature", "plant")),
    ("chart", ("tracker", "dashboard", "metric", "visualiz", "chart", "analytics")),
    ("notebook", ("sketchbook", "notes", "playground", "experiment")),
]
CONFIDENT = 2  # a keyword in the name scores 3, each hit in description/topics scores 1


def score(repo, words):
    name = repo["name"].lower()
    rest = " ".join([repo.get("description") or "", " ".join(repo.get("topics") or [])]).lower()
    return sum(3 * (w in name or w.replace(" ", "-") in name) + (w in rest) for w in words)


def pick(repo, overrides=None):
    """Pictogram name, or None when the repo should show its relic."""
    for t in repo.get("topics") or []:
        if t.startswith("stash-") and t[6:] in ICONS:
            return t[6:]
    if (overrides or {}).get(repo["name"]) in ICONS:
        return overrides[repo["name"]]
    best, best_score = None, 0
    for icon, words in RULES:
        sc = score(repo, words)
        if icon == "notebook":  # generic: loses to any confident specific match
            sc = min(sc, CONFIDENT)
        if sc > best_score:
            best, best_score = icon, sc
    return best if best_score >= CONFIDENT else None


def icon_cells(icon):
    """Pictogram as cells on a 14x14 grid (outline included)."""
    rows = ICONS[icon]
    oy = (12 - len(rows)) // 2
    body = {}
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                body[(x, y + oy)] = "E" if ch == "E" else int(ch)
    cells = dict(body)
    for x, y in body:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            p = (x + dx, y + dy)
            if p not in body:
                cells[p] = "O"
    return cells


# night-vision tint per language, all inside the banner's purple family
TINTS = {
    "violet":  {1: "#2e1a6e", 2: "#7d52f0", 3: "#d9c8ff"},
    "blue":    {1: "#1b2163", 2: "#5568ee", 3: "#cdd6ff"},
    "magenta": {1: "#3d155f", 2: "#b04fe0", 3: "#f1d2ff"},
}
LANG_TINT = {"Python": "blue", "Jupyter Notebook": "blue", "Go": "blue", "Rust": "blue",
             "JavaScript": "magenta", "TypeScript": "magenta", "HTML": "magenta", "CSS": "magenta", "Vue": "magenta"}


def tint(repo):
    return TINTS[LANG_TINT.get(repo.get("language") or "", "violet")]
