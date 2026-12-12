"""Does the counting + halves + direction method solve Sumbreak without Undo?

A player picks one swipe at a time and never undoes. Each player applies a list of
rules in order (ties broken at random):

  island    never split the tiles into separate groups
  count     the final tile is the smallest power of 2 above the total that the x2s can
            reach: the gap must be a sum of exactly one power of 2 per x2
            (59 -> 64: gap 5 = 4 + 1;  112 with two x2 -> 128: gap 16 = 8 + 8).
            A x2 may only double a value from that sum. A target equal to the whole
            rest of the board means the x2 waits for the last swipe.
  halves1   after the swipe, the board can still be cut into two connected groups
            of equal value (a x2 counts as the value it will double)
  halves2   ... and each of those groups can be cut in two again
  halves9   ... all the way down to single tiles (9 levels is enough here)
  halves*   ... all the way down to single tiles, and the last tiles of every two
            halves can sit next to each other (where results land)
  chain     the result lands next to a tile of the same value
  edge      empty the square with the fewest tile neighbours first
  small     smallest pair first

Why a x2 can be treated as a tile: doubling a tile of value v gives v + v, exactly
what merging with a tile of value v would give. So once the counting fixes v, the
x2 behaves like a tile worth v (that may not merge with another x2).

Numbers-only claim (checked here, not just argued): "halves*" never gets stuck,
because a full halving with touching last tiles can always be played out:
finish one half, then the other, then merge them.

Usage:  .venv/bin/python -m experiments.sumbreak_method [boards_per_kind]
"""
import json
import random
import sys
import time
from pathlib import Path

from experiments.sumbreak_rules import feature as local_feature, generate, nbrs_for
from solvers import sumbreak

ROOT = Path(__file__).resolve().parent.parent


# ------------------------------------------------------------------ counting
def low_bit(n):
    return n & -n


def is_pow2(n):
    return n > 0 and n & (n - 1) == 0


def x2_cells(state):
    return [i for i, v in enumerate(state) if v == "x2"]


def gap_sums(gap, k, smallest=1):
    """Ways to write gap as a sum of exactly k powers of 2 (non-decreasing)."""
    if k == 0:
        return [[]] if gap == 0 else []
    out, p = [], smallest
    while p * k <= gap:
        out += [[p] + rest for rest in gap_sums(gap - p, k - 1, p)]
        p *= 2
    return out


def count_options(state):
    """Human counting: the smallest reachable final power of 2 and the x2 targets
    that fill its gap. Returns a list of target lists (one value per x2)."""
    total = sum(v for v in state if isinstance(v, int))
    k = len(x2_cells(state))
    if k == 0:
        return [[]]
    final = 1
    while final <= total:
        final *= 2
    for _ in range(12):
        sums = gap_sums(final - total, k)
        if sums:
            return sums
        final *= 2
    return []


def all_targets(state):
    """Every way to give each x2 a power-of-2 target so the final tile is a power of 2."""
    total = sum(v for v in state if isinstance(v, int))
    ws = x2_cells(state)
    pows = [1 << k for k in range(total.bit_length() + len(ws) + 1)]
    out = [[]]
    for _ in ws:
        out = [t + [p] for t in out for p in pows]
    return [t for t in out if is_pow2(total + sum(t))]


# ------------------------------------------------------------------ halves
_cache = {}


def _connected(cells, nb):
    cells = set(cells)
    start = next(iter(cells))
    seen, st = {start}, [start]
    while st:
        u = st.pop()
        for v in nb[u]:
            if v in cells and v not in seen:
                seen.add(v)
                st.append(v)
    return len(seen) == len(cells)


def _halves_of(region, val, nb):
    """Connected groups A (holding the region's first cell) worth half the region,
    whose complement B is connected too."""
    half = sum(val[c] for c in region) // 2
    allowed = set(region)
    root = region[0]
    found = []

    def rec(S, s, ext, excl):
        if s == half:
            B = allowed - S
            if B and _connected(B, nb):
                found.append((frozenset(S), frozenset(B)))
            return
        ext, excl = list(ext), set(excl)
        while ext:
            v = ext.pop()
            if s + val[v] <= half:
                nxt = [u for u in nb[v] if u in allowed and u not in S and u not in excl
                       and u not in ext and u != v]
                rec(S | {v}, s + val[v], ext + nxt, excl)
            excl.add(v)

    rec({root}, val[root], [u for u in nb[root] if u in allowed], set())
    return found


def halves(region, val, wild, nb, depth):
    """depth >= 1: levels to check, without landing cells.  depth == 0: all levels,
    with landing cells; returns the set of cells the region's last tile can end on.
    Regions are tuples of cells; val/wild are dicts for the current board."""
    # the grid's shape is part of the key: the same cell numbers mean different
    # squares (and neighbours) on a 3x3 and a 4x4 board
    key = (len(nb), tuple((c, val[c], c in wild) for c in region), depth)
    if key in _cache:
        return _cache[key]
    if len(region) == 1:
        res = frozenset(region) if depth == 0 else True
        _cache[key] = res
        return res
    total = sum(val[c] for c in region)
    res = frozenset() if depth == 0 else False
    if total % 2 == 0:
        for A, B in _halves_of(region, val, nb):
            if len(A) == 1 and len(B) == 1 and A <= wild and B <= wild:
                continue                                  # two wildcards never merge
            a, b = tuple(sorted(A)), tuple(sorted(B))
            if depth == 1:
                res = True
                break
            ra = halves(a, val, wild, nb, depth - 1 if depth else 0)
            if not ra:
                continue
            rb = halves(b, val, wild, nb, depth - 1 if depth else 0)
            if not rb:
                continue
            if depth:
                res = True
                break
            touch = frozenset(x for x in ra if any(y in rb for y in nb[x])) | \
                frozenset(y for y in rb if any(x in ra for x in nb[y]))
            res = res | touch
    _cache[key] = res
    return res


