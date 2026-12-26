"""Rebuild every Sumbreak swipe from a screen recording.

Steps
  1. find the first frame with a full board and read it (tile centres + numbers)
  2. step through the video, sampling each cell's colour at its centre
  3. a new board is accepted once it stays the same for a few samples (skips animations)
  4. numbers on a new board are read with the screen reader's OCR
  5. two boards in a row are compared to name the move: a swipe, an Undo, or a reset

Usage: python -m video.sumbreak_moves recording.mp4
"""
import math
import sys

import cv2
import numpy as np

from readers.common import detect_game, ocr_slots
from readers.games import read_sumbreak, sumbreak_tiles, sumbreak_value, tile_text
from solvers.sumbreak import merge

STEP = 3            # look at every 3rd frame (20 per second for a 60 fps recording)
STABLE = 3          # samples a board must stay unchanged before it counts


def cell_signature(rgb, centers, radius):
    """Per cell: None if empty, else a rough colour bucket (hue/sat/value)."""
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    sig = []
    for (r, c), (x, y) in sorted(centers.items()):
        x, y = int(x), int(y)
        # sample a ring around the digit, not the digit itself
        patch = hsv[y - radius:y + radius, x - radius:x + radius].reshape(-1, 3)
        sat = np.median(patch[:, 1])
        if sat < 40:
            sig.append(None)
        else:
            sig.append((int(np.median(patch[:, 0])) // 4, int(sat) // 32))
    return tuple(sig)


def read_values(rgb, centers, sig):
    tiles = sumbreak_tiles(rgb)
    if not tiles:
        return [None if s is None else "?" for s in sig]
    rects = [tile_text(min(tiles, key=lambda t: math.dist(t[:2], centers[k])))
             for k, s in zip(sorted(centers), sig) if s is not None]
    texts = ocr_slots(rgb, rects, mode="any")
    out, it = [], iter(texts)
    for s in sig:
        if s is None:
            out.append(None)
        else:
            out.append(sumbreak_value(next(it)))
    return out


def track(path):
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    centers = None
    rows = cols = 0
    last_sig, run, accepted = None, 0, []
    frame_no = -1
    while True:
        ok = cap.grab()
        if not ok:
            break
        frame_no += 1
        if frame_no % STEP:
            continue
        ok, bgr = cap.retrieve()
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        if centers is None:
            try:
                if detect_game(rgb) != "sumbreak":
                    continue
                puzzle, info = read_sumbreak(rgb)
            except Exception:
                continue
            centers = info["centers"]
            rows, cols = len(puzzle["grid"]), len(puzzle["grid"][0])
            pitch = abs(centers[(0, 1)][0] - centers[(0, 0)][0])
            radius = int(0.10 * pitch)
        sig = cell_signature(rgb, centers, radius)
        run = run + 1 if sig == last_sig else 1
        last_sig = sig
        if run == STABLE and (not accepted or accepted[-1]["sig"] != sig) and any(sig):
            t = (frame_no - (STABLE - 1) * STEP) / fps
            vals = read_values(rgb, centers, sig)
            accepted.append({"t": round(t, 2), "sig": sig, "board": vals})
    return accepted, rows, cols


def legal_swipes(board, rows, cols):
    for i, a in enumerate(board):
        if a is None:
            continue
        r, c = divmod(i, cols)
        for rr, cc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= rr < rows and 0 <= cc < cols:
                j = rr * cols + cc
                m = merge(a, board[j]) if board[j] is not None else None
                if m is not None:
                    nxt = list(board)
                    nxt[i], nxt[j] = None, m
                    yield (divmod(i, cols), divmod(j, cols), m), nxt


def swipes_between(a, b, rows, cols, depth=3):
    """Shortest list of legal swipes that turns board a into board b (quick double swipes)."""
    frontier = [(list(a), [])]
    for _ in range(depth):
        nxt_frontier = []
        for board, path in frontier:
            for mv, nxt in legal_swipes(board, rows, cols):
                if nxt == list(b):
                    return path + [mv]
                nxt_frontier.append((nxt, path + [mv]))
        frontier = nxt_frontier
    return None


def interpret(boards, rows, cols):
    """Turn the list of steady boards into events: swipe, undo (n steps), reset.
    Boards that fit nothing are animation frames and are skipped."""
    def tiles_on(board):
        return sum(v is not None for v in board)

    def unreadable(board):
        return any(isinstance(v, str) and v.startswith("?") for v in board)

    while boards and unreadable(boards[0]["board"]):
        boards = boards[1:]
    if not boards:
        return []
    history = [boards[0]["board"]]          # positions the player has been in, for Undo
    events = [{"t": boards[0]["t"], "kind": "start", "board": boards[0]["board"]}]
    first_skip = None                       # first unexplained board after the latest event
    for b in boards[1:]:
        cur, new = history[-1], b["board"]
        if new == cur:
            continue
        if unreadable(new):                 # animation or end screen
            first_skip = first_skip or b["t"]
            continue
        path = swipes_between(cur, new, rows, cols)
        if path or new == history[0] or new in history:
            first_skip = None
        if path:
            for k, (fr, to, val) in enumerate(path):
                history.append(None)
                events.append({"t": b["t"], "kind": "swipe", "from": fr, "to": to, "value": val,
                               "quick": k > 0})
            history[-1] = new
            # fill the in-between positions of a quick double swipe
            board = list(cur)
            for k, (fr, to, val) in enumerate(path):
                i, j = fr[0] * cols + fr[1], to[0] * cols + to[1]
                board[i], board[j] = None, val
                history[len(history) - len(path) + k] = list(board)
            events[-1]["board"] = new
            continue
        if new == history[0]:
            events.append({"t": b["t"], "kind": "reset", "board": new})
            history = [new]
            continue
        if new in history:
            back = len(history) - 1 - max(i for i, h in enumerate(history) if h == new)
            history = history[:len(history) - back]
            events.append({"t": b["t"], "kind": "undo", "steps": back, "board": new})
            continue
        if tiles_on(new) > tiles_on(history[0]):
            # A recording can start in the middle of a game (2026-12-26). More tiles than its first
            # board: the player went back to a position from before the recording.
            events.append({"t": b["t"], "kind": "reset", "board": new})
            history, first_skip = [new], None
            continue
        # otherwise: an animation frame (merge or undo in progress), skip it
        if first_skip is None:
            first_skip = b["t"]
    last = history[-1]
    tiles = [i for i, v in enumerate(last) if v is not None]
    if len(tiles) == 2 and any(nxt for _, nxt in legal_swipes(last, rows, cols)):
        # the winning merge is hidden by the end-of-game animation
        events.append({"t": first_skip or boards[-1]["t"], "kind": "win", "tiles": [last[i] for i in tiles],
                       "value": merge(*(last[i] for i in tiles))})
    return events


def main(path):
    boards, rows, cols = track(path)
    return interpret(boards, rows, cols), rows, cols


def show(board, cols):
    return " / ".join(" ".join(f"{v if v is not None else '.':>2}" for v in board[r * cols:(r + 1) * cols])
                      for r in range(len(board) // cols))


if __name__ == "__main__":
    events, rows, cols = main(sys.argv[1])
    for e in events:
        what = e["kind"]
        if what == "swipe":
            what = f"swipe {e['from']} -> {e['to']} = {e['value']}" + ("  (quick)" if e["quick"] else "")
        elif what == "undo":
            what = f"undo x{e['steps']}"
        elif what == "win":
            what = f"last merge {e['tiles'][0]} and {e['tiles'][1]} -> {e['value']} (win)"
        print(f"{e['t']:6.2f}s  {what:36s} {show(e['board'], cols) if 'board' in e else ''}")
