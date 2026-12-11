"""Solve a Zip puzzle file step by step, printing which rule drew which link.

Usage:  .venv/bin/python explain_zip.py puzzles/zip_02.json [--all]
        --all also lists the sides that were closed, not only the links drawn
"""
import json
import sys
import time
from collections import Counter

from solvers import zip_human


def draw(rows, cols, numbers, path):
    """Text picture of the line: numbers in their cells, links as - and |."""
    num = {(r, c): k for r, c, k in numbers}
    links = {frozenset((a, b)) for a, b in zip(path, path[1:])}
    out = []
    for r in range(rows):
        line, below = "", ""
        for c in range(cols):
            line += f"{num[(r, c)]:>2}" if (r, c) in num else " o"
            line += "--" if frozenset(((r, c), (r, c + 1))) in links else "  "
            below += " |  " if frozenset(((r, c), (r + 1, c))) in links else "    "
        out.append("   " + line.rstrip())
        if r < rows - 1:
            out.append("   " + below.rstrip())
    return "\n".join(out)


def main(path, show_all=False):
    p = json.loads(open(path).read())
    t = time.perf_counter()
    sol, steps, how = zip_human.solve(p["rows"], p["cols"], p["numbers"], p["walls"])
    ms = (time.perf_counter() - t) * 1000
    drawn = Counter()
    k = 0
    for rule, changes in steps:
        links = [n for n, what in changes if what == "draw"]
        drawn[rule] += len(links)
        if not links and not show_all:
            continue
        k += 1
        text = "draw " + ", ".join(links) if links else "close " + ", ".join(n for n, _ in changes)
        if links and show_all and len(links) < len(changes):
            text += "   (close " + ", ".join(n for n, w in changes if w == "close") + ")"
        print(f"{k:2d}. {rule:13s} {text}")
    print()
    if sol:
        print(draw(p["rows"], p["cols"], p["numbers"], sol))
    expected = [tuple(x) for x in p.get("expected_path", [])]
    print(f"\nSolved by: {how}   ({ms:.0f} ms)" + ("   matches expected" if sol == expected else ""))
    total = sum(drawn.values())
    for rule, n in drawn.most_common():
        if n:
            print(f"   {n:2d} of {total} links  {rule}")


if __name__ == "__main__":
    main(sys.argv[1], "--all" in sys.argv)
