"""64-Maze Blitz solver: shortest 4-directional path S -> E per maze.

Three searches share one padded grid (a wall border makes every
neighbour step safe without bounds checks):

* ``solve_bits`` keeps one bit per padded cell in Python big integers
  and expands whole frontiers with four shifts; it wins on open grids
  where frontiers run broad.  Each side maintains its unvisited mask
  incrementally (``ua ^= nb``), so an expansion costs one AND against
  the frontier instead of a fresh complement.
* ``solve_cells`` is a bidirectional BFS over a flat bytearray
  (1 = reached from S, 2 = reached from E).  The sides expand one
  whole level at a time in strict alternation, and the first
  expansion that steps onto a cell the other side has marked ends
  the search with ``da + db + 1``; strict alternation makes that sum
  exact.  While both frontiers hold a single cell (a corridor) whole
  rounds walk inline with no list work, and frontier sizes are
  cached in locals so the level loop never re-measures them.
* ``solve_uni`` is a lean one-sided BFS with the same inline corridor
  walk.  On tree-shaped mazes (perfect mazes) it beats the two-sided
  search: one mark value to test per neighbour instead of two, and
  no second frontier to maintain.

The dispatcher builds the bit mask once (a C-level translate plus a
base-2 parse) and reads the maze's shape off it: vertex count V,
edge count E, and the dead-end share (open cells with exactly one
open neighbour).  A tree (E == V - 1) goes to the one-sided search,
whose corridor walk matches the two-sided one step for step at a
lower per-step cost.  Before that, cheap exits settle the trivial
shapes: an endpoint with no open neighbour is unreachable, and a
bounded probe from E either exhausts a walled pocket (unreachable)
or proves the pocket is not small.  Anything else follows the
dead-end share, which predicts frontier breadth: below ~20% the
frontiers stay broad and sustained, so bitsets win; above it they
thin out and die (percolation mazes), and the cell search wins
because its cost follows explored cells, not grid size.  The
discriminator only steers speed: every search is exact on every
maze, so a misread shape costs time, never truth.

Input is read from the single ``.in`` file in the input directory
(``MAKEFUN_INPUT_DIR``, else ``/input``) and answers are written to
the matching ``.out`` in the output directory (``MAKEFUN_OUTPUT_DIR``,
else ``/output``); when no input directory exists (the listing's
free sample check) it falls back to stdin/stdout.
"""

import os
import sys

# '#' -> '0', everything else ('.', 'S', 'E') -> '1', for bitset masks.
_TABLE = bytes(48 if i == 35 else 49 for i in range(256))


def _padded(rows, r_count, c_count):
    border = b"#" * (c_count + 2)
    parts = [border]
    ap = parts.append
    for row in rows:
        ap(b"#" + row + b"#")
    ap(border)
    return bytearray(b"".join(parts)), c_count + 2


def solve_bits(w, si, ei, m):
    """Alternating bidirectional BFS with big-integer bitsets.

    ``ua``/``ub`` are the sides' unvisited masks, maintained by XOR
    as frontiers claim cells; ``vis_a``/``vis_b`` stay for the
    meeting test.
    """
    vis_a = 1 << si
    vis_b = 1 << ei
    ua = m ^ vis_a
    ub = m ^ vis_b
    fa = vis_a
    fb = vis_b
    da = 0
    db = 0
    while True:
        nb = ((fa << 1) | (fa >> 1) | (fa << w) | (fa >> w)) & ua
        da += 1
        if nb & vis_b:
            return da + db
        if not nb:
            return -1
        ua ^= nb
        vis_a |= nb
        fa = nb
        nb = ((fb << 1) | (fb >> 1) | (fb << w) | (fb >> w)) & ub
        db += 1
        if nb & vis_a:
            return da + db
        if not nb:
            return -1
        ub ^= nb
        vis_b |= nb
        fb = nb


