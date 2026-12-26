"""Sumbreak: merge tiles until one is left.

Rules
  - two equal numbers that touch (not diagonally) merge into their sum
  - input is a swipe from one tile onto its neighbour; the result always lands
    where the swipe ends and the start square empties  (1 -> 1 gives _ 2, 1 <- 1 gives 2 _)
  - a wildcard such as 'x2' or '+3' merges with any touching number and applies its
    operation; the same swipe-direction rule decides where the result lands
  - tiles never slide, and nothing merges across an empty square
  - goal: exactly one tile left

Two ways to find the swipes:

  pairing   level by level: the smallest tiles must all pair up with touching
            partners now (nothing else can ever join them), then the next smallest,
            and so on; where each merged tile lands is decided at the end. This is
            the count-and-pair method, made exact. Covers numbers and 'xN' / '+N'
            wildcards; milliseconds even on 10x10.
  search    depth-first over swipes, remembering dead positions. Cut: the tiles must
            stay one connected group, because separated groups can never join again.
            Covers every wildcard, but can take seconds on 5x5 and larger, so it
            only runs for '-N' and '/N' wildcards (never seen on a real board yet).

solve() tries pairing first, then search if the board has a '-N' or '/N' wildcard. The
swipes are then put in an order that moves the pointer little between them (a merge tree
allows many orders); after pairing, a second search also looks for a shorter route over
the other ways to win.
The swipes are replayed under the rules before they are returned.
"""
import math


def apply_op(op, v):
    """Wildcards seen in the app: multiply 'x2', add '+2', subtract '-2', divide '/2'."""
    k = int(op[1:])
    if op[0] == "x":
        return v * k
    if op[0] == "+":
        return v + k
    if op[0] == "-":
        return v - k if v - k > 0 else None
    return v // k if v % k == 0 else None


def merge(a, b):
    """Value after moving a onto b, or None if they cannot merge."""
    a_wild, b_wild = isinstance(a, str), isinstance(b, str)
    if a_wild and b_wild:
        return None
    if a_wild:
        return apply_op(a, b)
    if b_wild:
        return apply_op(b, a)
    return a + b if a == b else None


def search(grid, guided=True):
    """grid: rows of ints, wildcard strings like 'x2', or None for empty.
    Returns the list of moves ((from_r, from_c), (to_r, to_c)) or None.
    guided: try the swipes a good player would prefer first (chain, edge, small)."""
    rows, cols = len(grid), len(grid[0])
    start = tuple(v for row in grid for v in row)
    nbrs = []
    for i in range(rows * cols):
        r, c = divmod(i, cols)
        nbrs.append([rr * cols + cc for rr, cc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1))
                     if 0 <= rr < rows and 0 <= cc < cols])
    dead = set()

    def connected(state):
        tiles = [i for i, v in enumerate(state) if v is not None]
        seen, stack = {tiles[0]}, [tiles[0]]
        while stack:
            u = stack.pop()
            for v in nbrs[u]:
                if state[v] is not None and v not in seen:
                    seen.add(v)
                    stack.append(v)
        return len(seen) == len(tiles)

    shrinking = any(isinstance(v, str) and v[0] in "-/" for v in start)

    def blocked(state, cells):
        """A number tile whose neighbours are all bigger numbers or holes can never merge
        again (values only grow), so the board is lost. Off when '-' or '/' wildcards exist."""
        if shrinking:
            return False
        for k in cells:
            v = state[k]
            if not isinstance(v, int):
                continue
            if not any(state[x] is not None and (not isinstance(state[x], int) or state[x] <= v)
                       for x in nbrs[k]):
                return True
        return False

    def short_of_material(state):
        """A lone tile of value v (not the biggest) needs a partner of value v built
        from smaller tiles; if all smaller tiles together sum to less than v, it can't."""
        if any(isinstance(v, str) for v in state):
            return False                     # wildcards change sums, skip the check
        nums = sorted(v for v in state if v is not None)
        below = 0
        for idx, v in enumerate(nums):
            single = (idx == 0 or nums[idx - 1] != v) and (idx + 1 == len(nums) or nums[idx + 1] != v)
            if single and idx + 1 < len(nums) and below < v:
                return True
            below += v
        return False

    def search(state):
        if sum(v is not None for v in state) == 1:
            return []
        if state in dead:
            return None
        options = []
        for i, a in enumerate(state):
            if a is None:
                continue
            for j in nbrs[i]:
                b = state[j]
                if b is None:
                    continue
                m = merge(a, b)
                if m is None:
                    continue
                nxt = list(state)
                nxt[i], nxt[j] = None, m
                nxt = tuple(nxt)
                if not connected(nxt):          # island rule: never split the tiles
                    continue
                if sum(v is not None for v in nxt) > 1 and (
                        blocked(nxt, [j] + nbrs[i] + nbrs[j]) or short_of_material(nxt)):
                    continue
                if guided:
                    key = (not any(nxt[k] == m for k in nbrs[j]),        # chain: lands next to its partner
                           sum(nxt[k] is not None for k in nbrs[i]),     # edge: empty outer squares first
                           a if isinstance(a, int) else b)               # small: smallest pair first
                else:
                    key = 0
                options.append((key, i, j, nxt))
        options.sort(key=lambda o: o[0])
        for _, i, j, nxt in options:
            rest = search(nxt)
            if rest is not None:
                return [(divmod(i, cols), divmod(j, cols))] + rest
        dead.add(state)
        return None

    return search(start)


