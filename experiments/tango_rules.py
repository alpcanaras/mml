"""How far do the player's Tango rules get on their own?

Generates random 6x6 Tango puzzles with exactly one solution, then solves each with
  tier 1 (player's rules), tier 1+2 (+ line logic), tier 1+2+3 (+ try it).

Two kinds of puzzles:
  generous - clues added at random until the solution is unique (closer to daily puzzles)
  minimal  - then every clue that isn't needed is removed (the hardest possible)

Usage:  .venv/bin/python -m experiments.tango_rules [count]
"""
import random
import sys
import time
from collections import Counter

from solvers import tango, tango_human

N = 6


def random_solution(rng):
    pats = tango_human.valid_patterns(N)
    rows = []

    def cols_ok():
        for c in range(N):
            col = [row[c] for row in rows]
            if col.count("S") > N // 2 or col.count("M") > N // 2:
                return False
            if any(col[i] == col[i + 1] == col[i + 2] for i in range(len(col) - 2)):
                return False
        return True

    def fill():
        if len(rows) == N:
            return True
        for p in rng.sample(pats, len(pats)):
            rows.append(p)
            if cols_ok() and fill():
                return True
            rows.pop()
        return False

    fill()
    return ["".join(r) for r in rows]


def build(sol, clues):
    grid = [["."] * N for _ in range(N)]
    cons = []
    for cl in clues:
        if cl[0] == "cell":
            grid[cl[1]][cl[2]] = sol[cl[1]][cl[2]]
        else:
            r1, c1, r2, c2 = cl[1:]
            cons.append([r1, c1, r2, c2, "=" if sol[r1][c1] == sol[r2][c2] else "x"])
    return ["".join(r) for r in grid], cons


def make_puzzle(sol, rng, minimal):
    clues = ([("cell", r, c) for r in range(N) for c in range(N)]
             + [("sign", r, c, r, c + 1) for r in range(N) for c in range(N - 1)]
             + [("sign", r, c, r + 1, c) for r in range(N - 1) for c in range(N)])
    rng.shuffle(clues)
    chosen = []
    for cl in clues:
        chosen.append(cl)
        if len(tango.solve(*build(sol, chosen))) == 1:
            break
    if minimal:
        for cl in list(chosen):
            trial = [x for x in chosen if x is not cl]
            if len(tango.solve(*build(sol, trial))) == 1:
                chosen = trial
    return build(sol, chosen)


def study(count, minimal, rng):
    solved = Counter()
    pieces = Counter()
    n_clues = []
    t_total = 0.0
    t_search = []
    for _ in range(count):
        sol = random_solution(rng)
        grid, cons = make_puzzle(sol, rng, minimal)
        n_clues.append((sum(ch != "." for row in grid for ch in row), len(cons)))
        t = time.perf_counter()
        assert tango.solve(grid, cons, limit=1)[0] == sol      # plain trial and error
        t_search.append((time.perf_counter() - t) * 1000)
        for tiers in (1, 2, 3):
            t = time.perf_counter()
            out, steps, how = tango_human.solve(grid, cons, tiers=tiers, fallback=False)
            if tiers == 3:
                t_total += time.perf_counter() - t
            if how == "rules":
                assert out == sol
                solved[tiers] += 1
                if tiers == 3:
                    for rule, placed in steps:
                        pieces[rule] += len(placed)
                break
        else:
            solved["search"] += 1
    kind = "minimal" if minimal else "generous"
    g = sum(a for a, _ in n_clues) / count
    s = sum(b for _, b in n_clues) / count
    print(f"\n{kind} puzzles: {count}  (avg {g:.1f} given pieces + {s:.1f} signs)")
    print(f"  your rules alone        : {solved[1]:4d}  ({100 * solved[1] / count:.0f}%)")
    print(f"  + line logic            : {solved[2]:4d}  ({100 * solved[2] / count:.0f}%)")
    print(f"  + try it                : {solved[3]:4d}  ({100 * solved[3] / count:.0f}%)")
    print(f"  still needed guessing   : {solved['search']:4d}  ({100 * solved['search'] / count:.0f}%)")
    print(f"  avg time with all tiers : {1000 * t_total / count:.1f} ms")
    ts = sorted(t_search)
    print(f"  trial and error         : avg {sum(ts) / count:.2f} ms, median {ts[count // 2]:.2f} ms, "
          f"slowest {ts[-1]:.1f} ms")
    total = sum(pieces.values())
    print("  share of pieces placed (boards solved without guessing):")
    for rule, k in pieces.most_common():
        print(f"    {100 * k / total:5.1f}%  {rule}")


if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    rng = random.Random(11)
    study(count, minimal=False, rng=rng)
    study(count, minimal=True, rng=rng)
