"""Wend: split the open cells of a letter grid into words.
Each word is traced through touching cells (no diagonals), every open cell is
used exactly once, grey cells ('#') are walls. The app shows how many words
there are and how long each is.

Input on the phone: one drag per word, from its first letter to its last.

Search:
  1. walk the grid from every cell, following a letter tree (trie) of the
     word list, to find every word that can be traced
  2. pick traced words that cover the grid exactly once (exact cover)
  3. if several covers work, prefer the one made of the most common words
"""
import re
from collections import Counter
from pathlib import Path

WORDS_FILE = Path(__file__).resolve().parent.parent / "data" / "downloads" / "wend-words.js"


def load_words(path=WORDS_FILE):
    """Word list sorted by frequency -> {word: rank} (0 = most common)."""
    text = Path(path).read_text(encoding="utf-8")
    body = re.search(r'"([A-Z ]+)"', text).group(1)
    ranks = {}
    for i, w in enumerate(body.split()):
        ranks.setdefault(w, i)
    return ranks


def build_trie(words):
    root = {}
    for w in words:
        node = root
        for ch in w:
            node = node.setdefault(ch, {})
        node["$"] = w
    return root


def traceable_words(grid, trie, lengths):
    """Every (word, path) that can be traced in the grid."""
    rows, cols = len(grid), len(grid[0])
    found = []

    def walk(r, c, node, path, used):
        node = node.get(grid[r][c])
        if node is None:
            return
        path.append((r, c))
        used.add((r, c))
        if "$" in node and len(path) in lengths:
            found.append((node["$"], tuple(path)))
        if len(path) < max(lengths):
            for rr, cc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if 0 <= rr < rows and 0 <= cc < cols and grid[rr][cc] != "#" and (rr, cc) not in used:
                    walk(rr, cc, node, path, used)
        path.pop()
        used.discard((r, c))

    for r in range(rows):
        for c in range(cols):
            if grid[r][c] != "#":
                walk(r, c, trie, [], set())
    return found


def solve(grid, lengths, ranks=None, limit=200):
    """grid: list of strings, '#' = wall.  lengths: word lengths shown in the app.
    Returns solutions (lists of (word, path)), most common words first."""
    ranks = ranks or load_words()
    letters = set("".join(grid)) - {"#"}
    need = Counter(lengths)
    words = [w for w in ranks if len(w) in need and set(w) <= letters]
    found = traceable_words(grid, build_trie(words), set(need))

    rows, cols = len(grid), len(grid[0])
    open_cells = [(r, c) for r in range(rows) for c in range(cols) if grid[r][c] != "#"]
    by_cell = {cell: [] for cell in open_cells}
    for word, path in found:
        by_cell[path[0]].append((word, path))     # indexed by first cell...
        for cell in path[1:]:
            by_cell[cell].append((word, path))     # ...and every other cell it covers

    solutions, chosen, used = [], [], set()

    def search(left):
        if len(solutions) >= limit:
            return
        free = [cell for cell in open_cells if cell not in used]
        if not free:
            solutions.append(list(chosen))
            return
        # the free cell with the fewest words that could still cover it
        best = None
        for cell in free:
            opts = [(w, p) for w, p in by_cell[cell]
                    if left[len(p)] and not used.intersection(p)]
            if best is None or len(opts) < len(best[1]):
                best = (cell, opts)
                if not opts:
                    return
        for w, p in best[1]:
            chosen.append((w, p))
            used.update(p)
            left[len(p)] -= 1
            search(left)
            left[len(p)] += 1
            used.difference_update(p)
            chosen.pop()

    search(need.copy())
    # de-duplicate covers that use the same words with the same cells, rank by commonness
    unique = {}
    for sol in solutions:
        key = frozenset((w, frozenset(p)) for w, p in sol)
        unique.setdefault(key, sorted(sol))
    return sorted(unique.values(), key=lambda sol: sum(ranks[w] for w, _ in sol))