# ------------------------------------------------------------------ pairing
def _bits(m):
    while m:
        b = m & -m
        yield b.bit_length() - 1
        m ^= b


def pairing(grid):
    """Merge tree found level by level, or None.
    The smallest number on the board can only merge with an equal number or a wildcard
    (everything else is bigger and only grows), and two tiles that do not touch now never
    will. So all the smallest tiles must pair up with touching partners now; then the
    next smallest, and so on: the player's count-and-pair method. Where a merged tile
    lands is left open: each group keeps the set of cells its last tile could be on,
    and the cells are fixed at the end, from the last swipe back.
    A tree is a cell index (one tile) or (from_cell, to_cell, from_tree, to_tree):
    finish both trees, then swipe from_cell onto to_cell.
    Covers numbers and 'xN' / '+N' wildcards; returns None for '-N' or '/N' (values
    that shrink break the level argument) and for boards with no answer."""
    rows, cols = len(grid), len(grid[0])
    flat = [v for row in grid for v in row]
    if any(isinstance(v, str) and v[0] in "-/" for v in flat):
        return None
    nbm = []
    for i in range(rows * cols):
        r, c = divmod(i, cols)
        m = 0
        for rr, cc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= rr < rows and 0 <= cc < cols:
                m |= 1 << (rr * cols + cc)
        nbm.append(m)

    def grow(m):
        d = 0
        for i in _bits(m):
            d |= nbm[i]
        return d

    # a group: (value, cells its last tile could be on, tree, cells touching those)
    def group(v, ends, tree):
        return v, ends, tree, grow(ends)

    def join(a, b):
        return group(merge(a[0], b[0]), (a[1] & b[3]) | (b[1] & a[3]), (a, b))

    def key(gs):
        return tuple(sorted(((1, g[0]) if isinstance(g[0], str) else (0, g[0]), g[1]) for g in gs))

    def connected(gs):
        seen, stack = {0}, [0]
        while stack:
            i = stack.pop()
            for j, g in enumerate(gs):
                if j not in seen and gs[i][1] & g[3]:
                    seen.add(j)
                    stack.append(j)
        return len(seen) == len(gs)

    def pairings(low, wild):
        """Every way to give each lowest group a touching partner: another lowest group
        or a wildcard. Most constrained group first."""
        if not low:
            yield [], wild
            return
        best, opts = None, None
        for g in low:
            o = [h for h in low if h is not g and g[1] & h[3]] + [w for w in wild if g[1] & w[3]]
            if not o:
                return
            if opts is None or len(o) < len(opts):
                best, opts = g, o
        for h in opts:
            if isinstance(h[0], str):
                rest_low, rest_wild = [g for g in low if g is not best], [w for w in wild if w is not h]
            else:
                rest_low, rest_wild = [g for g in low if g is not best and g is not h], wild
            for merged, unused in pairings(rest_low, rest_wild):
                yield [join(best, h)] + merged, unused

    dead = set()

    def rec(gs):
        if len(gs) == 1:
            return None if isinstance(gs[0][0], str) else gs[0]
        k = key(gs)
        if k in dead:
            return None
        nums = [g for g in gs if not isinstance(g[0], str)]
        if nums and connected(gs):            # groups that cannot touch never will
            v = min(g[0] for g in nums)
            low = [g for g in nums if g[0] == v]
            higher = [g for g in nums if g[0] != v]
            wild = [g for g in gs if isinstance(g[0], str)]
            for merged, unused in pairings(low, wild):
                res = rec(higher + unused + merged)
                if res is not None:
                    return res
        dead.add(k)
        return None

    final = rec([group(v, 1 << i, i) for i, v in enumerate(flat) if v is not None])
    if final is None:
        return None

    def place(g, e):
        """Tree for group g whose last tile ends on cell e."""
        t = g[2]
        if isinstance(t, int):
            return t
        for recv, mover in (t, t[::-1]):
            if recv[1] >> e & 1:
                near = mover[1] & nbm[e]
                f = (near & -near).bit_length() - 1
                return f, e, place(mover, f), place(recv, e)
        raise AssertionError("sumbreak: end cell not reachable")

    return place(final, (final[1] & -final[1]).bit_length() - 1)


