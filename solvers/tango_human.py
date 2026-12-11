"""Tango, solved the way a person does: named rules first, guessing last.

S = sun, M = moon, '.' = empty. Every placed piece is logged with the rule that placed it.

Tier 1, the player's own rules (written as * and ( in the notes, here X and its opposite):
  - two of a kind:   XX      -> opposite on both sides
  - gap:             X_X     -> opposite in the gap
  - ends:            X____X  -> opposite next to both ends            (6 wide)
  - signs:           one side of '=' or 'x' known -> the other side follows
  - full count:      line already has 3 of X -> the rest is opposite
  - end + '=' pair:  X___ _=_ -> pair is opposite, cell before it is X (6 wide; and mirrored)
  - 'x' pair count:  an 'x' pair always holds one of each, so it counts as one X
                     (*__*_x_ -> *((*_x_ ,  **___x_ -> **((... )
Tier 2: line logic - list every legal way to fill one row/column; a cell that is
        the same in all of them is certain.
Tier 3: try it - place a piece, follow the rules; if the board breaks, the
        other piece is right.
Last resort: plain search (guessing).
"""
from itertools import product

from . import tango

OPP = {"S": "M", "M": "S"}


def valid_patterns(n):
    """Every legal filling of one line: balanced, never three in a row."""
    out = []
    for p in product("SM", repeat=n):
        if p.count("S") == n // 2 and not any(p[i] == p[i + 1] == p[i + 2] for i in range(n - 2)):
            out.append(p)
    return out


class Ctx:
    def __init__(self, n, constraints):
        self.n = n
        self.signs = {frozenset(((r1, c1), (r2, c2))): k for r1, c1, r2, c2, k in constraints}
        self.lines = ([[(r, c) for c in range(n)] for r in range(n)]
                      + [[(r, c) for r in range(n)] for c in range(n)])
        self.patterns = valid_patterns(n)

    def sign(self, line, i, j):
        return self.signs.get(frozenset((line[i], line[j])))


def vals(g, line):
    return [g[r][c] for r, c in line]


# ---------- tier 1: the player's rules ----------

def r_two_of_a_kind(g, ctx):
    out = []
    for line in ctx.lines:
        v = vals(g, line)
        for i in range(ctx.n - 1):
            if v[i] != "." and v[i] == v[i + 1]:
                out += [(line[j], OPP[v[i]]) for j in (i - 1, i + 2) if 0 <= j < ctx.n and v[j] == "."]
    return out


def r_gap(g, ctx):
    out = []
    for line in ctx.lines:
        v = vals(g, line)
        for i in range(ctx.n - 2):
            if v[i] != "." and v[i] == v[i + 2] and v[i + 1] == ".":
                out.append((line[i + 1], OPP[v[i]]))
    return out


def r_ends(g, ctx):
    if ctx.n != 6:
        return []
    out = []
    for line in ctx.lines:
        v = vals(g, line)
        if v[0] != "." and v[0] == v[5]:
            out += [(line[j], OPP[v[0]]) for j in (1, 4) if v[j] == "."]
    return out


def r_signs(g, ctx):
    out = []
    for pair, kind in ctx.signs.items():
        a, b = tuple(pair)
        va, vb = g[a[0]][a[1]], g[b[0]][b[1]]
        for known, other, vo in ((va, b, vb), (vb, a, va)):
            if known != "." and vo == ".":
                out.append((other, known if kind == "=" else OPP[known]))
    return out


def r_full_count(g, ctx):
    out = []
    for line in ctx.lines:
        v = vals(g, line)
        for x in "SM":
            if v.count(x) == ctx.n // 2:
                out += [(line[j], OPP[x]) for j in range(ctx.n) if v[j] == "."]
    return out


def r_end_and_equal_pair(g, ctx):
    if ctx.n != 6:
        return []
    out = []
    for line in ctx.lines:
        v = vals(g, line)
        for end, (a, b), inner in ((0, (4, 5), 3), (5, (0, 1), 2)):
            x = v[end]
            if x != "." and ctx.sign(line, a, b) == "=":
                out += [(line[j], OPP[x]) for j in (a, b) if v[j] == "."]
                if v[inner] == ".":
                    out.append((line[inner], x))
    return out


