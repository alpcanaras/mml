"""Sumbreak: does the size of a circle give away its number, and does that catch misread numbers?

1. How far is every number off the line  size = base + step * log2(number)?
2. Misread one number on purpose, in every way that looks alike or drops a character. What would
   MML do without and with check_by_size()?

Usage:  .venv/bin/python -m experiments.sumbreak_sizes
"""
import json
import math
from collections import Counter

import numpy as np

from experiments.small_pictures import ROOT, shrink
from readers.common import load
from readers.games import check_by_size, circle_size, is_special, read_sumbreak, sumbreak_tiles, sumbreak_value
from solvers.sumbreak import pairing

LOOKS_LIKE = {"1": "7", "2": "7", "3": "8", "4": "19", "5": "6", "6": "85", "8": "36"}


def misreadings(value):
    t = str(value)
    out = {t[:k] + d + t[k + 1:] for k, ch in enumerate(t) for d in LOOKS_LIKE.get(ch, "")}
    if len(t) > 1:
        out |= {t[1:]} if isinstance(value, str) else {t[1:], t[:-1]}
    return sorted(out)


def look(rgb, grid):
    """(cell, number, circle size, special) of every tile, with the numbers from the typed board."""
    centers = read_sumbreak(rgb)[1]["centers"]
    out = []
    for t in sumbreak_tiles(rgb):
        r, c = min(centers, key=lambda k: math.dist(centers[k], t[:2]))
        out.append(((r, c), grid[r][c], circle_size(rgb, t), is_special(rgb, t)))
    return out


def off_the_line(tiles):
    pts = [(math.log2(v), s) for _, v, s, _ in tiles if isinstance(v, int)]
    step = np.median([(b[1] - a[1]) / (b[0] - a[0]) for i, a in enumerate(pts) for b in pts[:i] if a[0] != b[0]])
    base = np.median([s - step * x for x, s in pts])
    return max(abs((s - base) / step - x) for x, s in pts)


if __name__ == "__main__":
    boards = [json.loads(f.read_text()) for f in sorted((ROOT / "puzzles").glob("sumbreak_*.json"))]
    for width in (None, 296):
        worst, kept, without, with_check = 0.0, 0, Counter(), Counter()
        for p in boards:
            rgb = load(ROOT / p["source"])
            tiles = look(shrink(rgb, width) if width and rgb.shape[1] > width else rgb, p["grid"])
            cells, values, sizes, special = map(list, zip(*tiles))
            worst = max(worst, off_the_line(tiles))
            kept += check_by_size(values, sizes, special) == values
            for i, v in enumerate(values):
                for text in misreadings(v):
                    bad = values[:i] + [sumbreak_value(text)] + values[i + 1:]
                    for count, seen in ((without, bad), (with_check, check_by_size(bad, sizes, special))):
                        grid = [[None] * len(p["grid"][0]) for _ in p["grid"]]
                        for (r, c), x in zip(cells, seen):
                            grid[r][c] = x
                        unreadable = any(str(x).startswith("?") for x in seen)
                        count["right" if grid == p["grid"] else
                              "refused" if unreadable or pairing(grid) is None else "WRONG"] += 1
        print(f"{'full size' if width is None else f'{width} pixels wide'}: right numbers at most {worst:.3f} of a "
              f"doubling off the line; {kept}/{len(boards)} boards left as they are")
        print(f"  {sum(without.values())} misread numbers, without the check: {dict(without)}\n"
              f"  {' ' * len(str(sum(without.values())))}                     with the check: {dict(with_check)}")
