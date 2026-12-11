"""How far do the named Zip rules get on their own?

Generates random Zip puzzles with exactly one answer, then solves each with
  - zip_path.solve           plain search
  - zip_human.solve          rules, then "try it", then search
  - zip_human without the pocket rule, to see what the pocket rule adds
  - zip_human with rules only (no "try it"), then search: is that faster than plain search?

Puzzle making: a random line through every cell (start from a snake, then "backbite"
moves reshape it), numbers on some of its cells, walls on some sides it does not use.
Numbers are added where another answer leaves the line, until the answer is unique,
then every number the answer does not need is taken away again.

Usage: python -m experiments.zip_rules [boards per style] [size]
"""
import random
import sys
import time
from collections import Counter

from solvers import zip_human, zip_path

ALL = [name for name, _ in zip_human.RULES]
NO_POCKET = [name for name in ALL if name != "pocket rule"]


def random_line(rows, cols, rng):
    path = [(r, c if r % 2 == 0 else cols - 1 - c) for r in range(rows) for c in range(cols)]
    for _ in range(30 * rows * cols):
        if rng.random() < 0.5:
            path.reverse()
        r, c = path[-1]
        nbrs = [(r + dr, c + dc) for dr, dc in ((0, 1), (1, 0), (0, -1), (-1, 0))
                if 0 <= r + dr < rows and 0 <= c + dc < cols]
        i = path.index(rng.choice(nbrs))
        if i < len(path) - 2:
            path = path[:i + 1] + path[i + 1:][::-1]
    return path


def make_puzzle(rows, cols, rng, n_numbers, n_walls):
    path = random_line(rows, cols, rng)
    n = len(path)
    marked = {0, n - 1} | set(rng.sample(range(1, n - 1), max(0, n_numbers - 2)))
    used = {frozenset(p) for p in zip(path, path[1:])}
    sides = [((r, c), (r + dr, c + dc)) for r in range(rows) for c in range(cols)
             for dr, dc in ((0, 1), (1, 0)) if r + dr < rows and c + dc < cols]
    free = [s for s in sides if frozenset(s) not in used]
    walls = [[*a, *b] for a, b in rng.sample(free, min(n_walls, len(free)))]
    def numbered(m):
        return [[*path[i], k + 1] for k, i in enumerate(sorted(m))]

    while True:
        sols = zip_path.solve(rows, cols, numbered(marked), walls, limit=2)
        if len(sols) == 1:
            break
        # like a puzzle maker: put the next number where another answer leaves the line
        other = next(s for s in sols if s != path)
        differ = [i for i in range(1, n - 1) if other[i] != path[i] and i not in marked]
        marked.add(rng.choice(differ))
    # then take away every number the answer does not need
    for i in rng.sample(sorted(marked - {0, n - 1}), len(marked) - 2):
        if len(zip_path.solve(rows, cols, numbered(marked - {i}), walls, limit=2)) == 1:
            marked.discard(i)
    return numbered(marked), walls, path


def study(style, count, size, seed):
    rng = random.Random(seed)
    tiers, tiers_np = Counter(), Counter()
    tries, tries_np = 0, 0
    drawn = Counter()
    pocket_changes = 0
    t_search, t_rules, t_mixed = [], [], []
    sizes = []
    for _ in range(count):
        if style == "like the samples":
            numbers, walls, line = make_puzzle(size, size, rng, rng.randint(4, 8), rng.randint(0, 8))
        else:
            numbers, walls, line = make_puzzle(size, size, rng, 3, 0)
        sizes.append((len(numbers), len(walls)))
        t = time.perf_counter()
        zip_path.solve(size, size, numbers, walls, limit=1)
        t_search.append(time.perf_counter() - t)
        t = time.perf_counter()
        path, steps, how = zip_human.solve(size, size, numbers, walls)
        t_rules.append(time.perf_counter() - t)
        assert path == line, "rule solver disagrees with the generator"
        t = time.perf_counter()
        mixed, _, _ = zip_human.solve(size, size, numbers, walls, tiers=1)
        t_mixed.append(time.perf_counter() - t)
        assert mixed == line
        tiers[how] += 1
        tries += sum(1 for rule, _ in steps if rule == "try it")
        for rule, ch in steps:
            drawn[rule] += sum(1 for _, w in ch if w == "draw")
            if rule == "pocket rule":
                pocket_changes += len(ch)
        _, steps_np, how_np = zip_human.solve(size, size, numbers, walls, rules=NO_POCKET)
        tiers_np[how_np] += 1
        tries_np += sum(1 for rule, _ in steps_np if rule == "try it")

    def ms(xs):
        xs = sorted(xs)
        return f"avg {1000 * sum(xs) / len(xs):6.1f}  median {1000 * xs[len(xs) // 2]:6.1f}  slowest {1000 * xs[-1]:7.1f} ms"

    avg_n = sum(a for a, _ in sizes) / count
    avg_w = sum(b for _, b in sizes) / count
    print(f"\n{style}: {count} puzzles {size}x{size}, avg {avg_n:.1f} numbers, {avg_w:.1f} walls")
    for name, tally, n_try in (("all rules", tiers, tries), ("without pocket rule", tiers_np, tries_np)):
        print(f"  {name:20s} " + "   ".join(f"{h}: {100 * tally[h] / count:3.0f}%"
                                            for h in ("rules alone", "rules + try it", "search"))
              + f"   ({n_try / count:.1f} tries per board)")
    total = sum(drawn.values())
    print("  links drawn by: " + ", ".join(f"{r} {100 * k / total:.0f}%" for r, k in drawn.most_common() if k))
    print(f"  pocket rule: {pocket_changes} sides decided in total")
    print(f"  plain search   {ms(t_search)}")
    print(f"  rules solver   {ms(t_rules)}")
    print(f"  rules, then search (no try it)   {ms(t_mixed)}")


if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 50
    size = int(sys.argv[2]) if len(sys.argv) > 2 else 7
    study("like the samples", count, size, seed=1)
    study("no walls", count, size, seed=2)
