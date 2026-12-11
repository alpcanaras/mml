"""Solve a Tango puzzle file step by step, printing which rule placed which piece.

Usage:  .venv/bin/python explain_tango.py puzzles/tango_01.json
"""
import json
import sys
import time
from collections import Counter

from solvers import tango_human

SYM = {"S": "*", "M": "(", ".": "_"}     # same notation as the notes: * sun, ( moon


def main(path):
    p = json.loads(open(path).read())
    t = time.perf_counter()
    sol, steps, how = tango_human.solve(p["grid"], p["constraints"])
    ms = (time.perf_counter() - t) * 1000
    for i, (rule, placed) in enumerate(steps, 1):
        cells = ", ".join(f"r{r}c{c}={SYM[v]}" for (r, c), v in placed)
        print(f"{i:2d}. {rule:48s} {cells}")
    print()
    for row in sol:
        print("   " + " ".join(SYM[ch] for ch in row))
    count = Counter()
    for rule, placed in steps:
        count[rule] += len(placed)
    print(f"\nSolved by: {how}   ({len(steps)} steps, {ms:.1f} ms)"
          + ("   matches expected" if sol == p.get("expected") else ""))
    for rule, k in count.most_common():
        print(f"   {k:2d} pieces  {rule}")


if __name__ == "__main__":
    main(sys.argv[1])