def solve_uni(g, w, si, ei):
    """Lean one-sided BFS from S; level loop with inline corridor walk.

    ``d`` is the depth of the cells in ``frontier``; expanding them
    reaches depth ``d + 1``, returned as soon as a step lands on E.
    A single-cell frontier walks inline: each step marks the one new
    neighbour and continues, branching back to the level loop only
    when a cell offers two or more ways on.
    """
    g[si] = 1
    frontier = [si]
    d = 0
    while frontier:
        if len(frontier) == 1:
            c = frontier[0]
            while True:
                d += 1
                m1 = -1
                lst = None
                nb = c - w
                if nb == ei:
                    return d
                if g[nb] == 46:
                    g[nb] = 1
                    m1 = nb
                nb = c + w
                if nb == ei:
                    return d
                if g[nb] == 46:
                    g[nb] = 1
                    if m1 < 0:
                        m1 = nb
                    else:
                        lst = [m1, nb]
                nb = c - 1
                if nb == ei:
                    return d
                if g[nb] == 46:
                    g[nb] = 1
                    if m1 < 0:
                        m1 = nb
                    elif lst is None:
                        lst = [m1, nb]
                    else:
                        lst.append(nb)
                nb = c + 1
                if nb == ei:
                    return d
                if g[nb] == 46:
                    g[nb] = 1
                    if m1 < 0:
                        m1 = nb
                    elif lst is None:
                        lst = [m1, nb]
                    else:
                        lst.append(nb)
                if m1 < 0:
                    return -1
                if lst is not None:
                    frontier = lst
                    break
                c = m1
            continue
        nf = []
        ap = nf.append
        d += 1
        for c in frontier:
            nb = c - w
            if nb == ei:
                return d
            if g[nb] == 46:
                g[nb] = 1
                ap(nb)
            nb = c + w
            if nb == ei:
                return d
            if g[nb] == 46:
                g[nb] = 1
                ap(nb)
            nb = c - 1
            if nb == ei:
                return d
            if g[nb] == 46:
                g[nb] = 1
                ap(nb)
            nb = c + 1
            if nb == ei:
                return d
            if g[nb] == 46:
                g[nb] = 1
                ap(nb)
        frontier = nf
    return -1


