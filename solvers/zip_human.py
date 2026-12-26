"""Zip, solved the way a person reasons: named rules first, search last.

The line is seen as links between neighbouring cells. On the finished line every cell
has two links, except the 1 and the last number, which have one.

Tier 1 rules
  cell full      a cell that has all its links: its other sides are closed
  corner rule    a cell with only as many open sides as links it still needs uses them all
                 (a board corner, or a cell boxed in by walls: the line passes straight through)
  no loop        a link that would close a loop, or join the 1 to the last number too early
  number order   a link that would put numbers out of order
  pocket rule    a group of cells reachable only through one or two doors
                   no end inside, two doors     -> the line goes in one door and out the other
                   no end inside, one door      -> impossible
                   an end inside, one door      -> the door is used
                   an end inside, a door in use -> the other door is closed
                 (the corner rule is the pocket rule for a pocket of one cell)
Tier 2
  try it         draw a link and follow the rules; if the board breaks, that link is closed
Last
  search         plain search (zip_path), with every closed side treated as a wall
"""
from solvers import zip_path

UNKNOWN, IN, OUT = 0, 1, -1


class Contradiction(Exception):
    pass


class Board:
    def __init__(self, rows, cols, numbers, walls=()):
        self.rows, self.cols, self.n = rows, cols, rows * cols
        self.walls = [list(w) for w in walls]
        blocked = {frozenset(((r1, c1), (r2, c2))) for r1, c1, r2, c2 in walls}
        self.edges, self.cell_edges = [], [[] for _ in range(self.n)]
        for r in range(rows):
            for c in range(cols):
                for rr, cc in ((r, c + 1), (r + 1, c)):
                    if rr < rows and cc < cols and frozenset(((r, c), (rr, cc))) not in blocked:
                        u, v = r * cols + c, rr * cols + cc
                        self.cell_edges[u].append(len(self.edges))
                        self.cell_edges[v].append(len(self.edges))
                        self.edges.append((u, v))
        self.numbers = [list(x) for x in numbers]
        self.num_at = {r * cols + c: k for r, c, k in numbers}
        shown = [k for k in self.num_at.values() if k != "?"]
        self.shown = set(shown)
        last = len(self.num_at) if len(shown) < len(self.num_at) else max(shown)
        self.start = next(i for i, k in self.num_at.items() if k == 1)
        self.end = next(i for i, k in self.num_at.items() if k == last)
        self.need = [2] * self.n
        self.need[self.start] = self.need[self.end] = 1

    def other(self, e, u):
        a, b = self.edges[e]
        return b if a == u else a

    def name(self, e):
        (r1, c1), (r2, c2) = (divmod(x, self.cols) for x in self.edges[e])
        return f"r{r1}c{c1}-r{r2}c{c2}"


# ---------- helpers ----------

def count(b, st, u):
    k = o = 0
    for e in b.cell_edges[u]:
        if st[e] == IN:
            k += 1
        elif st[e] == UNKNOWN:
            o += 1
    return k, o


def segments(b, st):
    """Pieces of line drawn so far. Returns (piece id per cell, ordered cells per piece)."""
    comp, pieces = [-1] * b.n, []
    for s in range(b.n):
        if comp[s] != -1:
            continue
        cells, stack = [], [s]
        comp[s] = len(pieces)
        n_links = 0
        while stack:
            u = stack.pop()
            cells.append(u)
            for e in b.cell_edges[u]:
                if st[e] == IN:
                    n_links += 1
                    v = b.other(e, u)
                    if comp[v] == -1:
                        comp[v] = len(pieces)
                        stack.append(v)
        if n_links // 2 >= len(cells):
            raise Contradiction("loop")
        # walk the piece from one end to the other
        ends = [u for u in cells if count(b, st, u)[0] <= 1]
        order, prev, u = [ends[0]], None, ends[0]
        while len(order) < len(cells):
            nxt = next(b.other(e, u) for e in b.cell_edges[u] if st[e] == IN and b.other(e, u) != prev)
            prev, u = u, nxt
            order.append(u)
        pieces.append(order)
    return comp, pieces


def in_order(nums, shown=()):
    """Can the numbers met along a piece of line be consecutive, up or down? A hidden "?" must
    then stand for a number that is not shown anywhere on the board."""
    if len(nums) < 2:
        return True
    known = [(i, k) for i, k in enumerate(nums) if k != "?"]
    if not known:
        return True
    i0, k0 = known[0]
    return any(all((k0 + d * (i - i0) == k) if k != "?" else (k0 + d * (i - i0) > 0 and k0 + d * (i - i0) not in shown)
                   for i, k in enumerate(nums)) for d in (1, -1))


