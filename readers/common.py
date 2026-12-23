"""Shared pieces for reading game boards from screenshots."""
import json
import re
import subprocess
import tempfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OCR_BIN = ROOT / "bin" / "ocr"          # built from tools/ocr.swift (Apple Vision)

GAMES = ["mini sudoku", "sumbreak", "crossclimb", "pinpoint", "patches", "queens", "tango", "wend", "zip"]
# Words only one game shows under its board, for when the title is hidden.
HOW_TO_PLAY = {"connect the dots": "zip", "fill every cell": "zip", "complete each shape": "patches",
               "color region": "queens", "cannot touch each other": "queens",
               "separated by a": "tango", "fill the grid so that": "tango",
               "notes off": "minisudoku", "notes on": "minisudoku", "erase": "minisudoku"}


def load(path):
    return np.array(Image.open(path).convert("RGB"))


def find_board(rgb):
    """Largest roughly square outline in the upper part of the screen = the board.
    Returns (x, y, w, h) of the area inside the frame line."""
    g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    H, W = g.shape
    edges = cv2.dilate(cv2.Canny(g, 10, 40), np.ones((3, 3), np.uint8))
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    best = None
    for c in contours:
        x, y, w, h = cv2.boundingRect(c)
        if w > 0.6 * W and 0.8 < w / h < 1.25 and y < 0.7 * H:
            if best is None or w * h > best[2] * best[3]:
                best = (x, y, w, h)
    if best is None:
        raise ValueError("board not found")
    x, y, w, h = best
    # The board is square and centred. The phone's volume slider can touch one side of it and
    # stretch the outline (2026-12-17); the side further from the screen edge is the real one.
    margin = max(x, W - x - w)
    if abs(x - (W - x - w)) > 0.01 * W and abs(W - 2 * margin - h) < abs(w - h):
        x, w = margin, W - 2 * margin
    t = max(2, w // 200)                    # step inside the frame line
    return x + t, y + t, w - 2 * t, h - 2 * t


def inside_frame(rgb, box, dark=120, limit=0.03):
    """Step past a thick dark frame line on every side, so cells line up with the real grid
    (on a 7x7 Wend board an 8 px frame shifts the last grid line by 8 px)."""
    x, y, w, h = box
    g = cv2.cvtColor(rgb[y:y + h, x:x + w], cv2.COLOR_RGB2GRAY)
    col, row = np.median(g, axis=0), np.median(g, axis=1)

    def skip(p):
        i = 0
        while i < limit * len(p) and p[i] < dark:
            i += 1
        return i

    l, r, t, b = skip(col), skip(col[::-1]), skip(row), skip(row[::-1])
    return x + l, y + t, w - l - r, h - t - b


def grid_size(rgb, box, lo=4, hi=12, need=0.3):
    """Largest N whose N-1 inner grid lines all show up as edges (rows and columns)."""
    x, y, w, h = box
    g = cv2.cvtColor(rgb[y:y + h, x:x + w], cv2.COLOR_RGB2GRAY)
    e = cv2.Canny(g, 10, 40) > 0
    cols, rows = e.mean(axis=0), e.mean(axis=1)

    def ok(profile, n):
        size = len(profile)
        return all(profile[max(0, round(k * size / n) - 4):round(k * size / n) + 5].max() >= need
                   for k in range(1, n))

    for n in range(hi, lo - 1, -1):
        if ok(cols, n) and ok(rows, n):
            return n
    raise ValueError("grid size not found")


def cell_rect(box, n, r, c, inset=0.0):
    """Pixel rectangle of cell (r, c); inset shrinks it on every side (fraction of a cell)."""
    x, y, w, h = box
    cw, ch = w / n, h / n
    return (int(x + (c + inset) * cw), int(y + (r + inset) * ch),
            max(1, int(cw * (1 - 2 * inset))), max(1, int(ch * (1 - 2 * inset))))


def cell_center(box, n, r, c):
    x, y, w, h = box
    return x + (c + 0.5) * w / n, y + (r + 0.5) * h / n


def crop(rgb, rect):
    x, y, w, h = rect
    return rgb[y:y + h, x:x + w]


def run_ocr(image_path, rect=None):
    args = [str(OCR_BIN), str(image_path)] + ([str(v) for v in rect] if rect else [])
    out = subprocess.run(args, capture_output=True, text=True, check=True).stdout
    return [json.loads(line) for line in out.splitlines() if line.strip()]


FIX_DIGITS = {"O": "0", "o": "0", "I": "1", "l": "1", "|": "1", "S": "5", "B": "8", "Z": "2", "z": "2"}
FIX_LETTERS = {"0": "O", "1": "I", "|": "I", "5": "S", "8": "B", "2": "Z"}


def glyph(rgb, rect, invert=False, height=64):
    """Tight, crisp black-on-white crop of the ink in a rectangle, or None if it's blank."""
    g = cv2.cvtColor(crop(rgb, rect), cv2.COLOR_RGB2GRAY)
    if invert:
        g = 255 - g
    if int(g.max()) - int(g.min()) < 60:
        return None
    ink = g < (int(g.min()) + int(g.max())) // 2
    ys, xs = np.nonzero(ink)
    if len(xs) < 8:
        return None
    sub = np.where(ink[ys.min():ys.max() + 1, xs.min():xs.max() + 1], 0, 255).astype(np.uint8)
    scale = height / sub.shape[0]
    w = max(4, int(sub.shape[1] * scale))
    sub = cv2.resize(sub, (w, height), interpolation=cv2.INTER_AREA)
    return np.where(sub < 128, 0, 255).astype(np.uint8)


def ocr_slots(rgb, rects, invert=False, mode="any", height=64, gap=22):
    """Read the text in many small rectangles with ONE recognition call.

    Each rectangle's ink is cropped tight and set in one line like a typed word, which the
    recogniser reads far more reliably than scattered single characters. Its per-letter
    positions are not reliable, so results are mapped back by ORDER:
      letters/single digits: the i-th character belongs to the i-th rectangle
      anything else: a separator letter 'K' is drawn between rectangles and the text is split on it
    Returns one string per rectangle ('' = blank, '?' = could not read)."""
    tiles = [glyph(rgb, rect, invert, height) for rect in rects]
    present = [i for i, t in enumerate(tiles) if t is not None]
    out = ["" for _ in rects]
    if not present:
        return out
    split = mode != "letters" and mode != "digit"
    sep_w = cv2.getTextSize("K", cv2.FONT_HERSHEY_SIMPLEX, 1.0, 3)[0][0]
    sep_scale = height * 0.9 / cv2.getTextSize("K", cv2.FONT_HERSHEY_SIMPLEX, 1.0, 3)[0][1]
    pad = 2 * height
    width = pad * 2 + sum(tiles[i].shape[1] + gap for i in present) + (
        len(present) * (int(sep_w * sep_scale) + gap) if split else 0)
    canvas = np.full((height + 2 * pad, width), 255, np.uint8)
    x = pad
    for k, i in enumerate(present):
        if split and k:
            cv2.putText(canvas, "K", (x, pad + int(height * 0.95)), cv2.FONT_HERSHEY_SIMPLEX,
                        sep_scale, 0, max(2, int(sep_scale * 3)), cv2.LINE_AA)
            x += int(sep_w * sep_scale) + gap
        t = tiles[i]
        canvas[pad:pad + height, x:x + t.shape[1]] = t
        x += t.shape[1] + gap
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        cv2.imwrite(f.name, canvas)
        found = run_ocr(f.name)
    Path(f.name).unlink(missing_ok=True)
    line = "".join(o["text"] for o in sorted((o for o in found if o["kind"] == "text"),
                                            key=lambda o: o["box"][0])).replace(" ", "")
    tokens = [t for t in re.split("[KkКк]", line)] if split else list(line)
    if len(tokens) != len(present):
        # A separator was dropped or an extra one read (2026-12-16: the K between "3" and "10"
        # on a 14-number Zip board went missing). Read the two halves again on their own;
        # only a single rectangle that still does not fit is given up as '?'.
        if len(present) == 1:
            out[present[0]] = "?"
            return out
        half = len(present) // 2
        for part in (present[:half], present[half:]):
            for i, t in zip(part, ocr_slots(rgb, [rects[i] for i in part], invert, mode, height, gap)):
                out[i] = t
        return out
    for i, t in zip(present, tokens):
        if mode in ("digits", "digit"):
            t = "".join(FIX_DIGITS.get(ch, ch) for ch in t)
        elif mode == "letters":
            t = "".join(FIX_LETTERS.get(ch, ch) for ch in t).upper()
        out[i] = t
    return out


def _ocr_array(rgb):
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        Image.fromarray(rgb).save(f.name)
        found = run_ocr(f.name)
    Path(f.name).unlink(missing_ok=True)
    return [o for o in found if o["kind"] == "text"]


def title_game(items, W):
    """The game's own title: "in Queens", alone on its line and centred. A notification that
    only mentions a game ("Queens chat: ...") covers the title and must not be taken for it."""
    for o in items:
        words = re.sub(r"^in\s+", "", o["text"].strip().lower())
        x, _, w, _ = o["box"]
        if words in GAMES and abs(x + w / 2 - W / 2) < 0.05 * W:
            return words.replace(" ", "")
    return None


def detect_game(rgb):
    """Read the title at the top of the screen; if something covers it, go by the board."""
    H, W = rgb.shape[:2]
    game = title_game(_ocr_array(rgb[int(0.05 * H):int(0.13 * H)]), W)
    return game or detect_game_without_title(rgb)


def detect_game_without_title(rgb):
    """The title can be hidden by a notification, or by LinkedIn's "Sending 2 messages" banner
    after sharing a result. Everything above the board is ignored here, because a banner can
    hold any text. Below the board: the game's own instructions or buttons. Boards that
    show none (Wend, Sumbreak, Zip's bonus puzzle) are told by what is drawn."""
    H, W = rgb.shape[:2]
    try:
        x, y, w, h = find_board(rgb)
        below = y + h
    except ValueError:
        x, below = None, int(0.55 * H)
    text = " ".join(o["text"] for o in _ocr_array(rgb[below:])).lower()
    for phrase, game in HOW_TO_PLAY.items():
        if phrase in text:
            return game
    if "hint" not in text:                      # not a board that is being played
        return None
    from .games import read_sumbreak, read_zip, wend_lengths
    if x is not None:
        if wend_lengths(rgb, (x, y, w, h)):
            return "wend"
        try:                                    # Zip's bonus puzzle has its instructions above the board
            return "zip" if 1 in [k for *_, k in read_zip(rgb)[0]["numbers"]] else None
        except ValueError:
            return None
    try:
        grid = read_sumbreak(rgb)[0]["grid"]
    except ValueError:
        return None
    tiles = [v for row in grid for v in row if v is not None]
    good = [v for v in tiles if not str(v).startswith("?")]
    return "sumbreak" if len(tiles) >= 2 and len(good) == len(tiles) else None
