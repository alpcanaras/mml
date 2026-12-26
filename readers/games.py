"""One reader per game: screenshot (RGB array) -> puzzle in the same format as puzzles/*.json.
Each reader also returns the board geometry, so moves can be turned into screen positions."""
import math

import cv2
import numpy as np

from .common import FIX_DIGITS, cell_rect, crop, find_board, grid_size, inside_frame, ocr_slots


def _hsv(rgb):
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)


# ---------------------------------------------------------------- Tango
def tango_sign(g, cell):
    """The sign on the edge between two cells, from a grey patch around it: 'x', '=' or None.
    A cross is darkest in its middle, an '=' has its gap there. Everything is measured against the
    paper and the sign's own darkest pixel, because in a small picture that gap is only grey."""
    ink = np.percentile(g, 90) - g.astype(np.float32)
    if (ink > 50).mean() < 0.04:
        return None                                       # plain line, no sign
    ys, xs = np.nonzero(ink > 0.5 * ink.max())
    cy, cx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2
    r = int(0.012 * cell)
    middle = ink[int(np.floor(cy - r)):int(np.ceil(cy + r)) + 1, int(np.floor(cx - r)):int(np.ceil(cx + r)) + 1]
    return "x" if middle.mean() > 0.5 * ink.max() else "="


def read_tango(rgb):
    n = 6
    box = find_board(rgb)
    grid = []
    for r in range(n):
        row = ""
        for c in range(n):
            hsv = _hsv(crop(rgb, cell_rect(box, n, r, c, inset=0.3)))
            sat = hsv[:, :, 1] > 90
            if sat.mean() < 0.05:
                row += "."
            else:
                hue = hsv[:, :, 0][sat].mean()            # OpenCV hue 0-180
                row += "S" if hue < 45 else "M"           # sun ~19 (orange), moon ~107 (blue)
        grid.append(row)

    x, y, w, h = box
    cell = w / n
    half = max(6, int(cell * 0.14))
    constraints = []
    for r in range(n):
        for c in range(n):
            for dr, dc in ((0, 1), (1, 0)):
                r2, c2 = r + dr, c + dc
                if r2 >= n or c2 >= n:
                    continue
                cx = int(x + (c + 0.5 + 0.5 * dc) * cell)    # midpoint of the shared edge
                cy = int(y + (r + 0.5 + 0.5 * dr) * cell)
                sign = tango_sign(cv2.cvtColor(rgb[cy - half:cy + half + 1, cx - half:cx + half + 1],
                                               cv2.COLOR_RGB2GRAY), cell)
                if sign:
                    constraints.append([r, c, r2, c2, sign])
    return {"game": "tango", "grid": grid, "constraints": constraints}, {"box": box, "n": n}


# ---------------------------------------------------------------- Mini Sudoku
def read_minisudoku(rgb):
    n = 6
    box = find_board(rgb)
    rects = [cell_rect(box, n, r, c, inset=0.18) for r in range(n) for c in range(n)]
    texts = ocr_slots(rgb, rects, mode="digit")
    grid = []
    for r in range(n):
        row = ""
        for c in range(n):
            t = texts[r * n + c]
            g = cv2.cvtColor(crop(rgb, rects[r * n + c]), cv2.COLOR_RGB2GRAY)
            given = g.min() < 90                       # givens are black, own entries grey
            row += t[0] if (t[:1].isdigit() and given and t[0] in "123456") else "."
        grid.append(row)
    return {"game": "minisudoku", "grid": grid}, {"box": box, "n": n}


