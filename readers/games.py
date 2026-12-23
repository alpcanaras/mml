"""One reader per game: screenshot (RGB array) -> puzzle in the same format as puzzles/*.json.
Each reader also returns the board geometry, so moves can be turned into screen positions."""
import cv2
import numpy as np

from .common import cell_rect, crop, find_board, grid_size, inside_frame, ocr_slots


def _hsv(rgb):
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)


# ---------------------------------------------------------------- Tango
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
                g = cv2.cvtColor(rgb[cy - half:cy + half + 1, cx - half:cx + half + 1], cv2.COLOR_RGB2GRAY)
                if (g < 200).sum() < 0.04 * g.size:
                    continue                                  # plain line, no sign
                centre = g[half - 2:half + 3, half - 2:half + 3]
                constraints.append([r, c, r2, c2, "x" if centre.min() < 200 else "="])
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

    # walls: a thick dark bar on an edge between two cells
    x, y, w, h = box
    cell = w / n
    walls = []
    for r in range(n):
        for c in range(n):
            for dr, dc in ((0, 1), (1, 0)):
                r2, c2 = r + dr, c + dc
                if r2 >= n or c2 >= n:
                    continue
                if dc:      # vertical edge: thin vertical strip
                    ex = int(x + (c + 1) * cell)
                    strip = rgb[int(y + (r + 0.25) * cell):int(y + (r + 0.75) * cell), ex - 3:ex + 4]
                else:
                    ey = int(y + (r + 1) * cell)
                    strip = rgb[ey - 3:ey + 4, int(x + (c + 0.25) * cell):int(x + (c + 0.75) * cell)]
                if (cv2.cvtColor(strip, cv2.COLOR_RGB2GRAY) < 80).mean() > 0.6:
                    walls.append([r, c, r2, c2])
    return {"game": "zip", "rows": n, "cols": n, "numbers": numbers, "walls": walls}, {"box": box, "n": n}


# ---------------------------------------------------------------- Patches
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
            m = hsv[:, :, 1] > 15
            if m.mean() < 0.05:
                continue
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
                shape = "square" if fill > 0.93 else "any"   # 'any' icon has notched corners
            clue = {"cell": [r, c], "shape": shape, "size": None}
            clues.append(clue)
            # a size number is drawn in white inside the shape
            X, Y = rect[0] + xs.min(), rect[1] + ys.min()
            inner = (X + int(0.15 * bw), Y + int(0.15 * bh), max(1, int(0.7 * bw)), max(1, int(0.7 * bh)))
            ih = _hsv(crop(rgb, inner))
            white = (ih[:, :, 1] < 50) & (ih[:, :, 2] > 225)
            # keep only white blobs that don't touch the crop's edge: the background showing
            # through the 'any' icon's notched corners is white too, and widening the crop
            # to include it pulls the dashed outline in (read as an extra '1')
            k, lab, st, _ = cv2.connectedComponentsWithStats(white.astype(np.uint8))
            ch, cw = white.shape
            keep = [i for i in range(1, k) if st[i, 0] > 0 and st[i, 1] > 0
                    and st[i, 0] + st[i, 2] < cw and st[i, 1] + st[i, 3] < ch]
            white = np.isin(lab, keep)
            if white.mean() > 0.03:
                wy, wx = np.nonzero(white)
                rects.append((inner[0] + wx.min() - 4, inner[1] + wy.min() - 4,
                              wx.max() - wx.min() + 9, wy.max() - wy.min() + 9))
                numbered.append(clue)
    texts = ocr_slots(rgb, rects, invert=True, mode="digits") if rects else []
    for cl, t in zip(numbered, texts):
        if t.isdigit():
            cl["size"] = int(t)
    return {"game": "patches", "rows": n, "cols": n, "clues": clues}, {"box": box, "n": n}


# ---------------------------------------------------------------- Wend
def wend_lengths(rgb, box):
    """Word lengths: rows of small grey slots below the board."""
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


def read_sumbreak(rgb):
    H, W = rgb.shape[:2]
    top, bottom = int(0.15 * H), int(0.72 * H)      # a board with 3 columns has bigger gaps and reaches 0.69
    hsv = _hsv(rgb[top:bottom])
    m = ((hsv[:, :, 1] > 50) & (hsv[:, :, 2] > 120)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    k, labels, stats, cents = cv2.connectedComponentsWithStats(m)
    tiles = [(cents[i][0], cents[i][1] + top, stats[i]) for i in range(1, k) if stats[i][4] > 0.004 * W * W]
    if not tiles:
        raise ValueError("no Sumbreak tiles found")
    tol = 0.08 * W
    xs = _clusters([t[0] for t in tiles], tol)
    ys = _clusters([t[1] for t in tiles], tol)
    rects, where = [], []
    for cx, cy, st in tiles:
        c = min(range(len(xs)), key=lambda i: abs(xs[i] - cx))
        r = min(range(len(ys)), key=lambda i: abs(ys[i] - cy))
        bw, bh = st[2], st[3]
        rects.append((int(cx - 0.3 * bw), int(cy - 0.3 * bh), int(0.6 * bw), int(0.6 * bh)))
        where.append((r, c))
    texts = ocr_slots(rgb, rects, mode="any")
    grid = [[None] * len(xs) for _ in ys]
    for (r, c), t in zip(where, texts):
        grid[r][c] = sumbreak_value(t)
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