# ------------------------------------------------------------------ order and checks
def tree_from_moves(grid, moves):
    """Merge tree of a list of swipes (the inverse of playing a tree)."""
    cols = len(grid[0])
    trees = {r * cols + c: r * cols + c for r, row in enumerate(grid) for c, v in enumerate(row) if v is not None}
    for (ar, ac), (br, bc) in moves:
        i, j = ar * cols + ac, br * cols + bc
        trees[j] = (i, j, trees.pop(i), trees[j])
    (tree,) = trees.values()
    return tree


def travel(moves):
    """Distance the pointer moves between swipes, in cell widths (start of the first swipe excluded)."""
    return sum(math.dist(prev[1], nxt[0]) for prev, nxt in zip(moves, moves[1:]))


def order_for_travel(tree, cols):
    """Swipes of a merge tree in an order that keeps the pointer moving little between them.
    Two candidates, the shorter wins:
      nested  finish the receiving group, then the moving group, then swipe: the moving
              group's last swipe ends exactly where the joining swipe starts
      nearest always take the ready swipe whose start is closest to the pointer"""
    def cell(i):
        return divmod(i, cols)

    def nested(t, out):
        if isinstance(t, tuple):
            f, to, tf, tt = t
            nested(tt, out)
            nested(tf, out)
            out.append((cell(f), cell(to)))
        return out

    nodes, parent, waiting = [], {}, {}

    def walk(t, par):
        if isinstance(t, tuple):
            nodes.append(t)
            parent[id(t)] = par
            waiting[id(t)] = sum(isinstance(x, tuple) for x in t[2:])
            walk(t[2], t)
            walk(t[3], t)

    walk(tree, None)
    ready = [t for t in nodes if waiting[id(t)] == 0]
    near, pos = [], None
    while ready:
        t = min(ready, key=lambda t: (0 if pos is None else math.dist(pos, cell(t[0])), t[0]))
        ready.remove(t)
        near.append((cell(t[0]), cell(t[1])))
        pos = cell(t[1])
        p = parent[id(t)]
        if p is not None:
            waiting[id(p)] -= 1
            if waiting[id(p)] == 0:
                ready.append(p)
    return min(nested(tree, []), near, key=travel)


