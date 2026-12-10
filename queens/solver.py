"""Queens solver: plain search, fast enough that it never matters.

Rules: one queen per row, per column and per color region,
and no two queens touching (not even diagonally).

Places queens row by row; at each row tries every allowed column,
backs up when stuck. Also counts solutions (stopping at 2) so we know
the board was read correctly: a real puzzle has exactly one.
"""


def solve(regions: list[list[int]], limit: int = 2) -> list[list[int]]:
    n = len(regions)
    solutions: list[list[int]] = []
    cols = [0] * n              # cols[row] = column of the queen in that row

    def place(row: int, used_cols: int, used_regions: int):
        if len(solutions) >= limit:
            return
        if row == n:
            solutions.append(cols.copy())
            return
        for c in range(n):
            if used_cols >> c & 1:
                continue
            reg = regions[row][c]
            if used_regions >> reg & 1:
                continue
            if row > 0 and abs(cols[row - 1] - c) <= 1:   # touching the queen above
                continue
            cols[row] = c
            place(row + 1, used_cols | 1 << c, used_regions | 1 << reg)

    place(0, 0, 0)
    return solutions


def move_cost(a: tuple[int, int], b: tuple[int, int]) -> float:
    """Relative cost of going from one tap to the next.
    Grows with the square root of distance: a hop twice as long
    costs about 1.4x, not 2x."""
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.25


def tap_order(queens: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Fastest order to visit every queen (free start and end).
    Exact answer via Held-Karp: remembers the best route for every
    subset of queens instead of trying all n! orders."""
    n = len(queens)
    cost = [[move_cost(a, b) for b in queens] for a in queens]
    full = (1 << n) - 1
    # best[mask][j] = fastest time to visit the queens in mask, ending at j
    best = [[float("inf")] * n for _ in range(1 << n)]
    prev = [[-1] * n for _ in range(1 << n)]
    for j in range(n):
        best[1 << j][j] = 0.0
    for mask in range(1, 1 << n):
        row = best[mask]
        for j in range(n):
            here = row[j]
            if here == float("inf"):
                continue
            for k in range(n):
                if mask >> k & 1:
                    continue
                nm = mask | 1 << k
                t = here + cost[j][k]
                if t < best[nm][k]:
                    best[nm][k] = t
                    prev[nm][k] = j
    end = min(range(n), key=lambda j: best[full][j])
    order, mask = [], full
    while end != -1:
        order.append(queens[end])
        end, mask = prev[mask][end], mask & ~(1 << end)
    return order[::-1]