def solve_cells(g, w, si, ei):
    """Alternating bidirectional BFS over a flat wall-padded bytearray.

    ``da``/``db`` are the depths of the frontiers about to expand;
    stepping onto a cell the other side marked returns
    ``da + db + 1``.  Frontier sizes live in ``la``/``lb`` and
    ``turn`` says which side expands next (0 = A, 1 = B), so the
    level loop carries no flag juggling.  While both frontiers hold
    a single cell, rounds walk inline in ``ca``/``cb``; a side that
    branches writes its frontier back, saves the other side's cell,
    and hands the turn over.
    """
    g[si] = 1
    g[ei] = 2
    fa = [si]
    fb = [ei]
    la = 1
    lb = 1
    da = 0
    db = 0
    turn = 0
    while True:
        if turn == 0:
            if la == 1 and lb == 1:
                ca = fa[0]
                cb = fb[0]
                while True:
                    # Step A from ca (depth da).
                    m1 = -1
                    lst = None
                    nb = ca - w
                    v = g[nb]
                    if v == 46:
                        g[nb] = 1
                        m1 = nb
                    elif v == 2:
                        return da + db + 1
                    nb = ca + w
                    v = g[nb]
                    if v == 46:
                        g[nb] = 1
                        if m1 < 0:
                            m1 = nb
                        else:
                            lst = [m1, nb]
                    elif v == 2:
                        return da + db + 1
                    nb = ca - 1
                    v = g[nb]
                    if v == 46:
                        g[nb] = 1
                        if m1 < 0:
                            m1 = nb
                        elif lst is None:
                            lst = [m1, nb]
                        else:
                            lst.append(nb)
                    elif v == 2:
                        return da + db + 1
                    nb = ca + 1
                    v = g[nb]
                    if v == 46:
                        g[nb] = 1
                        if m1 < 0:
                            m1 = nb
                        elif lst is None:
                            lst = [m1, nb]
                        else:
                            lst.append(nb)
                    elif v == 2:
                        return da + db + 1
                    if m1 < 0:
                        return -1
                    da += 1
                    if lst is not None:
                        fa = lst
                        la = len(lst)
                        fb[0] = cb
                        turn = 1
                        break
                    ca = m1
                    # Step B from cb (depth db).
                    m1 = -1
                    lst = None
                    nb = cb - w
                    v = g[nb]
                    if v == 46:
                        g[nb] = 2
                        m1 = nb
                    elif v == 1:
                        return da + db + 1
                    nb = cb + w
                    v = g[nb]
                    if v == 46:
                        g[nb] = 2
                        if m1 < 0:
                            m1 = nb
                        else:
                            lst = [m1, nb]
                    elif v == 1:
                        return da + db + 1
                    nb = cb - 1
                    v = g[nb]
                    if v == 46:
                        g[nb] = 2
                        if m1 < 0:
                            m1 = nb
                        elif lst is None:
                            lst = [m1, nb]
                        else:
                            lst.append(nb)
                    elif v == 1:
                        return da + db + 1
                    nb = cb + 1
                    v = g[nb]
                    if v == 46:
                        g[nb] = 2
                        if m1 < 0:
                            m1 = nb
                        elif lst is None:
                            lst = [m1, nb]
                        else:
                            lst.append(nb)
                    elif v == 1:
                        return da + db + 1
                    if m1 < 0:
                        return -1
                    db += 1
                    if lst is not None:
                        fb = lst
                        lb = len(lst)
                        fa[0] = ca
                        break
                    cb = m1
                continue
            # Expand A's frontier (depth da) one level.
            if la == 1:
                n = fa[0]
                m1 = -1
                lst = None
                nb = n - w
                v = g[nb]
                if v == 46:
                    g[nb] = 1
                    m1 = nb
                elif v == 2:
                    return da + db + 1
                nb = n + w
                v = g[nb]
                if v == 46:
                    g[nb] = 1
                    if m1 < 0:
                        m1 = nb
                    else:
                        lst = [m1, nb]
                elif v == 2:
                    return da + db + 1
                nb = n - 1
                v = g[nb]
                if v == 46:
                    g[nb] = 1
                    if m1 < 0:
                        m1 = nb
                    elif lst is None:
                        lst = [m1, nb]
                    else:
                        lst.append(nb)
                elif v == 2:
                    return da + db + 1
                nb = n + 1
                v = g[nb]
                if v == 46:
                    g[nb] = 1
                    if m1 < 0:
                        m1 = nb
                    elif lst is None:
                        lst = [m1, nb]
                    else:
                        lst.append(nb)
                elif v == 2:
                    return da + db + 1
                if m1 < 0:
                    return -1
                if lst is None:
                    fa[0] = m1
                else:
                    fa = lst
                    la = len(lst)
            else:
                nf = []
                ap = nf.append
                for n in fa:
                    nb = n - w
                    v = g[nb]
                    if v == 46:
                        g[nb] = 1
                        ap(nb)
                    elif v == 2:
                        return da + db + 1
                    nb = n + w
                    v = g[nb]
                    if v == 46:
                        g[nb] = 1
                        ap(nb)
                    elif v == 2:
                        return da + db + 1
                    nb = n - 1
                    v = g[nb]
                    if v == 46:
                        g[nb] = 1
                        ap(nb)
                    elif v == 2:
                        return da + db + 1
                    nb = n + 1
                    v = g[nb]
                    if v == 46:
                        g[nb] = 1
                        ap(nb)
                    elif v == 2:
                        return da + db + 1
                if not nf:
                    return -1
                fa = nf
                la = len(nf)
            da += 1
            turn = 1
            continue
        # Expand B's frontier (depth db) one level.
        if lb == 1:
            n = fb[0]
            m1 = -1
            lst = None
            nb = n - w
            v = g[nb]
            if v == 46:
                g[nb] = 2
                m1 = nb
            elif v == 1:
                return da + db + 1
            nb = n + w
            v = g[nb]
            if v == 46:
                g[nb] = 2
                if m1 < 0:
                    m1 = nb
                else:
                    lst = [m1, nb]
            elif v == 1:
                return da + db + 1
            nb = n - 1
            v = g[nb]
            if v == 46:
                g[nb] = 2
                if m1 < 0:
                    m1 = nb
                elif lst is None:
                    lst = [m1, nb]
                else:
                    lst.append(nb)
            elif v == 1:
                return da + db + 1
            nb = n + 1
            v = g[nb]
            if v == 46:
                g[nb] = 2
                if m1 < 0:
                    m1 = nb
                elif lst is None:
                    lst = [m1, nb]
                else:
                    lst.append(nb)
            elif v == 1:
                return da + db + 1
            if m1 < 0:
                return -1
            if lst is None:
                fb[0] = m1
            else:
                fb = lst
                lb = len(lst)
        else:
            nf = []
            ap = nf.append
            for n in fb:
                nb = n - w
                v = g[nb]
                if v == 46:
                    g[nb] = 2
                    ap(nb)
                elif v == 1:
                    return da + db + 1
                nb = n + w
                v = g[nb]
                if v == 46:
                    g[nb] = 2
                    ap(nb)
                elif v == 1:
                    return da + db + 1
                nb = n - 1
                v = g[nb]
                if v == 46:
                    g[nb] = 2
                    ap(nb)
                elif v == 1:
                    return da + db + 1
                nb = n + 1
                v = g[nb]
                if v == 46:
                    g[nb] = 2
                    ap(nb)
                elif v == 1:
                    return da + db + 1
            if not nf:
                return -1
            fb = nf
            lb = len(nf)
        db += 1
        turn = 0


