"""Sumbreak seen as halves.

Equal numbers merge, so the last tile is the sum of the board, made from two tiles of
half that sum. Each of those came from a connected group of tiles adding up to half the
total; each group again splits into two connected halves, and so on down to single tiles.
A "plan" is one such splitting. Many swipe orders follow the same plan.

Also checked: the two final tiles of the halves must be able to sit next to each other
(a merge's result lands where its swipe ends).

Numbers only: wildcards like x2 change sums, so they are not handled here.
Exponential in region size; fine for 4x4.

Usage: python -m experiments.sumbreak_plans puzzles/sumbreak_02.json
"""
import functools
import itertools
import json
import sys


def analyse(grid):
    R, C = len(grid), len(grid[0])
    B = [v for row in grid for v in row]
    N = R * C
    nb = [[rr * C + cc for rr, cc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1))
           if 0 <= rr < R and 0 <= cc < C] for r, c in (divmod(i, C) for i in range(N))]

    def cells(m):
        return [i for i in range(N) if m >> i & 1]

    def connected(m):
        cs = cells(m)
        seen, st = 1 << cs[0], [cs[0]]
        while st:
            u = st.pop()
            for v in nb[u]:
                if m >> v & 1 and not seen >> v & 1:
                    seen |= 1 << v
                    st.append(v)
        return seen == m

    def total(m):
        return sum(B[i] for i in cells(m))

    @functools.lru_cache(None)
    def plans(m):
        """Ways to merge region m into one tile: (tree, cells where its last tile can sit)."""
        cs = cells(m)
        if len(cs) == 1:
            return [(cs[0], frozenset(cs))]
        s = total(m)
        if s % 2:
            return []
        out = []
        low, rest = cs[0], cs[1:]
        for k in range(len(rest)):
            for combo in itertools.combinations(rest, k):    # half A keeps the lowest cell: each split once
                a = 1 << low
                for i in combo:
                    a |= 1 << i
                b = m & ~a
                if total(a) != s // 2 or not connected(a) or not connected(b):
                    continue
                for ta, ra in plans(a):
                    for tb, rb in plans(b):
                        reps = frozenset(x for x in ra if any(y in rb for y in nb[x])) | \
                               frozenset(y for y in rb if any(x in ra for x in nb[y]))
                        if reps:
                            out.append(((ta, tb), reps))
        return out

    occupied = 0
    for i, v in enumerate(B):
        if v is not None:
            occupied |= 1 << i
    return plans(occupied), R, C


def leaves(tree):
    return [tree] if isinstance(tree, int) else leaves(tree[0]) + leaves(tree[1])


def first_pairs(tree, acc):
    """Pairs of starting tiles that merge with each other directly."""
    if isinstance(tree, int):
        return acc
    if isinstance(tree[0], int) and isinstance(tree[1], int):
        acc.append(tuple(sorted(tree)))
    first_pairs(tree[0], acc)
    first_pairs(tree[1], acc)
    return acc


if __name__ == "__main__":
    grid = json.load(open(sys.argv[1]))["grid"]
    P, R, C = analyse(grid)
    print(f"distinct plans: {len(P)}")
    for tree, _ in P:
        g = ["."] * (R * C)
        for i in leaves(tree[0]):
            g[i] = "A"
        for i in leaves(tree[1]):
            g[i] = "B"
        print("halves:")
        for r in range(R):
            print("   ", " ".join(g[r * C:(r + 1) * C]))
        print("starting pairs:", [tuple(divmod(i, C) for i in p) for p in first_pairs(tree, [])])
