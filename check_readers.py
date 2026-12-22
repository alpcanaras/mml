"""Read every sample screenshot with its game's reader and compare with the hand-typed puzzle.

Usage:  .venv/bin/python check_readers.py              all boards
        .venv/bin/python check_readers.py zip wend_07  only files starting with these names
"""
import json
import sys
import time
from pathlib import Path

from readers.common import detect_game, load
from readers.games import READERS

ROOT = Path(__file__).parent


def norm(key, v):
    """Order doesn't matter for lists of numbers, clues and constraints."""
    if key in ("numbers", "constraints", "walls"):
        return sorted(map(tuple, v))
    if key == "clues":
        return sorted((tuple(c["cell"]), c["shape"], c["size"]) for c in v)
    return v


if __name__ == "__main__":
    names = tuple(sys.argv[1:])
    passed = total = 0
    for pf in sorted((ROOT / "puzzles").glob("*.json")):
        if names and not pf.stem.startswith(names):
            continue
        exp = json.loads(pf.read_text())
        # more_sources: other screenshots of the same board, e.g. with something covering part of it
        for src in [exp["source"]] + exp.get("more_sources", []):
            rgb = load(ROOT / src)
            t0 = time.perf_counter()
            game = detect_game(rgb)
            t1 = time.perf_counter()
            puzzle = READERS[exp["game"]](rgb)[0]
            t2 = time.perf_counter()
            bad = [k for k in puzzle if k != "game" and norm(k, puzzle[k]) != norm(k, exp.get(k))]
            ok = game == exp["game"] and not bad
            total, passed = total + 1, passed + ok
            print(f"{'PASS' if ok else 'FAIL'}  {Path(src).stem:26s} game={game or '-':11s} "
                  f"detect {1000 * (t1 - t0):4.0f} ms, read {1000 * (t2 - t1):4.0f} ms")
            for k in bad:
                print(f"      {k}: got      {puzzle[k]}\n      {' ' * len(k)}  expected {exp.get(k)}")
    print(f"{passed}/{total} screenshots pass")