# ---------- tier 1 rules: each returns [(edge, IN/OUT)] ----------

def rule_full(b, st):
    out = []
    for u in range(b.n):
        k, o = count(b, st, u)
        if k > b.need[u]:
            raise Contradiction("too many links")
        if k == b.need[u] and o:
            out += [(e, OUT) for e in b.cell_edges[u] if st[e] == UNKNOWN]
    return out


def rule_corner(b, st):
    out = []
    for u in range(b.n):
        k, o = count(b, st, u)
        if k + o < b.need[u]:
            raise Contradiction("cell cut off")
        if o and k + o == b.need[u]:
            out += [(e, IN) for e in b.cell_edges[u] if st[e] == UNKNOWN]
    return out


def _check_pieces(b, pieces):
    for p in pieces:
        if not in_order([b.num_at[x] for x in p if x in b.num_at], b.shown):
            raise Contradiction("numbers out of order")
        if b.start in p and b.end in p and len(p) < b.n:
            raise Contradiction("finished too early")


def rule_loop(b, st):
    comp, pieces = segments(b, st)
    _check_pieces(b, pieces)
    return [(e, OUT) for e, (u, v) in enumerate(b.edges) if st[e] == UNKNOWN and comp[u] == comp[v]]


def rule_order(b, st):
    comp, pieces = segments(b, st)
    out = []
    for e, (u, v) in enumerate(b.edges):
        if st[e] != UNKNOWN or comp[u] == comp[v]:
            continue
        a, c = pieces[comp[u]], pieces[comp[v]]
        if a[-1] != u:
            a = a[::-1]
        if c[0] != v:
            c = c[::-1]
        if a[-1] != u or c[0] != v:
            continue                       # not at a piece end; "cell full" deals with it
        merged = a + c
        nums = [b.num_at[x] for x in merged if x in b.num_at]
        if not in_order(nums, b.shown) or (b.start in merged and b.end in merged and len(merged) < b.n):
            out.append((e, OUT))
    return out


def _bridges(b, alive, skip=-1):
    """Links whose removal splits the open board (Tarjan). Also returns whether it was connected."""
    disc, low, found, t = [-1] * b.n, [0] * b.n, [], 0
    for root in range(b.n):
        if disc[root] != -1:
            continue
        if root:
            return found, False
        disc[root] = low[root] = t
        t += 1
        stack = [(root, -1, iter(b.cell_edges[root]))]
        while stack:
            u, pe, it = stack[-1]
            advanced = False
            for e in it:
                if not alive[e] or e == pe or e == skip:
                    continue
                v = b.other(e, u)
                if disc[v] == -1:
                    disc[v] = low[v] = t
                    t += 1
                    stack.append((v, e, iter(b.cell_edges[v])))
                    advanced = True
                    break
                low[u] = min(low[u], disc[v])
            if not advanced:
                stack.pop()
                if stack:
                    p = stack[-1][0]
                    low[p] = min(low[p], low[u])
                    if low[u] > disc[p]:
                        found.append(pe)
    return found, True


def _side(b, alive, cut, s):
    seen, stack = {s}, [s]
    while stack:
        u = stack.pop()
        for e in b.cell_edges[u]:
            if alive[e] and e not in cut:
                v = b.other(e, u)
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
    return seen


def rule_pocket(b, st):
    alive = [s != OUT for s in st]
    one, connected = _bridges(b, alive)
    if not connected:
        raise Contradiction("board split in two")
    cuts = {frozenset([e]) for e in one}
    one_set = set(one)
    for e in range(len(b.edges)):
        if alive[e] and e not in one_set:
            for f in _bridges(b, alive, skip=e)[0]:
                if f not in one_set:           # {e, f} together split the board, neither alone does
                    cuts.add(frozenset([e, f]))
    out = []
    for cut in sorted(cuts, key=lambda c: (len(c), sorted(c))):
        side = _side(b, alive, cut, b.edges[min(cut)][0])
        cut_l = sorted(e for e in cut if (b.edges[e][0] in side) != (b.edges[e][1] in side))
        ends = (b.start in side) + (b.end in side)
        used = [e for e in cut_l if st[e] == IN]
        free = [e for e in cut_l if st[e] == UNKNOWN]
        if ends != 1:                       # no end on one side: the line must go in and come out
            if len(cut_l) == 1:
                raise Contradiction("pocket with one door and no end")
            out += [(e, IN) for e in free]
        else:                               # one end on each side: the line crosses once
            if len(cut_l) == 1:
                out += [(e, IN) for e in free]
            elif len(used) == 2:
                raise Contradiction("pocket crossed twice")
            elif len(used) == 1:
                out += [(e, OUT) for e in free]
        if out:
            return out                      # one pocket per step, so the log stays readable
    return out