def _pocket_dead(g, w, si, ei):
    """Bounded probe of E's component; True iff it dies small.

    Claims at most 48 cells from E.  Exhausting them without
    reaching S proves the maze unreachable; reaching S proves the
    distance is short; claiming the full bound proves the component
    is not a pocket.  Claims are unmarked before returning False so
    the real search sees a clean grid.
    """
    claimed = []
    ap = claimed.append
    frontier = [ei]
    while frontier:
        nf = []
        nap = nf.append
        for n in frontier:
            nb = n - w
            if nb == si:
                break
            if g[nb] == 46:
                g[nb] = 2
                ap(nb)
                nap(nb)
            nb = n + w
            if nb == si:
                break
            if g[nb] == 46:
                g[nb] = 2
                ap(nb)
                nap(nb)
            nb = n - 1
            if nb == si:
                break
            if g[nb] == 46:
                g[nb] = 2
                ap(nb)
                nap(nb)
            nb = n + 1
            if nb == si:
                break
            if g[nb] == 46:
                g[nb] = 2
                ap(nb)
                nap(nb)
        else:
            if len(claimed) > 48:
                for c in claimed:
                    g[c] = 46
                return False
            frontier = nf
            continue
        for c in claimed:
            g[c] = 46
        return False
    return True


def solve_maze(rows, r_count, c_count):
    g, w = _padded(rows, r_count, c_count)
    si = g.find(83)  # 'S'
    ei = g.find(69)  # 'E'
    cells = r_count * c_count
    if cells < 600:
        return solve_cells(g, w, si, ei)
    # An endpoint with no open neighbour settles the maze at once.
    if (
        (g[si - w] == 35 and g[si + w] == 35 and g[si - 1] == 35 and g[si + 1] == 35)
        or (g[ei - w] == 35 and g[ei + w] == 35 and g[ei - 1] == 35 and g[ei + 1] == 35)
    ):
        return -1
    # Shape read off the bit mask: V open cells, E open adjacencies,
    # and the dead-end share (cells with exactly one open neighbour:
    # in exactly one of the four neighbour masks, in no pair of them).
    m = int(g.translate(_TABLE)[::-1], 2)
    v = m.bit_count()
    r_ = (m >> 1) & m
    d_ = (m >> w) & m
    e = r_.bit_count() + d_.bit_count()
    if e == v - 1:
        # Tree-shaped (perfect mazes, bare corridors): the lean
        # one-sided search, corridor walk included, beats the
        # two-sided one on both.
        return solve_uni(g, w, si, ei)
    if _pocket_dead(g, w, si, ei):
        return -1
    if (cells - v) * 4 < cells:
        # Under a quarter walls the frontiers are broad whatever the
        # dead-end share says; skip measuring it.
        return solve_bits(w, si, ei, m)
    l_ = (m << 1) & m
    u_ = (m << w) & m
    # Exactly-one-neighbour cells: parity bit set, no carry (two or
    # more of the four neighbour masks) anywhere.
    dead = (r_ ^ l_ ^ u_ ^ d_) & ~(
        (r_ & l_) | (u_ & d_) | ((r_ | l_) & (u_ | d_))
    )
    # Dead-end share under ~20%: frontiers stay broad, bitsets win.
    # Above it they thin and die; the cell search wins on explored
    # cells and settles unreachable pockets as soon as a side dries.
    if dead.bit_count() * 5 < v:
        return solve_bits(w, si, ei, m)
    return solve_cells(g, w, si, ei)


def solve_batch(data):
    tokens = data.split()
    if not tokens:
        return b""
    t = int(tokens[0])
    idx = 1
    out = []
    ap = out.append
    for _ in range(t):
        r_count = int(tokens[idx])
        c_count = int(tokens[idx + 1])
        idx += 2
        rows = tokens[idx:idx + r_count]
        idx += r_count
        ap(str(solve_maze(rows, r_count, c_count)))
    return ("\n".join(out) + "\n").encode()


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    name = None
    if os.path.isdir(in_dir):
        for entry in sorted(os.listdir(in_dir)):
            if entry.endswith(".in"):
                name = entry
                break
    if name is not None:
        with open(os.path.join(in_dir, name), "rb") as fh:
            data = fh.read()
        result = solve_batch(data)
        out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
        out_path = os.path.join(out_dir, name[:-3] + ".out")
        with open(out_path, "wb") as fh:
            fh.write(result)
        os.chmod(out_path, 0o644)
    else:
        data = sys.stdin.buffer.read()
        sys.stdout.buffer.write(solve_batch(data))


if __name__ == "__main__":
    main()