def board_halves_ok(state, nb, depth, exact_targets=False):
    cells = tuple(i for i, v in enumerate(state) if v is not None)
    if len(cells) == 1:
        return True
    ws = x2_cells(state)
    assignments = all_targets(state) if exact_targets else count_options(state)
    for targets in assignments:
        orders = [targets] if len(ws) < 2 else [targets, targets[::-1]]
        for t in orders:
            val = {i: v for i, v in enumerate(state) if isinstance(v, int)}
            val.update(zip(ws, t))
            if halves(cells, val, frozenset(ws), nb, depth):
                return True
    return False


# ------------------------------------------------------------------ players
def after(state, i, j, m):
    s = list(state)
    s[i], s[j] = None, m
    return tuple(s)


def legal(state, nb):
    for i, a in enumerate(state):
        if a is None:
            continue
        for j in nb[i]:
            b = state[j]
            if b is not None:
                m = sumbreak.merge(a, b)
                if m is not None:
                    yield i, j, m


def feature(name, state, nb, i, j, m):
    a, b = state[i], state[j]
    s2 = after(state, i, j, m)
    if name == "count":
        if "x2" not in (a, b):
            return False
        v = b if a == "x2" else a
        return not any(v in t for t in count_options(state))
    if name.startswith("halves"):
        depth = 0 if name == "halves*" else int(name[-1])
        return not board_halves_ok(s2, nb, depth, exact_targets=(depth == 0))
    return local_feature(name, state, nb, i, j, m)


def play(grid, prefs, rng):
    rows, cols = len(grid), len(grid[0])
    nb = nbrs_for(rows, cols) if rows == cols else _nbrs(rows, cols)
    state = tuple(v for row in grid for v in row)
    while sum(v is not None for v in state) > 1:
        mv = list(legal(state, nb))
        if not mv:
            return False
        state = after(state, *min(mv, key=lambda m: tuple(feature(p, state, nb, *m) for p in prefs)
                                  + (rng.random(),)))
    return True


def _nbrs(rows, cols):
    return [[rr * cols + cc for rr, cc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1))
             if 0 <= rr < rows and 0 <= cc < cols] for r, c in (divmod(i, cols) for i in range(rows * cols))]


# ------------------------------------------------------------------ boards like the real ones
def generate_real(n, rng, wilds=2, holes=2):
    """Built backwards from one tile: split tiles in half, sometimes into (half, x2);
    stops with `holes` empty squares. Always solvable."""
    nb = nbrs_for(n, n)
    for _ in range(1000):
        state = [None] * (n * n)
        state[rng.randrange(n * n)] = 2 ** rng.randint(5, 7)
        left = wilds
        while sum(v is not None for v in state) < n * n - holes:
            opts = [(p, q) for p in range(n * n) if isinstance(state[p], int) and state[p] % 2 == 0
                    for q in nb[p] if state[q] is None]
            if not opts:
                break
            p, q = rng.choice(opts)
            half = state[p] // 2
            if left and rng.random() < 0.15:
                state[p], state[q] = (half, "x2") if rng.random() < 0.5 else ("x2", half)
                left -= 1
            else:
                state[p], state[q] = half, half
        if left == 0 and sum(v is not None for v in state) == n * n - holes:
            return [state[r * n:(r + 1) * n] for r in range(n)]
    raise RuntimeError("could not generate")


PLAYERS = {
    "local rules (island chain edge small)": ["island", "chain", "edge", "small"],
    "+ count": ["island", "count", "chain", "edge", "small"],
    "+ count + halves, 1 level": ["island", "count", "halves1", "chain", "edge", "small"],
    "+ count + halves, 2 levels": ["island", "count", "halves2", "chain", "edge", "small"],
    "+ count + halves, all levels, no landing": ["island", "count", "halves9", "chain", "edge", "small"],
    "+ count + halves, all levels + landing": ["island", "count", "halves*", "chain", "edge", "small"],
    "halves, all levels + landing, no count": ["island", "halves*", "chain", "edge", "small"],
}

if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    rng = random.Random(11)
    kinds = {
        "3x3 full": [generate(3, rng) for _ in range(count)],
        "4x4 full": [generate(4, rng) for _ in range(count)],
        "4x4 holes+2 x2": [generate_real(4, rng) for _ in range(count)],
    }
    real = {p.stem: json.loads(p.read_text())["grid"] for p in sorted((ROOT / "puzzles").glob("sumbreak_*.json"))}
    print(f"finish rate without Undo, {count} generated boards per kind; real boards played 20 times each\n")
    head = "".join(k.rjust(16) for k in kinds) + "".join(k.replace("sumbreak_", "real ").rjust(10) for k in real)
    print(f"{'player':40s}{head}{'ms/board':>10}")
    for name, prefs in PLAYERS.items():
        t = time.perf_counter()
        row = [f"{100 * sum(play(b, prefs, rng) for b in boards) / len(boards):.0f}%" for boards in kinds.values()]
        row += [f"{sum(play(g, prefs, rng) for _ in range(20)) * 5}%" for g in real.values()]
        ms = 1000 * (time.perf_counter() - t) / (3 * count + 20 * len(real))
        print(f"{name:40s}" + "".join(x.rjust(16) for x in row[:3]) + "".join(x.rjust(10) for x in row[3:])
              + f"{ms:10.1f}")
