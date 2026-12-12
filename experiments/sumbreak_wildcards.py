"""Usage:  .venv/bin/python -m experiments.sumbreak_wildcards

Build boards backwards from one final tile, so each is guaranteed solvable, with a
wildcard as the LAST move in many of them; check the solver finds a valid answer."""
import random, time
from solvers.sumbreak import solve, merge

def unmerge_options(m, rng):
    opts = []
    if m % 2 == 0:
        opts.append((m // 2, m // 2))
    if m % 2 == 0:
        opts.append(("x2", m // 2))
    for k in (1, 2, 3):
        if m - k > 0:
            opts.append((f"+{k}", m - k))
        opts.append((f"-{k}", m + k))
    return opts

def build(rng, size=4, tiles=10, final=None, wild_last=True, max_wild=2):
    final = final or rng.choice([16, 32, 64, 31, 33, 48])
    grid = {(rng.randrange(size), rng.randrange(size)): final}
    wilds, first, tries = 0, True, 0
    while len(grid) < tiles:
        tries += 1
        if tries > 500:                      # stuck (e.g. only odd tiles left, no wildcards allowed)
            return None
        cell = rng.choice([c for c, v in grid.items() if isinstance(v, int)])
        r, c = cell
        empty = [(r + dr, c + dc) for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1))
                 if 0 <= r + dr < size and 0 <= c + dc < size and (r + dr, c + dc) not in grid]
        if not empty:
            continue
        m = grid[cell]
        opts = unmerge_options(m, rng)
        if first and wild_last:
            opts = [o for o in opts if isinstance(o[0], str)]
        elif wilds >= max_wild:
            opts = [o for o in opts if not isinstance(o[0], str)]
        else:
            opts = [o for o in opts if not isinstance(o[0], str)] * 4 + [o for o in opts if isinstance(o[0], str)]
        if not opts:
            continue
        a, b = rng.choice(opts)
        if isinstance(a, str):
            wilds += 1
        if not isinstance(a, str) and (a < 1 or b < 1):
            continue
        other = rng.choice(empty)
        # the swipe went from 'other' onto 'cell' (result landed on cell): either tile may be the wildcard
        if rng.random() < 0.5:
            grid[other], grid[cell] = a, b
        else:
            grid[other], grid[cell] = b, a
        first = False
    return [[grid.get((r, c)) for c in range(size)] for r in range(size)]

def valid(grid, moves):
    g = [row[:] for row in grid]
    for (a, b) in moves:
        va, vb = g[a[0]][a[1]], g[b[0]][b[1]]
        if va is None or vb is None or abs(a[0] - b[0]) + abs(a[1] - b[1]) != 1:
            return False
        m = merge(va, vb)
        if m is None:
            return False
        g[b[0]][b[1]], g[a[0]][a[1]] = m, None
    return sum(v is not None for row in g for v in row) == 1

rng = random.Random(7)
for label, kw in [("wildcard is the last move", dict(wild_last=True)),
                  ("wildcards anywhere", dict(wild_last=False))]:
    found = ok = 0; times = []; last_wild = 0
    for _ in range(300):
        g = None
        while g is None:
            g = build(rng, **kw)
        t = time.perf_counter(); mv = solve(g); times.append(1000 * (time.perf_counter() - t))
        found += mv is not None
        ok += mv is not None and valid(g, mv)
        if mv:
            (a, b) = mv[-1]
            last_wild += isinstance(g[a[0]][a[1]], str) or isinstance(g[b[0]][b[1]], str)
    times.sort()
    print(f"{label:28s} 300 boards: solved {found}, valid {ok}, solver ended on a wildcard {last_wild}; "
          f"median {times[150]:.1f} ms, slowest {times[-1]:.0f} ms")
ex = None
r3 = random.Random(3)
while ex is None:
    ex = build(r3, wild_last=True)
print("example:", ex, "->", solve(ex)[-1])
