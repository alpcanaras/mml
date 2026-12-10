"""Patches: cut the grid into rectangles, one per clue.
Each clue sits inside its rectangle and says its shape (square, tall, wide or any)
and sometimes its exact size in cells.

Input on the phone: drag across each rectangle (corner to corner).

Search: list every rectangle each clue could be, then fill the grid like a
jigsaw (exact cover): always cover the first empty cell, backtrack when stuck.
"""


def shape_ok(h, w, shape):
    return (shape == "any" or (shape == "square" and h == w)
            or (shape == "tall" and h > w) or (shape == "wide" and w > h))


def candidates(rows, cols, clues):
    """For every clue, all rectangles (r0, c0, r1, c1) it could be."""
    clue_cells = {tuple(cl["cell"]) for cl in clues}
    out = []
    for cl in clues:
        cr, cc = cl["cell"]
        opts = []
        for r0 in range(cr + 1):
            for r1 in range(cr, rows):
                for c0 in range(cc + 1):
                    for c1 in range(cc, cols):
                        h, w = r1 - r0 + 1, c1 - c0 + 1
                        if cl.get("size") and h * w != cl["size"]:
                            continue
                        if not shape_ok(h, w, cl["shape"]):
                            continue
                        inside = {(r, c) for r in range(r0, r1 + 1) for c in range(c0, c1 + 1)}
                        if len(inside & clue_cells) != 1:      # only its own clue
                            continue
                        mask = 0
                        for r, c in inside:
                            mask |= 1 << (r * cols + c)
                        opts.append(((r0, c0, r1, c1), mask))
        out.append(opts)
    return out


def solve(rows, cols, clues, limit=2):
    """Returns up to `limit` solutions; each is one rectangle per clue (same order)."""
    opts = candidates(rows, cols, clues)
    full = (1 << rows * cols) - 1
    chosen = [None] * len(clues)
    solutions = []

    def search(covered):
        if len(solutions) >= limit:
            return
        if covered == full:
            solutions.append(list(chosen))
            return
        first = (~covered & full & -(~covered & full)).bit_length() - 1   # lowest empty cell
        for i, cl_opts in enumerate(opts):
            if chosen[i] is not None:
                continue
            for rect, mask in cl_opts:
                if mask >> first & 1 and not mask & covered:
                    chosen[i] = rect
                    search(covered | mask)
                    chosen[i] = None

    search(0)
    return solutions
