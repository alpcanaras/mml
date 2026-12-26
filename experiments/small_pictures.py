"""Does MML ever play a wrong answer when the picture is poor?

Shrinks every sample to the width of a small screen recording, saves it as a JPEG, then reads and
solves it. "refused" is fine (MML can look again), "WRONG" is not.

Usage:  .venv/bin/python -m experiments.small_pictures [names...]
"""
import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np

from play import answer
from readers.common import load
from readers.games import READERS
from solvers import sumbreak

ROOT = Path(__file__).resolve().parent.parent
WIDTHS = (588, 444, 296)


def shrink(rgb, width, quality=75):
    h = round(rgb.shape[0] * width / rgb.shape[1])
    small = cv2.resize(rgb, (width, h), interpolation=cv2.INTER_AREA)
    ok, jpg = cv2.imencode(".jpg", small[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, quality])
    return np.ascontiguousarray(cv2.imdecode(jpg, cv2.IMREAD_COLOR)[..., ::-1])


def outcome(job):
    file, width = job
    p = json.loads(Path(file).read_text())
    rgb = load(ROOT / p["source"])
    if rgb.shape[1] <= width:
        return file, width, None, ""
    try:
        got = answer(p["game"], READERS[p["game"]](shrink(rgb, width))[0])
    except (ValueError, IndexError) as e:
        return file, width, "refused", str(e)
    if p["game"] == "sumbreak":
        same = sumbreak.replay(p["grid"], got)
    elif p["game"] in ("patches", "wend"):                # one entry per clue or word, in any order
        same = sorted(map(str, got)) == sorted(map(str, answer(p["game"], p)))
    else:
        same = got == answer(p["game"], p)
    return file, width, "right" if same else "WRONG", ""


if __name__ == "__main__":
    names = tuple(sys.argv[1:])
    files = [str(f) for f in sorted((ROOT / "puzzles").glob("*.json")) if not names or f.stem.startswith(names)]
    with ProcessPoolExecutor(4) as pool:
        results = [r for r in pool.map(outcome, [(f, w) for w in WIDTHS for f in files]) if r[2]]
    for w in WIDTHS:
        c = Counter(r[2] for r in results if r[1] == w)
        print(f"{w} pixels wide: {c['right']}/{sum(c.values())} right, {c['refused']} refused, {c['WRONG']} WRONG")
    for f, w, what, why in results:
        if what != "right":
            print(f"  {what}  {Path(f).stem} at {w}: {why}")
