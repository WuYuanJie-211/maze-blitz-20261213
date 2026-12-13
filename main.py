"""64-Maze Blitz solver: shortest 4-directional path S -> E per maze.

Two bidirectional breadth-first searches share one meeting rule: the
sides expand one whole level at a time in strict alternation, and the
first expansion that steps onto a cell the other side has already
reached ends the search with ``da + db`` (the expanding side's new
depth plus the other side's current depth).  Strict alternation makes
that sum exact: had a shorter path existed, the other side's previous
expansion would already have touched this side.  No distance arrays
and no stored frontier history are needed, and a side whose frontier
runs dry proves the maze unreachable, so walled-pocket cases finish
as soon as the pocket side is exhausted.

* ``solve_bits`` keeps one bit per padded cell in Python big integers;
  a whole frontier expands with four shifts and two masks, which
  moves thousands of cells per C-level operation on open grids.
* ``solve_cells`` runs the same alternation over a flat, wall-padded
  bytearray, marking reached cells in place (1 = from S, 2 = from E);
  it wins where frontiers stay thin (corridors, perfect mazes),
  because its cost follows the explored cells, not the grid size.

The dispatcher sends a maze to the bitset search when it is large
enough for mask building to pay off and its walls cover under half
the grid.  Input is read from the single file in the input directory
(``MAKEFUN_INPUT_DIR``, else ``/input``) and answers are written to
the matching ``.out`` in the output directory (``MAKEFUN_OUTPUT_DIR``,
else ``/output``); when no input directory exists (the listing's free
sample check) it falls back to stdin/stdout.
"""

import os
import sys

# '#' -> '0', everything else ('.', 'S', 'E') -> '1', for bitset masks.
_TABLE = bytes(48 if i == 35 else 49 for i in range(256))


def _padded(rows, r_count, c_count):
    w = c_count + 2
    g = bytearray(b"#" * ((r_count + 2) * w))
    pos = w + 1
    for row in rows:
        g[pos:pos + c_count] = row
        pos += w
    return g, w


def solve_bits(g, w, si, ei):
    """Alternating bidirectional BFS with big-integer bitsets."""
    open_mask = int(g.translate(_TABLE)[::-1], 2)
    vis_a = 1 << si
    vis_b = 1 << ei
    fa = vis_a
    fb = vis_b
    da = 0
    db = 0
    while True:
        nb = ((fa << 1) | (fa >> 1) | (fa << w) | (fa >> w)) & open_mask & ~vis_a
        da += 1
        if nb & vis_b:
            return da + db
        if not nb:
            return -1
        vis_a |= nb
        fa = nb
        nb = ((fb << 1) | (fb >> 1) | (fb << w) | (fb >> w)) & open_mask & ~vis_b
        db += 1
        if nb & vis_a:
            return da + db
        if not nb:
            return -1
        vis_b |= nb
        fb = nb


