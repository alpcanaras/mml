"""Run every solver on the puzzles in puzzles/, compare with the known answers, time them.

Usage:  .venv/bin/python check_solvers.py              all boards
        .venv/bin/python check_solvers.py zip wend_07  only files starting with these names
"""
import json
import sys
import time
from pathlib import Path

from queens.solver import solve as solve_queens
from solvers import minisudoku, patches, sumbreak, tango, wend, zip_human, zip_path

PUZZLES = Path(__file__).parent / "puzzles"


def timed(fn, *args, **kw):
    t = time.perf_counter()
    out = fn(*args, **kw)
    return out, (time.perf_counter() - t) * 1000


def check_queens(p):
    sols, ms = timed(solve_queens, p["regions"])
    ok = len(sols) == 1 and sols[0] == p["expected"]
    return ok, ms, f"{len(sols)} solution(s); {len(p['regions'])} queens, {2 * len(p['regions'])} taps", sols[:1]


def check_tango(p):
    sols, ms = timed(tango.solve, p["grid"], p["constraints"])
    ok = len(sols) == 1 and sols[0] == p["expected"]
    plan = tango.taps(p["grid"], sols[0]) if sols else []
    return ok, ms, f"{len(sols)} solution(s); {len(plan)} cells, {sum(t for *_, t in plan)} taps", sols[:1]


def check_minisudoku(p):
    sols, ms = timed(minisudoku.solve, p["grid"])
    ok = len(sols) == 1 and all(e in ".0" or e == s
                                for er, sr in zip(p["expected_partial"], sols[0]) for e, s in zip(er, sr))
    plan = minisudoku.taps(p["grid"], sols[0]) if sols else []
    return ok, ms, f"{len(sols)} solution(s); {len(plan)} cells, {2 * len(plan)} taps", sols[:1]


def check_zip(p):
    sols, ms = timed(zip_path.solve, p["rows"], p["cols"], p["numbers"], p["walls"])
    ok = len(sols) == 1 and [list(x) for x in sols[0]] == p["expected_path"]
    corners = zip_path.drag_points(sols[0]) if sols else []
    # the rule-based solver must agree, both with "try it" and as rules-then-search
    for tiers in (2, 1):
        path, _, how = zip_human.solve(p["rows"], p["cols"], p["numbers"], p["walls"], tiers=tiers)
        ok = ok and [list(x) for x in path] == p["expected_path"]
    return ok, ms, f"{len(sols)} solution(s); one drag through {len(corners)} corner points", [corners]


def check_patches(p):
    sols, ms = timed(patches.solve, p["rows"], p["cols"], p["clues"])
    ok = len(sols) == 1 and [list(r) for r in sols[0]] == p["expected"]
    return ok, ms, f"{len(sols)} solution(s); {len(p['clues'])} drags", sols[:1]


def check_sumbreak(p):
    moves, ms = timed(sumbreak.solve, p["grid"])
    ok = moves is not None and sumbreak.replay(p["grid"], moves)   # legal swipes, one tile left
    info = f"{len(moves)} swipes replay to one tile; pointer moves {sumbreak.travel(moves):.1f} cells between them" \
        if ok else "no valid answer"
    return ok, ms, info, [moves]


def check_wend(p):
    ranks, load_ms = timed(wend.load_words)
    sols, ms = timed(wend.solve, p["grid"], p["lengths"], ranks)
    best = sorted(w for w, _ in sols[0]) if sols else []
    ok = best == sorted(p["expected_words"])
    return ok, ms, f"{len(sols)} cover(s) found, best = {' '.join(best)} (word list load {load_ms:.0f} ms)", [best]


CHECKS = {"queens": check_queens, "tango": check_tango, "minisudoku": check_minisudoku, "zip": check_zip,
          "patches": check_patches, "sumbreak": check_sumbreak, "wend": check_wend}

if __name__ == "__main__":
    names = tuple(sys.argv[1:])
    for f in sorted(PUZZLES.glob("*.json")):
        if names and not f.stem.startswith(names):
            continue
        p = json.loads(f.read_text())
        ok, ms, info, shown = CHECKS[p["game"]](p)
        print(f"{'PASS' if ok else 'FAIL'}  {f.stem:16s} {ms:9.2f} ms   {info}")
        for s in shown:
            print(f"      {s}")
