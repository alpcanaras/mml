"""Screenshot in -> solved picture + tap plan out.

Usage:  .venv/bin/python solve_queens.py samples/queens_01.webp
"""
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from queens.board_reader import read_board
from queens.solver import solve, tap_order

# iPhone 16 Pro Max screen in points (what touch coordinates are measured in).
PHONE_POINTS = (440, 956)


def main(path: str):
    t0 = time.perf_counter()
    rgb = np.array(Image.open(path).convert("RGB"))
    t1 = time.perf_counter()
    board, quality = read_board(rgb)
    t2 = time.perf_counter()
    solutions = solve(board.regions)
    t3 = time.perf_counter()

    print(f"Grid: {board.n}x{board.n}")
    print(board.letters())
    print(f"Color check: noise inside a region {quality['color_spread_within']:.1f}, "
          f"closest two regions {quality['color_gap_between']:.1f} apart (bigger gap = safer)")

    if len(solutions) != 1:
        print(f"Expected exactly 1 solution, found {len(solutions)} -> board probably misread")
        return
    queens = [(r, c) for r, c in enumerate(solutions[0])]
    order = tap_order(queens)

    w, h = board.image_size
    taps = []
    for r, c in order:
        x, y = board.cell_center(r, c)
        taps.append({"row": r, "col": c,
                     "screen_fraction": [round(x / w, 4), round(y / h, 4)],
                     "phone_points": [round(x / w * PHONE_POINTS[0], 1),
                                      round(y / h * PHONE_POINTS[1], 1)],
                     "taps": 2})

    cell_mm = board.box[2] / board.n / w * 71.5   # 16 Pro Max screen is ~71.5 mm wide
    print(f"Cell size on the real phone: ~{cell_mm:.1f} mm")
    print("Tap plan (double tap each):")
    for t in taps:
        print(f"  row {t['row']} col {t['col']}  ->  {t['phone_points']} pt")
    print(f"Timing: load {1000*(t1-t0):.1f} ms | read board {1000*(t2-t1):.1f} ms | "
          f"solve {1000*(t3-t2):.2f} ms")

    out = Path("out")
    out.mkdir(exist_ok=True)
    stem = Path(path).stem
    (out / f"{stem}_taps.json").write_text(json.dumps(taps, indent=2))
    draw(rgb, board, order, out / f"{stem}_solved.png")
    print(f"Saved out/{stem}_solved.png and out/{stem}_taps.json")


def draw(rgb, board, order, dest):
    img = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    cell = board.box[2] / board.n
    # region letters in every cell (shows how the board was read)
    for r in range(board.n):
        for c in range(board.n):
            x, y = board.cell_center(r, c)
            cv2.putText(img, chr(65 + board.regions[r][c]), (int(x - cell * 0.38), int(y - cell * 0.22)),
                        cv2.FONT_HERSHEY_SIMPLEX, cell / 110, (60, 60, 60), 2, cv2.LINE_AA)
    # tap path, then queens numbered in tap order
    pts = [tuple(int(v) for v in board.cell_center(r, c)) for r, c in order]
    for a, b in zip(pts, pts[1:]):
        cv2.line(img, a, b, (200, 120, 0), 3, cv2.LINE_AA)
    for i, p in enumerate(pts, 1):
        cv2.circle(img, p, int(cell * 0.3), (20, 20, 20), -1, cv2.LINE_AA)
        cv2.putText(img, str(i), (p[0] - int(cell * 0.12), p[1] + int(cell * 0.12)),
                    cv2.FONT_HERSHEY_SIMPLEX, cell / 90, (255, 255, 255), 2, cv2.LINE_AA)
    cv2.imwrite(str(dest), img)


if __name__ == "__main__":
    main(sys.argv[1])
