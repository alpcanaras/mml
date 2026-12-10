"""Mini Sudoku: 6 x 6 grid, digits 1-6, boxes of 2 rows x 3 columns.
Every row, column and box holds each digit once.

Input on the phone: tap the cell, then tap the digit on the keypad below.
"""
from .order import snake_order

N, BOX_R, BOX_C = 6, 2, 3
ALL = (1 << (N + 1)) - 2          # bits 1..6


def solve(grid, limit=2):
    """grid: list of strings, '.' for empty.  Returns up to `limit` solutions."""
    g = [[0 if ch == "." else int(ch) for ch in row] for row in grid]
    rows, cols, boxes = [0] * N, [0] * N, [0] * N
    box = lambda r, c: (r // BOX_R) * (N // BOX_C) + c // BOX_C
    for r in range(N):
        for c in range(N):
            if g[r][c]:
                bit = 1 << g[r][c]
                if (rows[r] | cols[c] | boxes[box(r, c)]) & bit:
                    return []
                rows[r] |= bit; cols[c] |= bit; boxes[box(r, c)] |= bit
    solutions = []

    def search():
        if len(solutions) >= limit:
            return
        # most constrained empty cell first (fewest allowed digits)
        best = None
        for r in range(N):
            for c in range(N):
                if not g[r][c]:
                    free = ALL & ~(rows[r] | cols[c] | boxes[box(r, c)])
                    cnt = bin(free).count("1")
                    if best is None or cnt < best[0]:
                        best = (cnt, r, c, free)
        if best is None:
            solutions.append(["".join(map(str, row)) for row in g])
            return
        _, r, c, free = best
        b = box(r, c)
        for d in range(1, N + 1):
            bit = 1 << d
            if free & bit:
                g[r][c] = d
                rows[r] |= bit; cols[c] |= bit; boxes[b] |= bit
                search()
                rows[r] ^= bit; cols[c] ^= bit; boxes[b] ^= bit
                g[r][c] = 0

    search()
    return solutions


def taps(grid, solution):
    """[(row, col, digit)] for every empty cell, snake order: tap cell, then tap digit."""
    cells = [(r, c) for r in range(N) for c in range(N) if grid[r][c] == "."]
    return [(r, c, int(solution[r][c])) for r, c in snake_order(cells)]