def shortest(grid, moves, keep=20, max_cells=16):
    """Swipes with less pointer travel than `moves`, or `moves` if none is found.
    order_for_travel only orders the one merge tree it is given; another way to pair the tiles
    can be shorter still. Every answer has the same number of swipes, so this goes swipe by
    swipe over all orders at once and keeps the `keep` boards reached with the least travel
    that can still be won (checked with pairing()): a beam search.
    keep=20 takes about 15 ms (worst 45) and found the shortest route on 13 of 14 real boards;
    40 found it on all 14. Does not start above `max_cells` squares: there, showing that one
    board is lost can take seconds. (Trying every order, or going on above 16 squares: see
    notes/solvers.md, 2026-12-26. Both cost more time than they save.)"""
    rows, cols = len(grid), len(grid[0])
    n = rows * cols
    if n > max_cells:
        return moves
    pos = [divmod(i, cols) for i in range(n)]
    dist = [[math.dist(a, b) for b in pos] for a in pos]
    nbrs = [[j for j in range(n) if dist[i][j] == 1] for i in range(n)]
    best = travel(moves) - 1e-9
    winnable = {}

    def can_win(state):
        if state not in winnable:
            winnable[state] = pairing([list(state[i:i + cols]) for i in range(0, n, cols)]) is not None
        return winnable[state]

    def stranded(state, cells):
        """Quick test before pairing(): a number whose neighbours are all bigger or empty can
        never merge again, because with 'x' and '+' wildcards values only grow."""
        for k in cells:
            v = state[k]
            if isinstance(v, int) and not any(
                    state[x] is not None and (isinstance(state[x], str) or state[x] <= v) for x in nbrs[k]):
                return True
        return False

    # a kept board: (travel so far, tiles, pointer cell, swipes so far as (earlier swipes, swipe))
    level = [(0.0, tuple(v for row in grid for v in row), None, None)]
    for left in range(len(moves) - 1, -1, -1):         # swipes still to make after this one
        reached = {}
        for d, state, at, path in level:
            for i, a in enumerate(state):
                if a is None:
                    continue
                nd = d if at is None else d + dist[at][i]
                if nd >= best:
                    continue
                for j in nbrs[i]:
                    m = None if state[j] is None else merge(a, state[j])
                    if m is None:
                        continue
                    nxt = list(state)
                    nxt[i], nxt[j] = None, m
                    key = tuple(nxt), j
                    if key not in reached or nd < reached[key][0]:
                        reached[key] = nd, (path, (pos[i], pos[j])), i
        level = []
        for (state, j), (d, path, i) in sorted(reached.items(), key=lambda kv: kv[1][0]):
            if left == 0 or not stranded(state, [j] + nbrs[i] + nbrs[j]) and can_win(state):
                level.append((d, state, j, path))
                if len(level) == keep:
                    break
    if not level:
        return moves
    out, path = [], level[0][3]
    while path is not None:
        path, move = path
        out.append(move)
    return out[::-1]


def replay(grid, moves):
    """True if the swipes are legal in this order and leave exactly one tile."""
    g = [list(row) for row in grid]
    for (ar, ac), (br, bc) in moves:
        a, b = g[ar][ac], g[br][bc]
        if a is None or b is None or abs(ar - br) + abs(ac - bc) != 1:
            return False
        m = merge(a, b)
        if m is None:
            return False
        g[ar][ac], g[br][bc] = None, m
    return sum(v is not None for row in g for v in row) == 1


def solve(grid, guided=True):
    """Swipes ((from_r, from_c), (to_r, to_c)) that leave one tile, ordered for little
    pointer travel, or None. Pairing first, search for what pairing does not cover."""
    bad = [v for row in grid for v in row
           if isinstance(v, str) and not (v[:1] in "x+-/" and v[1:].isdigit())]
    if bad:
        raise ValueError(f"unreadable tiles {bad}")
    cols = len(grid[0])
    tree = pairing(grid)
    paired = tree is not None
    if tree is None:
        if not any(isinstance(v, str) and v[0] in "-/" for row in grid for v in row):
            return None                            # pairing covers these boards: there is no answer
        moves = search(grid, guided)
        if moves is None:
            return None
        tree = tree_from_moves(grid, moves) if moves else None
    if tree is None or not isinstance(tree, tuple):
        return []                                  # a single tile: nothing to do
    moves = order_for_travel(tree, cols)
    if paired:                                     # shortest() leans on pairing to spot lost boards
        moves = shortest(grid, moves)
    if not replay(grid, moves):
        raise AssertionError("sumbreak: planned swipes do not replay")
    return moves
