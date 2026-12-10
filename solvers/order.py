"""Helpers for ordering many taps on a grid."""


def snake_order(cells):
    """Row by row, alternating direction (left->right, then right->left).
    With many cells to visit, every hop is short and there is no long jump back."""
    rows = {}
    for r, c in cells:
        rows.setdefault(r, []).append(c)
    out = []
    for i, r in enumerate(sorted(rows)):
        cols = sorted(rows[r], reverse=bool(i % 2))
        out.extend((r, c) for c in cols)
    return out
