"""Tango: fill an N x N grid (N even) with suns (S) and moons (M).

Rules
  - every row and column has N/2 suns and N/2 moons
  - never three of the same next to each other (horizontally or vertically)
  - '=' between two cells: same symbol;  'x': opposite symbols

Input on the phone: 1 tap = sun, 2 taps = moon.
"""
from .order import snake_order


def solve(grid, constraints, limit=2):
    """grid: list of strings with '.', 'S', 'M'.  constraints: [r1, c1, r2, c2, '='|'x'].
    Returns up to `limit` solutions (lists of strings)."""
    n = len(grid)
    half = n // 2
    g = [list(row) for row in grid]
    links = {}
    for r1, c1, r2, c2, kind in constraints:
        links.setdefault((r1, c1), []).append((r2, c2, kind))
        links.setdefault((r2, c2), []).append((r1, c1, kind))
    empty = [(r, c) for r in range(n) for c in range(n) if g[r][c] == "."]
    solutions = []

    def ok(r, c):
        v = g[r][c]
        row = g[r]
        col = [g[i][c] for i in range(n)]
        if row.count(v) > half or col.count(v) > half:
            return False
        # three in a row: check every window of 3 that contains this cell
        for line, i in ((row, c), (col, r)):
            for s in range(i - 2, i + 1):
                if 0 <= s and s + 2 < n and line[s] == line[s + 1] == line[s + 2] == v:
                    return False
        for r2, c2, kind in links.get((r, c), ()):
            w = g[r2][c2]
            if w != "." and (w == v) != (kind == "="):
                return False
        return True

    def search(k):
        if len(solutions) >= limit:
            return
        if k == len(empty):
            solutions.append(["".join(row) for row in g])
            return
        r, c = empty[k]
        for v in "SM":
            g[r][c] = v
            if ok(r, c):
                search(k + 1)
        g[r][c] = "."

    # givens themselves must be consistent
    if all(ok(r, c) for r in range(n) for c in range(n) if g[r][c] != "."):
        search(0)
    return solutions


def taps(grid, solution):
    """[(row, col, number_of_taps)] for every empty cell, in snake order."""
    cells = [(r, c) for r in range(len(grid)) for c in range(len(grid)) if grid[r][c] == "."]
    return [(r, c, 1 if solution[r][c] == "S" else 2) for r, c in snake_order(cells)]