def solve_cells(g, w, si, ei):
    """Alternating bidirectional BFS over a flat wall-padded bytearray.

    Each side keeps its frontier as a list of cells at one depth.
    ``da``/``db`` are the depths of the frontiers about to expand;
    stepping onto a cell the other side marked returns
    ``da + db + 1``.  While both frontiers hold a single cell (a
    corridor), whole rounds walk inline with no list work; a side
    that branches or dies hands control back to the level loop.
    """
    g[si] = 1
    g[ei] = 2
    fa = [si]
    fb = [ei]
    da = 0
    db = 0
    b_next = False
    while True:
        if not b_next:
            if len(fa) == 1 and len(fb) == 1:
                ca = fa[0]
                cb = fb[0]
                while True:
                    # Step A from ca (depth da).
                    m1 = -1
                    m2 = -1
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
                            m2 = nb
                    elif v == 2:
                        return da + db + 1
                    nb = ca - 1
                    v = g[nb]
                    if v == 46:
                        g[nb] = 1
                        if m1 < 0:
                            m1 = nb
                        elif m2 < 0:
                            m2 = nb
                        else:
                            fa = [m1, m2, nb]
                            m2 = nb
                    elif v == 2:
                        return da + db + 1
                    nb = ca + 1
                    v = g[nb]
                    if v == 46:
                        g[nb] = 1
                        if m1 < 0:
                            m1 = nb
                        elif m2 < 0:
                            m2 = nb
                        elif len(fa) == 1:
                            fa = [m1, m2, nb]
                        else:
                            fa.append(nb)
                    elif v == 2:
                        return da + db + 1
                    if m1 < 0:
                        return -1
                    da += 1
                    if m2 >= 0:
                        if len(fa) == 1:
                            fa = [m1, m2]
                        fb[0] = cb
                        b_next = True
                        break
                    ca = m1
                    # Step B from cb (depth db).
                    m1 = -1
                    m2 = -1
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
                            m2 = nb
                    elif v == 1:
                        return da + db + 1
                    nb = cb - 1
                    v = g[nb]
                    if v == 46:
                        g[nb] = 2
                        if m1 < 0:
                            m1 = nb
                        elif m2 < 0:
                            m2 = nb
                        else:
                            fb = [m1, m2, nb]
                            m2 = nb
                    elif v == 1:
                        return da + db + 1
                    nb = cb + 1
                    v = g[nb]
                    if v == 46:
                        g[nb] = 2
                        if m1 < 0:
                            m1 = nb
                        elif m2 < 0:
                            m2 = nb
                        elif len(fb) == 1:
                            fb = [m1, m2, nb]
                        else:
                            fb.append(nb)
                    elif v == 1:
                        return da + db + 1
                    if m1 < 0:
                        return -1
                    db += 1
                    if m2 >= 0:
                        if len(fb) == 1:
                            fb = [m1, m2]
                        fa[0] = ca
                        break
                    cb = m1
                if b_next:
                    pass
                else:
                    continue
            else:
                # Expand A's frontier (depth da) one level.
                if len(fa) == 1:
                    n = fa[0]
                    m1 = -1
                    m2 = -1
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
                            m2 = nb
                    elif v == 2:
                        return da + db + 1
                    nb = n - 1
                    v = g[nb]
                    if v == 46:
                        g[nb] = 1
                        if m1 < 0:
                            m1 = nb
                        elif m2 < 0:
                            m2 = nb
                        else:
                            fa.append(nb)
                    elif v == 2:
                        return da + db + 1
                    nb = n + 1
                    v = g[nb]
                    if v == 46:
                        g[nb] = 1
                        if m1 < 0:
                            m1 = nb
                        elif m2 < 0:
                            m2 = nb
                        else:
                            fa.append(nb)
                    elif v == 2:
                        return da + db + 1
                    if m1 < 0:
                        return -1
                    fa[0] = m1
                    if m2 >= 0:
                        fa.append(m2)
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
                da += 1
        # Expand B's frontier (depth db) one level.
        b_next = False
        if len(fb) == 1:
            n = fb[0]
            m1 = -1
            m2 = -1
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
                    m2 = nb
            elif v == 1:
                return da + db + 1
            nb = n - 1
            v = g[nb]
            if v == 46:
                g[nb] = 2
                if m1 < 0:
                    m1 = nb
                elif m2 < 0:
                    m2 = nb
                else:
                    fb.append(nb)
            elif v == 1:
                return da + db + 1
            nb = n + 1
            v = g[nb]
            if v == 46:
                g[nb] = 2
                if m1 < 0:
                    m1 = nb
                elif m2 < 0:
                    m2 = nb
                else:
                    fb.append(nb)
            elif v == 1:
                return da + db + 1
            if m1 < 0:
                return -1
            fb[0] = m1
            if m2 >= 0:
                fb.append(m2)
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
        db += 1


def solve_maze(rows, r_count, c_count):
    g, w = _padded(rows, r_count, c_count)
    si = g.find(83)  # 'S'
    ei = g.find(69)  # 'E'
    cells = r_count * c_count
    # Inner walls = '#' count minus the padding border (2R + 2C + 4).
    # Bitsets win while frontiers run broad; past ~42% walls the
    # frontiers thin out (corridors, percolation mazes) and the cell
    # search, whose cost follows explored cells, takes over.
    if cells >= 600 and (g.count(35) - 2 * (r_count + c_count) - 4) * 50 < cells * 21:
        return solve_bits(g, w, si, ei)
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
