"""Zip: draw one continuous line that starts at 1, passes the numbers in order,
ends at the highest number and fills every cell. Walls between cells block the line.

Input on the phone: one continuous drag. The drag only needs to pass through
the corners of the path (straight runs between corners are implied).

Search: depth-first, extending the line one cell at a time, with two cuts:
  - the cells not yet filled must stay connected
  - an unfilled cell with only one way in/out must be the final cell
"""


def solve(rows, cols, numbers, walls=(), limit=2):
    """numbers: [[r, c, k], ...]; walls: [[r1, c1, r2, c2], ...].
    Returns up to `limit` paths, each a list of (r, c)."""
    n = rows * cols
    blocked = {frozenset(((r1, c1), (r2, c2))) for r1, c1, r2, c2 in walls}
    nbrs = [[] for _ in range(n)]
    for r in range(rows):
        for c in range(cols):
            for dr, dc in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                rr, cc = r + dr, c + dc
                if 0 <= rr < rows and 0 <= cc < cols and frozenset(((r, c), (rr, cc))) not in blocked:
                    nbrs[r * cols + c].append(rr * cols + cc)
    num_at = {r * cols + c: k for r, c, k in numbers}
    by_num = {k: r * cols + c for r, c, k in numbers}
    last = max(by_num)
    start, end = by_num[1], by_num[last]
    full = (1 << n) - 1
    solutions = []
    path = [start]

    def still_possible(head, visited):
        free = full & ~visited
        # dead ends: a free cell with a single way in must be the end cell
        for u in range(n):
            if free >> u & 1:
                deg = sum(1 for v in nbrs[u] if (free >> v & 1) or v == head)
                if deg == 0 or (deg == 1 and u != end):
                    return False
        # connectivity: every free cell reachable from the head
        seen, stack = 0, [head]
        while stack:
            u = stack.pop()
            for v in nbrs[u]:
                if free >> v & 1 and not seen >> v & 1:
                    seen |= 1 << v
                    stack.append(v)
        return seen == free

    def search(head, visited, want):
        if len(solutions) >= limit:
            return
        if visited == full:
            if head == end:
                solutions.append([divmod(i, cols) for i in path])
            return
        options = []
        for v in nbrs[head]:
            if visited >> v & 1:
                continue
            k = num_at.get(v)
            if k is not None and k != want:
                continue
            if v == end and visited | 1 << v != full:
                continue
            options.append(v)
        # try the cell with the fewest onward moves first (Warnsdorff's rule)
        options.sort(key=lambda v: sum(1 for w in nbrs[v] if not visited >> w & 1))
        for v in options:
            nv = visited | 1 << v
            if not still_possible(v, nv):
                continue
            path.append(v)
            search(v, nv, want + 1 if num_at.get(v) == want else want)
            path.pop()

    if still_possible(start, 1 << start):
        search(start, 1 << start, 2)
    return solutions


def drag_points(path):
    """Corners of the path: start, every cell where the direction changes, end."""
    pts = [path[0]]
    for a, b, c in zip(path, path[1:], path[2:]):
        if (b[0] - a[0], b[1] - a[1]) != (c[0] - b[0], c[1] - b[1]):
            pts.append(b)
    pts.append(path[-1])
    return pts