def r_x_pair_count(g, ctx):
    out = []
    for line in ctx.lines:
        v = vals(g, line)
        pairs, used = [], set()
        for i in range(ctx.n - 1):
            if (ctx.sign(line, i, i + 1) == "x" and v[i] == "." and v[i + 1] == "."
                    and i not in used and i + 1 not in used):
                pairs.append(i)
                used |= {i, i + 1}
        if not pairs:
            continue
        for x in "SM":
            if v.count(x) + len(pairs) == ctx.n // 2:
                out += [(line[j], OPP[x]) for j in range(ctx.n) if v[j] == "." and j not in used]
    return out


# ---------- tier 2 and 3 ----------

def fits(p, v, line, ctx):
    if any(v[j] != "." and v[j] != p[j] for j in range(ctx.n)):
        return False
    for i in range(ctx.n - 1):
        k = ctx.sign(line, i, i + 1)
        if k and (p[i] == p[i + 1]) != (k == "="):
            return False
    return True


def r_line_logic(g, ctx):
    out = []
    for line in ctx.lines:
        v = vals(g, line)
        if "." not in v:
            continue
        cands = [p for p in ctx.patterns if fits(p, v, line, ctx)]
        if not cands:
            continue          # broken line: caught by broken()
        for j in range(ctx.n):
            if v[j] == "." and all(p[j] == cands[0][j] for p in cands):
                out.append((line[j], cands[0][j]))
    return out


def broken(g, ctx):
    """True if some row/column can no longer be filled legally (signs included)."""
    return any(not any(fits(p, vals(g, line), line, ctx) for p in ctx.patterns) for line in ctx.lines)


def apply(g, deductions):
    """Place pieces; returns the list placed, or None if two deductions disagree."""
    placed = []
    for (r, c), val in deductions:
        if g[r][c] == ".":
            g[r][c] = val
            placed.append(((r, c), val))
        elif g[r][c] != val:
            return None
    return placed


def propagate(g, ctx, rules):
    """Apply rules until nothing changes. False if the board breaks."""
    while True:
        for _, rule in rules:
            placed = apply(g, rule(g, ctx))
            if placed is None or broken(g, ctx):
                return False
            if placed:
                break
        else:
            return True


def r_try_it(g, ctx):
    for r in range(ctx.n):
        for c in range(ctx.n):
            if g[r][c] != ".":
                continue
            for val in "SM":
                h = [row[:] for row in g]
                h[r][c] = val
                if broken(h, ctx) or not propagate(h, ctx, TIER1 + TIER2):
                    return [((r, c), OPP[val])]
    return []


TIER1 = [
    ("two of a kind -> opposite on both sides", r_two_of_a_kind),
    ("X_X -> opposite in the gap", r_gap),
    ("same at both ends -> opposite next to the ends", r_ends),
    ("= / x with one side known", r_signs),
    ("line has 3 already -> rest opposite", r_full_count),
    ("end + '=' pair at the other end", r_end_and_equal_pair),
    ("'x' pair counts as one of each", r_x_pair_count),
]
TIER2 = [("line logic: only one way left", r_line_logic)]
TIER3 = [("try it: the other piece breaks the board", r_try_it)]


def solve(grid, constraints, tiers=3, fallback=True):
    """Returns (solution rows, steps, how) where steps = [(rule name, [((r, c), piece), ...]), ...]
    and how is 'rules' if no guessing was needed, else 'search'."""
    n = len(grid)
    ctx = Ctx(n, constraints)
    g = [list(row) for row in grid]
    rules = TIER1 + (TIER2 if tiers >= 2 else []) + (TIER3 if tiers >= 3 else [])
    steps = []
    while any("." in row for row in g):
        for name, rule in rules:
            placed = apply(g, rule(g, ctx))
            if placed is None:
                raise ValueError("board contradicts itself")
            if placed:
                steps.append((name, placed))
                break
        else:
            break
    how = "rules"
    if any("." in row for row in g):
        if not fallback:
            return ["".join(row) for row in g], steps, "stuck"
        sol = tango.solve(["".join(row) for row in g], constraints, limit=1)[0]
        placed = [((r, c), sol[r][c]) for r in range(n) for c in range(n) if g[r][c] == "."]
        steps.append(("search (guessing)", placed))
        g = [list(row) for row in sol]
        how = "search"
    return ["".join(row) for row in g], steps, how