# ---------------------------------------------------------------- Zip
def read_zip(rgb):
    box = find_board(rgb)
    n = grid_size(rgb, box, lo=4, hi=10)
    dots, rects = [], []
    for r in range(n):
        for c in range(n):
            g = cv2.cvtColor(crop(rgb, cell_rect(box, n, r, c, inset=0.3)), cv2.COLOR_RGB2GRAY)
            if (g < 60).mean() > 0.3:                 # black circle with a number
                dots.append((r, c))
                # Read inside the circle itself: the circle has a fixed size on screen, so on a
                # small board (big cells) a crop sized by the cell would reach past its edge.
                # The circle is the biggest dark blob whose box holds the cell centre; wall bars
                # near the cell are separate blobs and are left out.
                cx, cy, cw, ch = cell_rect(box, n, r, c, inset=0.05)
                dark = (cv2.cvtColor(crop(rgb, (cx, cy, cw, ch)), cv2.COLOR_RGB2GRAY) < 60).astype(np.uint8)
                k, _, stats, _ = cv2.connectedComponentsWithStats(dark)
                best = max((s for s in stats[1:k] if s[0] <= cw / 2 <= s[0] + s[2] and s[1] <= ch / 2 <= s[1] + s[3]),
                           key=lambda s: s[4])
                bx, by, bw, bh = best[:4]
                d = min(bw, bh)
                mx, my = cx + bx + bw // 2, cy + by + bh // 2
                half = int(0.34 * d)
                rects.append((mx - half, my - half, 2 * half, 2 * half))
    texts = ocr_slots(rgb, rects, invert=True, mode="digits")
    # bonus puzzles hide some numbers behind a "?"; a number that could not be read is treated the same
    numbers = [[r, c, int(t) if t.isdigit() else "?"] for (r, c), t in zip(dots, texts)]

    # walls: a thick black bar on an edge between two cells (grey level about 10; plain lines are 135-160)
    x, y, w, h = box
    cell = w / n
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    near = max(1, round(0.02 * cell))
    walls = []
    for r in range(n):
        for c in range(n):
            for dr, dc in ((0, 1), (1, 0)):
                r2, c2 = r + dr, c + dc
                if r2 >= n or c2 >= n:
                    continue
                if dc:      # vertical edge: thin vertical strip, darkest pixel of each row
                    ex = round(x + (c + 1) * cell)
                    across = gray[int(y + (r + 0.25) * cell):int(y + (r + 0.75) * cell),
                                  ex - near:ex + near + 1].min(axis=1)
                else:
                    ey = round(y + (r + 1) * cell)
                    across = gray[ey - near:ey + near + 1,
                                  int(x + (c + 0.25) * cell):int(x + (c + 0.75) * cell)].min(axis=0)
                if (across < 80).mean() > 0.6:
                    walls.append([r, c, r2, c2])
    return {"game": "zip", "rows": n, "cols": n, "numbers": numbers, "walls": walls}, {"box": box, "n": n}


# ---------------------------------------------------------------- Patches
def size_number(icon, n, board_w):
    """Where the white size number is inside a clue's icon: (x, y, w, h), or None without one.
    White is the only colour with no dark channel. The cut-off lies halfway between the icon and
    the brightest spot in its middle: in a small picture the thin digits are far from pure white."""
    low = icon.min(axis=2).astype(np.float32)
    h, w = low.shape
    heart = low[int(0.15 * h):int(0.85 * h) + 1, int(0.1 * w):int(0.9 * w) + 1]
    paint, top = np.percentile(heart, 30), heart.max()
    if top - paint < 60:
        return None
    white = (low > (paint + top) / 2).astype(np.uint8)
    # keep only white blobs that don't touch the crop's edge: the background showing
    # through the 'any' icon's notched corners is white too, and widening the crop
    # to include it pulls the dashed outline in (read as an extra '1')
    k, lab, st, _ = cv2.connectedComponentsWithStats(white)
    keep = [i for i in range(1, k) if st[i, 0] > 0 and st[i, 1] > 0
            and st[i, 0] + st[i, 2] < w and st[i, 1] + st[i, 3] < h]
    white = np.isin(lab, keep)
    if white.mean() <= 0.03:
        return None
    ys, xs = np.nonzero(white)
    m = max(1, round(0.027 * board_w / n))
    return xs.min() - m, ys.min() - m, xs.max() - xs.min() + 2 * m + 1, ys.max() - ys.min() + 2 * m + 1


