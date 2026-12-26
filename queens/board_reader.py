"""Turn a Queens screenshot into a board.

Steps:
  1. find_board   - locate the thick black frame around the grid
  2. find_size    - work out N (grid is N x N) from the thin grid lines
  3. read_regions - sample each cell's color and group equal colors into N regions

Output: a Board with the region letter of every cell, plus where each
cell's center is in the screenshot (needed later to tap it).
"""
from dataclasses import dataclass

import cv2
import numpy as np


@dataclass
class Board:
    n: int
    regions: list[list[int]]          # regions[row][col] -> region id 0..n-1
    box: tuple[int, int, int, int]    # x, y, w, h of the grid inside the frame (pixels)
    image_size: tuple[int, int]       # width, height of the screenshot
    region_colors: list[tuple[int, int, int]]  # RGB per region, for drawing

    def cell_center(self, row: int, col: int) -> tuple[float, float]:
        x, y, w, h = self.box
        return x + (col + 0.5) * w / self.n, y + (row + 0.5) * h / self.n

    def letters(self) -> str:
        """Letter grid, the same format other Queens solvers read."""
        return "\n".join(" ".join(chr(65 + r) for r in row) for row in self.regions)


def find_board(gray: np.ndarray) -> tuple[int, int, int, int]:
    """Largest roughly square dark outline = the board frame."""
    dark = (gray < 60).astype(np.uint8)
    contours, _ = cv2.findContours(dark, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    img_w = gray.shape[1]
    best = None
    for c in contours:
        x, y, w, h = cv2.boundingRect(c)
        if w < 0.5 * img_w or not 0.85 < w / h < 1.15:
            continue
        if best is None or w * h > best[2] * best[3]:
            best = (x, y, w, h)
    if best is None:
        raise ValueError("could not find the board frame")
    x, y, w, h = best
    # Step inward past the thick frame: walk from the edge until most pixels turn light. One row of
    # pixels is not enough: it can run along a thick region border (2026-12-23, an 8x8 board with
    # a border through the middle).
    t = 0
    while np.median(gray[y:y + h, x + t]) < 100 and t < w // 10:
        t += 1
    return x + t, y + t, w - 2 * t, h - 2 * t


def find_size(gray: np.ndarray, box, n_min=4, n_max=14) -> int:
    """Largest N whose predicted grid lines are all actually dark lines."""
    x, y, w, h = box
    inner = gray[y:y + h, x:x + w]
    # A line is clearly darker than the brightest pixel close by. A fixed grey level is not enough:
    # in a small picture the thin lines are only mid-grey (138 on 2026-12-25).
    k = 2 * max(2, round(0.01 * w)) + 1
    bright = cv2.dilate(inner, np.ones((k, k), np.uint8))
    line = inner < 0.75 * bright
    col_profile = line.mean(axis=0)    # fraction of line pixels in each column
    row_profile = line.mean(axis=1)

    def lines_present(profile, n):
        size = len(profile)
        for k in range(1, n):
            p = round(k * size / n)
            window = profile[max(0, p - 3):p + 4]
            if window.max() < 0.6:
                return False
        return True

    for n in range(n_max, n_min - 1, -1):
        if lines_present(col_profile, n) and lines_present(row_profile, n):
            return n
    raise ValueError("could not work out the grid size")


def read_regions(rgb: np.ndarray, box, n: int):
    """Color of each cell's middle, then merge colors until exactly n groups remain."""
    x, y, w, h = box
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    cell = w / n
    colors, rgbs = [], []
    for r in range(n):
        for c in range(n):
            cx, cy = x + (c + 0.5) * cell, y + (r + 0.5) * cell
            half = int(cell * 0.3)
            patch = lab[int(cy) - half:int(cy) + half, int(cx) - half:int(cx) + half].reshape(-1, 3)
            rgb_patch = rgb[int(cy) - half:int(cy) + half, int(cx) - half:int(cx) + half].reshape(-1, 3)
            light = patch[:, 0] > 90   # ignore dark marks (X or crown) drawn in the cell
            if light.sum() > 10:
                patch, rgb_patch = patch[light], rgb_patch[light]
            colors.append(np.median(patch, axis=0))
            rgbs.append(np.median(rgb_patch, axis=0))

    # Agglomerative merging: start with every cell alone, join the closest pair.
    groups = [[i] for i in range(n * n)]
    centers = [colors[i].copy() for i in range(n * n)]
    while len(groups) > n:
        best, bi, bj = None, 0, 0
        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                d = np.linalg.norm(centers[i] - centers[j])
                if best is None or d < best:
                    best, bi, bj = d, i, j
        groups[bi] += groups[bj]
        centers[bi] = np.mean([colors[k] for k in groups[bi]], axis=0)
        del groups[bj], centers[bj]

    # Number regions in reading order so letters are stable.
    groups.sort(key=min)
    regions = [[0] * n for _ in range(n)]
    region_colors = []
    for gid, g in enumerate(groups):
        for k in g:
            regions[k // n][k % n] = gid
        region_colors.append(tuple(int(v) for v in np.mean([rgbs[k] for k in g], axis=0)))

    # Confidence: nearest two regions should be far apart compared with noise inside one.
    spread = max(max(np.linalg.norm(colors[k] - centers[i]) for k in g) for i, g in enumerate(groups))
    gap = min(np.linalg.norm(centers[i] - centers[j])
              for i in range(n) for j in range(i + 1, n))
    return regions, region_colors, float(spread), float(gap)


def read_board(rgb: np.ndarray) -> tuple[Board, dict]:
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    box = find_board(gray)
    n = find_size(gray, box)
    regions, region_colors, spread, gap = read_regions(rgb, box, n)
    board = Board(n, regions, box, (rgb.shape[1], rgb.shape[0]), region_colors)
    return board, {"color_spread_within": spread, "color_gap_between": gap}
