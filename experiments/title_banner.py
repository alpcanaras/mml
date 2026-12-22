"""Does a notification that names another game fool the game detection?

Covers the title of every sample screenshot with a made-up banner that mentions the wrong game
and checks that the right game is still found from the board below it.

Usage:  .venv/bin/python -m experiments.title_banner [names...]
"""
import json
import sys
from pathlib import Path

import cv2

from readers.common import detect_game, load

ROOT = Path(__file__).resolve().parent.parent


def cover_title(rgb, wrong):
    H, W = rgb.shape[:2]
    img = rgb.copy()
    cv2.rectangle(img, (int(0.02 * W), int(0.056 * H)), (int(0.98 * W), int(0.138 * H)), (135, 135, 138), -1)
    for i, text in enumerate((f"{wrong} chat", f"who did {wrong} and Pinpoint today? hint please")):
        cv2.putText(img, text, (int(0.16 * W), int((0.085 + 0.025 * i) * H)), cv2.FONT_HERSHEY_SIMPLEX,
                    W / 1100, (255, 255, 255), max(1, W // 500), cv2.LINE_AA)
    return img


if __name__ == "__main__":
    names = tuple(sys.argv[1:])
    right = total = 0
    for f in sorted((ROOT / "puzzles").glob("*.json")):
        if names and not f.stem.startswith(names):
            continue
        p = json.loads(f.read_text())
        got = detect_game(cover_title(load(ROOT / p["source"]), "Zip" if p["game"] == "queens" else "Queens"))
        total, right = total + 1, right + (got == p["game"])
        if got != p["game"]:
            print(f"WRONG  {f.stem}: found {got}")
    print(f"{right}/{total} right")