def read_patches(rgb):
    box = find_board(rgb)
    n = grid_size(rgb, box, lo=4, hi=10, need=0.25)
    clues, rects, numbered = [], [], []
    for r in range(n):
        for c in range(n):
            rect = cell_rect(box, n, r, c, inset=0.03)
            hsv = _hsv(crop(rgb, rect))
            # the board itself has no colour at all (0), the palest clue so far, a grey-brown
            # one on 2026-12-19, only 28-54 out of 255: a cut-off of 60 missed it
            sat = hsv[:, :, 1]
            m = sat > 15
            if m.mean() < 0.05:
                continue
            # Cut the icon out where its colour drops to half, and keep only the biggest piece: in
            # small or compressed pictures the colour bleeds over the edge, and a square then
            # looks notched (20 of 106 clues at 296 pixels wide, none this way).
            m = sat > max(15, np.percentile(sat[m], 75) / 2)
            _, piece, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
            m = piece == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
            ys, xs = np.nonzero(m)
            bw, bh = xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
            # fill the outline first: a white size number is not a notch in the shape
            outline, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            solid = cv2.drawContours(np.zeros(m.shape, np.uint8), outline, -1, 1, cv2.FILLED)
            aspect, fill = bw / bh, solid.sum() / (bw * bh)
            if aspect > 1.25:
                shape = "wide"
            elif aspect < 0.8:
                shape = "tall"
            else:
                shape = "square" if fill > 0.91 else "any"   # 'any' has notched corners: 0.73-0.87, square 0.94+
            clue = {"cell": [r, c], "shape": shape, "size": None}
            clues.append(clue)
            # A size number is drawn in white inside the shape. Look a little inside the edge, clear of
            # the notched corners of 'any'; the thin side of a wide or tall icon has less room.
            X, Y = rect[0] + xs.min(), rect[1] + ys.min()
            thin = max(1, int(0.045 * box[2] / n))
            mx = thin if shape == "tall" else max(1, int(0.15 * bw))
            my = thin if shape == "wide" else max(1, int(0.15 * bh))
            inner = (X + mx, Y + my, max(1, bw - 2 * mx), max(1, bh - 2 * my))
            size = size_number(crop(rgb, inner), n, box[2])
            if size is not None:
                rects.append((inner[0] + size[0], inner[1] + size[1], size[2], size[3]))
                numbered.append(clue)
    texts = ocr_slots(rgb, rects, invert=True, mode="digits") if rects else []
    for cl, t in zip(numbered, texts):
        if t.isdigit():
            cl["size"] = int(t)
    return {"game": "patches", "rows": n, "cols": n, "clues": clues}, {"box": box, "n": n}


# ---------------------------------------------------------------- Wend
def wend_lengths(rgb, box):
    """Word lengths: rows of small grey slots below the board. They always sit at the same place
    (measured on ten boards, in board widths): first slot 0.0105 left of the inner frame and 0.134
    below it, one every 0.06. So the middle of each place is looked at, which works in any picture size."""
    x, y, w, h = box
    g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    half = max(1, round(0.012 * w))
    paper = np.median(g[y + h + int(0.13 * w):y + h + int(0.45 * w), x:x + w])

    def slot(i, j):
        cx, cy = round(x + (0.0170 + 0.06 * j) * w), round(y + h + (0.1615 + 0.06 * i) * w)
        patch = g[cy - half:cy + half + 1, cx - half:cx + half + 1]
        return patch.size > 0 and 10 < paper - np.median(patch) < 50

    lengths = []
    while len(lengths) < 12 and slot(len(lengths), 0):
        i = len(lengths)
        lengths.append(next((j for j in range(1, 17) if not slot(i, j)), 17))
    return lengths or wend_slots(rgb, box)


def wend_slots(rgb, box):
    """The same, by looking for the slots wherever they are: for a layout that has changed."""
    x, y, w, h = box
    H = rgb.shape[0]
    area = rgb[y + h + 20:min(H, y + h + int(0.45 * h))]
    g = cv2.cvtColor(area, cv2.COLOR_RGB2GRAY)
    m = ((g > 200) & (g < 240)).astype(np.uint8)
    _, _, stats, _ = cv2.connectedComponentsWithStats(m)
    slot = 0.035 * w
    boxes = [s for s in stats[1:] if slot < s[2] < 3 * slot and slot < s[3] < 3 * slot and 0.7 < s[2] / s[3] < 1.4]
    # group slots into rows: a new row starts where the next slot's centre is half a slot lower
    lengths, last = [], None
    for bx, by, bw, bh, _ in sorted(boxes, key=lambda s: s[1] + s[3] / 2):
        cy = by + bh / 2
        if last is None or cy - last > bh / 2:
            lengths.append(0)
        lengths[-1] += 1
        last = cy
    return lengths


