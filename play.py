"""Screenshot in -> game detected -> board read -> solved -> list of moves on the screen.

Usage:  .venv/bin/python play.py samples/zip_01.webp [more screenshots...]

Moves are given in screen fractions (0..1) and in iPhone 16 Pro Max points:
  tap   (x, y, times)
  drag  [(x, y), (x, y), ...]   one continuous touch through these points
Also writes out/<name>_plan.json and out/<name>_plan.png (moves drawn on the screenshot).
"""
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np

from queens.board_reader import read_board as read_queens
from queens.solver import solve as solve_queens, tap_order
from readers.common import cell_center, detect_game, load
from readers.games import READERS
from solvers import minisudoku, patches, sumbreak, tango, wend, zip_human, zip_path

PHONE_POINTS = (440, 956)          # iPhone 16 Pro Max screen in points


def keypad_keys(rgb, box):
    """Mini Sudoku keypad: the 2 x 4 grid of light buttons under the board -> centre of digits 1-6."""
    x, y, w, h = box
    area = rgb[y + h:min(rgb.shape[0], y + h + int(0.6 * w))]
    g = cv2.cvtColor(area, cv2.COLOR_RGB2GRAY)
    m = ((g > 225) & (g < 248)).astype(np.uint8)
    k, _, stats, cents = cv2.connectedComponentsWithStats(m)
    btns = [(cents[i][0], cents[i][1] + y + h) for i in range(1, k)
            if 0.18 * w < stats[i][2] < 0.3 * w and 0.1 * w < stats[i][3] < 0.2 * w]
    if len(btns) >= 6:
        btns.sort(key=lambda p: (round(p[1] / (0.05 * w)), p[0]))
        rows = [sorted(btns[:4]), sorted(btns[4:8])]
        return {1: rows[0][0], 2: rows[0][1], 3: rows[0][2], 4: rows[1][0], 5: rows[1][1], 6: rows[1][2]}
    # fallback: layout measured on one screenshot
    cols = [x + f * w for f in (0.113, 0.369, 0.626)]
    ys = [y + h + 0.226 * w, y + h + 0.402 * w]
    return {d: (cols[(d - 1) % 3], ys[(d - 1) // 3]) for d in range(1, 7)}


def answer(game, p):
    """The answer to a puzzle in the format of puzzles/*.json. A daily board has exactly one answer,
    so none or two means it was misread, and then it is better to stop than to play a wrong one.
    Two games only need one: Sumbreak has many ways to win, and in Wend a second set of words can
    fit by chance (the one with the most common words is taken)."""
    if game == "queens":
        found = solve_queens(p["regions"])
    elif game == "tango":
        found = tango.solve(p["grid"], p["constraints"])
    elif game == "minisudoku":
        found = minisudoku.solve(p["grid"])
    elif game == "patches":
        found = patches.solve(p["rows"], p["cols"], p["clues"])
    elif game == "zip":
        found = zip_human.answers(p["rows"], p["cols"], p["numbers"], p["walls"])
    elif game == "wend":
        found = wend.solve(p["grid"], p["lengths"])[:1]
    elif game == "sumbreak":
        moves = sumbreak.solve(p["grid"])
        found = [moves] if moves else []
    else:
        raise ValueError(f"no player for {game}")
    if len(found) != 1:
        raise ValueError("more than one answer" if found else "no answer")
    return found[0]


def plan(game, rgb):
    """Returns (moves, info). Each move: ('tap', (x, y), times) or ('drag', [(x, y), ...])."""
    if game == "queens":
        board, _ = read_queens(rgb)
        order = tap_order(list(enumerate(answer(game, {"regions": board.regions}))))
        return [("tap", board.cell_center(r, c), 2) for r, c in order], f"{board.n}x{board.n}"

    puzzle, geo = READERS[game](rgb)
    sol = answer(game, puzzle)
    cc = (lambda r, c: cell_center(geo["box"], geo["n"], r, c)) if "box" in geo else None

    if game == "tango":
        return [("tap", cc(r, c), k) for r, c, k in tango.taps(puzzle["grid"], sol)], "6x6"
    if game == "minisudoku":
        keys = keypad_keys(rgb, geo["box"])
        moves = []
        for r, c, d in minisudoku.taps(puzzle["grid"], sol):
            moves += [("tap", cc(r, c), 1), ("tap", keys[d], 1)]
        return moves, "6x6"
    if game == "zip":
        return [("drag", [cc(r, c) for r, c in zip_path.drag_points(sol)])], f"{puzzle['rows']}x{puzzle['cols']}"
    if game == "patches":
        return [("drag", [cc(r0, c0), cc(r1, c1)]) for r0, c0, r1, c1 in sol], f"{puzzle['rows']}x{puzzle['cols']}"
    if game == "wend":
        return [("drag", [cc(r, c) for r, c in zip_path.drag_points(list(p))]) for _, p in sol], \
            " ".join(w for w, _ in sol)
    if game == "sumbreak":
        ctr = geo["centers"]
        return [("drag", [ctr[a], ctr[b]]) for a, b in sol], f"{len(puzzle['grid'])}x{len(puzzle['grid'][0])}"
    raise ValueError(f"no player for {game}")


def to_points(p, W, H):
    return [round(p[0] / W * PHONE_POINTS[0], 1), round(p[1] / H * PHONE_POINTS[1], 1)]


def draw(rgb, moves, dest):
    img = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    for i, mv in enumerate(moves, 1):
        if mv[0] == "tap":
            p = tuple(int(v) for v in mv[1])
            cv2.circle(img, p, 18, (40, 40, 220) if mv[2] == 2 else (220, 120, 0), -1, cv2.LINE_AA)
            cv2.putText(img, str(i), (p[0] - 12, p[1] + 7), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        else:
            pts = [tuple(int(v) for v in p) for p in mv[1]]
            for a, b in zip(pts, pts[1:]):
                cv2.arrowedLine(img, a, b, (30, 160, 30), 6, cv2.LINE_AA, tipLength=0.08)
            cv2.circle(img, pts[0], 12, (30, 160, 30), -1)
    cv2.imwrite(str(dest), img)


def main(path):
    t0 = time.perf_counter()
    rgb = load(path)
    H, W = rgb.shape[:2]
    t1 = time.perf_counter()
    game = detect_game(rgb)
    t2 = time.perf_counter()
    if game in ("crossclimb", "pinpoint", None):
        print(f"{Path(path).name}: {game or 'unknown game'} - not playable yet")
        return
    try:
        moves, info = plan(game, rgb)
    except (ValueError, IndexError) as e:
        print(f"{Path(path).name}: {game} - board misread: {e}")
        return
    t3 = time.perf_counter()
    taps = sum(m[2] for m in moves if m[0] == "tap")
    drags = sum(1 for m in moves if m[0] == "drag")
    print(f"{Path(path).name}: {game} {info} -> {taps} taps, {drags} drags   "
          f"(detect {1000 * (t2 - t1):.0f} ms, read+solve {1000 * (t3 - t2):.0f} ms)")
    out = Path("out")
    out.mkdir(exist_ok=True)
    stem = Path(path).stem
    data = [{"tap": to_points(m[1], W, H), "times": m[2]} if m[0] == "tap"
            else {"drag": [to_points(p, W, H) for p in m[1]]} for m in moves]
    (out / f"{stem}_plan.json").write_text(json.dumps({"game": game, "moves": data}, indent=1))
    draw(rgb, moves, out / f"{stem}_plan.png")


if __name__ == "__main__":
    for p in sys.argv[1:]:
        main(p)
