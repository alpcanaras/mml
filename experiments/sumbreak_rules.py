"""Is there a heuristic for Sumbreak? Rule-based players (no Undo) on generated boards.

Boards are generated backwards from one tile: repeatedly split a tile v into two
v/2 tiles side by side (or into v/2 and a 'x2' wildcard) until the grid is full.
That guarantees every board can be solved.

Players pick one swipe at a time and never undo. Each player is a list of
preferences applied in order (ties broken at random):
  island    never make a swipe that splits the tiles into separate groups
  small     smallest pair first
  chain     the result lands next to a tile of the same value (2+2 next to a 4)
  edge      empty the square with the fewest tile neighbours (edges/corners first)
  anchor    don't move the largest tile (it waits for the final swipe)
  look1     avoid swipes after which no safe swipe is left

Usage:  .venv/bin/python -m experiments.sumbreak_rules [boards_per_size]
"""
import random
import sys
from collections import Counter

from solvers import sumbreak


def nbrs_for(rows, cols):
    out = []
    for i in range(rows * cols):
        r, c = divmod(i, cols)
        out.append([rr * cols + cc for rr, cc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1))
                    if 0 <= rr < rows and 0 <= cc < cols])
    return out


def generate(n, rng, wildcard_chance=0.5):
    nb = nbrs_for(n, n)
    size = n * n
    k0 = (size - 1).bit_length()
    for _ in range(1000):
        state = [None] * size
        state[rng.randrange(size)] = 2 ** rng.randint(k0 + 1, k0 + 3)
        wild_left = 1 if rng.random() < wildcard_chance else 0
        while None in state:
            opts = [(p, q) for p in range(size) if isinstance(state[p], int) and state[p] % 2 == 0
                    for q in nb[p] if state[q] is None]
            if not opts:
                break
            p, q = rng.choice(opts)
            half = state[p] // 2
            if wild_left and rng.random() < 1 / size:
                state[p], state[q] = half, "x2"      # forward: swipe x2 onto p
                wild_left = 0
            else:
                state[p], state[q] = half, half      # forward: swipe q onto p
        if None not in state:
            return [state[r * n:(r + 1) * n] for r in range(n)]
    raise RuntimeError("could not generate")


def connected(state, nb):
    tiles = [i for i, v in enumerate(state) if v is not None]
    seen, stack = {tiles[0]}, [tiles[0]]
    while stack:
        u = stack.pop()
        for v in nb[u]:
            if state[v] is not None and v not in seen:
                seen.add(v)
                stack.append(v)
    return len(seen) == len(tiles)


def moves(state, nb):
    for i, a in enumerate(state):
        if a is None:
            continue
        for j in nb[i]:
            b = state[j]
            if b is not None:
                m = sumbreak.merge(a, b)
                if m is not None:
                    yield i, j, m


def after(state, i, j, m):
    s = list(state)
    s[i], s[j] = None, m
    return tuple(s)


def tiles_left(state):
    return sum(v is not None for v in state)


def feature(name, state, nb, i, j, m):
    """One preference score for swipe i -> j (lower is better)."""
    s2 = after(state, i, j, m)
    a, b = state[i], state[j]
    if name == "island":
        return tiles_left(s2) > 1 and not connected(s2, nb)
    if name == "small":
        return a if isinstance(a, int) else b
    if name == "chain":
        return not any(s2[k] == m for k in nb[j])
    if name == "edge":
        return sum(s2[k] is not None for k in nb[i])
    if name == "anchor":
        nums = [v for v in state if isinstance(v, int)]
        return a == max(nums) and nums.count(a) == 1
    if name == "look1":
        return not (tiles_left(s2) == 1 or any(connected(after(s2, *mv), nb) for mv in moves(s2, nb)))
    raise KeyError(name)


def play(grid, prefs, rng):
    n = len(grid)
    nb = nbrs_for(n, n)
    state = tuple(v for row in grid for v in row)
    while tiles_left(state) > 1:
        mv = list(moves(state, nb))
        if not mv:
            return False
        def key(m):
            return tuple(feature(p, state, nb, *m) for p in prefs) + (rng.random(),)
        state = after(state, *min(mv, key=key))
    return True


PLAYERS = {
    "random legal swipes": [],
    "island": ["island"],
    "island + small": ["island", "small"],
    "island + anchor (largest waits)": ["island", "anchor"],
    "island + chain": ["island", "chain"],
    "island + chain + edge": ["island", "chain", "edge"],
    "island + chain + edge + small": ["island", "chain", "edge", "small"],
    "island + look1 + chain + edge": ["island", "look1", "chain", "edge"],
}

if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    rng = random.Random(7)
    sizes = (3, 4, 5)
    boards = {n: [generate(n, rng) for _ in range(count)] for n in sizes}
    # generated backwards from one tile, so always solvable; spot-check the small ones
    assert all(sumbreak.solve(b) is not None for b in boards[3][:50])
    print(f"{count} boards per size, finish rate without Undo\n")
    print(f"{'player':36s}" + "".join(f"{n}x{n}".rjust(8) for n in sizes))
    for name, prefs in PLAYERS.items():
        row = []
        for n in sizes:
            wins = sum(play(b, prefs, rng) for b in boards[n])
            row.append(f"{100 * wins / count:6.0f}%")
        print(f"{name:36s}" + "".join(x.rjust(8) for x in row))
    wild = Counter(any("x2" in r for r in b) for n in sizes for b in boards[n])
    print(f"\nboards with a x2 wildcard: {wild[True]} of {sum(wild.values())}")
    print("example 3x3:", boards[3][0])