def read_wend(rgb):
    box = inside_frame(rgb, find_board(rgb))
    n = grid_size(rgb, box, lo=4, hi=9, need=0.2)
    walls, rects, cells = set(), [], []
    for r in range(n):
        for c in range(n):
            g = cv2.cvtColor(crop(rgb, cell_rect(box, n, r, c, inset=0.2)), cv2.COLOR_RGB2GRAY)
            if 140 < np.median(g) < 215:              # grey filled cell = wall
                walls.add((r, c))
            else:
                cells.append((r, c))
                rects.append(cell_rect(box, n, r, c, inset=0.22))
    texts = ocr_slots(rgb, rects, mode="letters")
    letters = {cell: (t[:1] if t[:1].isalpha() else "?") for cell, t in zip(cells, texts)}
    grid = ["".join("#" if (r, c) in walls else letters[(r, c)] for c in range(n)) for r in range(n)]

    lengths = wend_lengths(rgb, box)
    return {"game": "wend", "grid": grid, "lengths": lengths}, {"box": box, "n": n}


# ---------------------------------------------------------------- Sumbreak
def _clusters(values, tol):
    values = sorted(values)
    groups = [[values[0]]]
    for v in values[1:]:
        if v - groups[-1][-1] > tol:
            groups.append([v])
        else:
            groups[-1].append(v)
    return [sum(gr) / len(gr) for gr in groups]


# Look-alike characters the text reader returns for the wildcard signs. On 2026-12-16 it read
# the "×4" tile as the Cyrillic letter "х4", which looks the same but is a different character.
_SUMBREAK_SIGNS = str.maketrans({
    "×": "x", "X": "x", "х": "x", "Х": "x", "χ": "x", "✕": "x", "✖": "x", "*": "x",
    "÷": "/", "−": "-", "–": "-", "—": "-", "＋": "+",
    **FIX_DIGITS,            # 'B' for an 8 in small pictures (2026-12-25)
})


def sumbreak_value(text):
    """Text read from one tile -> a number, a wildcard like 'x4', or '?text' if unreadable."""
    t = text.translate(_SUMBREAK_SIGNS).replace(" ", "")
    ops = [ch for ch in t if ch in "x+-/"]
    if len(ops) == 1 and t.replace(ops[0], "").isdigit():
        t = ops[0] + t.replace(ops[0], "")        # '2x' and 'x2' both mean multiply by 2
    if t.isdigit():
        return int(t)
    if t[:1] in "x+-/" and t[1:].isdigit():
        return t
    return "?" + t


