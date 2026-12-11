"""Sumbreak: merge tiles until one is left.

Rules
  - two equal numbers that touch (not diagonally) merge into their sum
  - input is a swipe from one tile onto its neighbour; the result always lands
    where the swipe ends and the start square empties  (1 -> 1 gives _ 2, 1 <- 1 gives 2 _)
  - a wildcard such as 'x2' or '+3' merges with any touching number and applies its
    operation; the same swipe-direction rule decides where the result lands
  - tiles never slide, and nothing merges across an empty square
  - goal: exactly one tile left

Search: depth-first over moves, remembering dead positions. Cut: the tiles must
stay one connected group, because separated groups can never join again.
"""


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


def solve(grid, guided=True):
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