RULES = [("cell full", rule_full), ("corner rule", rule_corner), ("no loop", rule_loop),
         ("number order", rule_order), ("pocket rule", rule_pocket)]


def propagate(b, st, steps=None, rules=None):
    rules = rules or [name for name, _ in RULES]
    while True:
        for name, fn in RULES:
            if name not in rules:
                continue
            ch = fn(b, st)
            if not ch:
                continue
            applied = []
            for e, v in ch:
                if st[e] == v:
                    continue
                if st[e] != UNKNOWN:
                    raise Contradiction(name)
                st[e] = v
                applied.append((e, v))
            if applied:
                if steps is not None:
                    steps.append((name, applied))
                break
        else:
            return


def solved_path(b, st):
    if any(count(b, st, u)[0] != b.need[u] for u in range(b.n)):
        return None
    comp, pieces = segments(b, st)
    if len(pieces) != 1:
        return None
    p = pieces[0] if pieces[0][0] == b.start else pieces[0][::-1]
    return [divmod(x, b.cols) for x in p]


def try_it(b, st, rules):
    for e in range(len(b.edges)):
        if st[e] != UNKNOWN:
            continue
        for v in (IN, OUT):
            trial = list(st)
            trial[e] = v
            try:
                propagate(b, trial, None, rules)
                if solved_path(b, trial) is None and UNKNOWN not in trial:
                    raise Contradiction("stuck")
            except Contradiction:
                return [(e, -v)]
    return []


def answers(rows, cols, numbers, walls=(), limit=2):
    """Up to `limit` paths: the rules first, then a search of what they leave open. A rule only draws
    or closes what every answer shares, so a path found by the rules alone is the only one."""
    if any(k == "?" for *_, k in numbers) and not any(k == len(numbers) for *_, k in numbers):
        return zip_path.solve(rows, cols, numbers, walls, limit)       # the end is hidden: the rules need it
    b = Board(rows, cols, numbers, walls)
    st = [UNKNOWN] * len(b.edges)
    try:
        propagate(b, st)
    except Contradiction:
        return []
    path = solved_path(b, st)
    if path is not None:
        return [path]
    closed = [[*divmod(u, cols), *divmod(v, cols)] for e, (u, v) in enumerate(b.edges) if st[e] == OUT]
    return zip_path.solve(rows, cols, numbers, list(walls) + closed, limit)


def solve(rows, cols, numbers, walls=(), tiers=2, fallback=True, rules=None):
    """Returns (path, steps, how). steps: [(rule name, [(edge name, 'draw'/'close')...])]."""
    if any(k == "?" for *_, k in numbers) and not any(k == len(numbers) for *_, k in numbers):
        sols = zip_path.solve(rows, cols, numbers, walls, limit=1)      # the end is hidden: the rules need it
        return (sols[0] if sols else None), [], "search"
    b = Board(rows, cols, numbers, walls)
    st = [UNKNOWN] * len(b.edges)
    raw = []
    propagate(b, st, raw, rules)
    how = "rules alone"
    while solved_path(b, st) is None and tiers >= 2:
        ch = try_it(b, st, rules)
        if not ch:
            break
        e, v = ch[0]
        st[e] = v
        raw.append(("try it", ch))
        how = "rules + try it"
        propagate(b, st, raw, rules)
    path = solved_path(b, st)
    if path is None and fallback:
        closed = [[*divmod(u, cols), *divmod(v, cols)] for e, (u, v) in enumerate(b.edges) if st[e] == OUT]
        sols = zip_path.solve(rows, cols, numbers, list(walls) + closed, limit=1)
        path, how = (sols[0] if sols else None), "search"
    steps = [(name, [(b.name(e), "draw" if v == IN else "close") for e, v in ch]) for name, ch in raw]
    return path, steps, how
