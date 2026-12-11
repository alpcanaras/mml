"""Read every sample screenshot with its game's reader and compare with the hand-typed puzzle.

Usage:  .venv/bin/python check_readers.py
"""
import json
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
    for pf in sorted((ROOT / "puzzles").glob("*.json")):
        exp = json.loads(pf.read_text())
        rgb = load(ROOT / exp["source"])
        t0 = time.perf_counter()
        game = detect_game(rgb)
        t1 = time.perf_counter()
        puzzle, _ = READERS[game](rgb)
        t2 = time.perf_counter()
        bad = [k for k in puzzle if k != "game" and norm(k, puzzle[k]) != norm(k, exp.get(k))]
        print(f"{'PASS' if game == exp['game'] and not bad else 'FAIL'}  {pf.stem:16s} game={game:11s} "
              f"detect {1000 * (t1 - t0):4.0f} ms, read {1000 * (t2 - t1):4.0f} ms")
        for k in bad:
            print(f"      {k}: got      {puzzle[k]}\n      {' ' * len(k)}  expected {exp.get(k)}")