def sumbreak_tiles(rgb):
    """Every tile on the screen: (centre x, centre y, width, height)."""
    H, W = rgb.shape[:2]
    top, bottom = int(0.15 * H), int(0.72 * H)      # a board with 3 columns has bigger gaps and reaches 0.69
    hsv = _hsv(rgb[top:bottom])
    m = ((hsv[:, :, 1] > 50) & (hsv[:, :, 2] > 120)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    k, _, stats, cents = cv2.connectedComponentsWithStats(m)
    return [(cents[i][0], cents[i][1] + top, stats[i][2], stats[i][3])
            for i in range(1, k) if stats[i][4] > 0.004 * W * W]


def tile_text(tile):
    """The middle of a tile, where its number is."""
    cx, cy, w, h = tile
    return int(cx - 0.3 * w), int(cy - 0.3 * h), int(0.6 * w), int(0.6 * h)


def tile_colour(rgb, tile):
    """The colour of a tile, taken above its text."""
    cx, cy, _, h = tile
    return np.median(rgb[int(cy - 0.4 * h):int(cy - 0.3 * h) + 1, int(cx) - 2:int(cx) + 3], axis=(0, 1))


def is_special(rgb, tile):
    """Wildcards are purple (hue 135-140 on 7 boards); numbers go from violet-blue (1) to orange, 119 at most."""
    colour = tile_colour(rgb, tile).astype(np.uint8).reshape(1, 1, 3)
    return 127 < _hsv(colour)[0, 0, 0] < 155


def circle_size(rgb, tile):
    """Diameter of a tile from its soft area: a pixel on the edge counts for the part of it that has
    the tile's colour. Counting whole pixels is off by up to a third of a doubling in a picture
    296 pixels wide; this is not, and blur does not change it."""
    cx, cy, w, h = tile
    m = 0.08 * w + 2
    skip = max(1, int(w // 40))                               # big tiles: every few pixels is enough
    part = rgb[max(0, int(cy - h / 2 - m)):int(cy + h / 2 + m) + 1:skip,
               max(0, int(cx - w / 2 - m)):int(cx + w / 2 + m) + 1:skip].astype(np.float32)
    paper = np.median(np.concatenate([part[0], part[-1], part[:, 0], part[:, -1]]), axis=0)
    ink = tile_colour(rgb, tile) - paper
    share = np.clip((part - paper) @ ink / max(1.0, float(ink @ ink)), 0, 1)
    return 2 * skip * math.sqrt(float(share.sum()) / math.pi)


def check_by_size(values, sizes, special):
    """A second reading that needs no text: each time a number doubles, its circle grows by the same
    step (found on 2026-12-26, true on all 15 boards; a 3 fits the line too). So the board's own
    circles give a line, size = base + step * log2(number), and a number that is off the line was
    misread. (Right numbers are at most 0.04 of a doubling off the line in a screenshot and 0.14 in a
    picture 296 pixels wide; 6 and 8 are 0.4 apart.) If nearly all the others fit, it gets the number
    its size stands for; if not (tiles still moving, say), it is marked '?' so that the board is
    refused. Sumbreak needs this more than the other games: it has many ways to win, so a misread
    board can still look solvable."""
    out = [f"?{v}" if p and isinstance(v, int) else v for v, p in zip(values, special)]   # lost its sign
    known = [(math.log2(v), s) for v, s in zip(out, sizes) if isinstance(v, int) and v > 0]
    steps = [(s2 - s1) / (x2 - x1) for i, (x1, s1) in enumerate(known) for x2, s2 in known[:i] if x1 != x2]
    if len(steps) < 3 or np.median(steps) <= 0:
        return out
    step = np.median(steps)
    base = np.median([s - step * x for x, s in known])
    off = {}
    for i, (v, s, p) in enumerate(zip(out, sizes, special)):
        if p or (isinstance(v, str) and v[0] != "?"):
            continue                                          # wildcards all have one size
        x = (s - base) / step
        if not (isinstance(v, int) and v > 0 and abs(x - math.log2(v)) < 0.2):
            off[i] = x
    few = len(off) <= max(1, len(known) // 5)
    for i, x in off.items():
        best = min((c << k for c in (1, 3) for k in range(12)), key=lambda n: abs(math.log2(n) - x))
        out[i] = best if few and abs(math.log2(best) - x) < 0.2 else f"?{out[i]}".replace("??", "?")
    return out


def read_sumbreak(rgb):
    W = rgb.shape[1]
    tiles = sumbreak_tiles(rgb)
    if not tiles:
        raise ValueError("no Sumbreak tiles found")
    tol = 0.08 * W
    xs = _clusters([t[0] for t in tiles], tol)
    ys = _clusters([t[1] for t in tiles], tol)
    where = [(min(range(len(ys)), key=lambda i: abs(ys[i] - cy)), min(range(len(xs)), key=lambda i: abs(xs[i] - cx)))
             for cx, cy, _, _ in tiles]
    texts = ocr_slots(rgb, [tile_text(t) for t in tiles], mode="any")
    values = check_by_size([sumbreak_value(t) for t in texts], [circle_size(rgb, t) for t in tiles],
                           [is_special(rgb, t) for t in tiles])
    grid = [[None] * len(xs) for _ in ys]
    for (r, c), v in zip(where, values):
        grid[r][c] = v
    centers = {(r, c): (xs[c], ys[r]) for r in range(len(ys)) for c in range(len(xs))}
    return {"game": "sumbreak", "grid": grid}, {"centers": centers}


# ---------------------------------------------------------------- Queens
def read_queens(rgb):
    """Queens has its own reader (queens/board_reader.py); this wraps it in the common format."""
    from queens.board_reader import read_board
    board, _ = read_board(rgb)
    return {"game": "queens", "regions": board.regions}, {"board": board}


READERS = {"queens": read_queens, "tango": read_tango, "minisudoku": read_minisudoku, "zip": read_zip,
           "patches": read_patches, "wend": read_wend, "sumbreak": read_sumbreak}
