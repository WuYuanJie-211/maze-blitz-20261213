"""64-Maze Blitz solver: shortest 4-directional path S -> E per maze.

Strategy
--------
Two bidirectional breadth-first searches share one idea: expand whole
levels, always expanding the side whose frontier is currently smaller,
and take the minimum meeting candidate over the level in which the two
searches first touch.  Expanding complete levels keeps the first touch
optimal even when the two sides' depths drift apart, and expanding the
smaller frontier makes walled-pocket cases finish as soon as the pocket
side runs out of cells.

* ``solve_cells`` runs the search over a flat, wall-padded bytearray.
  Visited cells are re-marked in place (1 = reached from S, 2 = reached
  from E), so the inner loop is four neighbour probes against local
  variables with no tuple/set/dict work per cell.

* ``solve_bits`` runs the same search with Python big integers as
  bitsets: one bit per padded cell, a whole frontier expanded by four
  shifts and a mask.  On large, mostly-open grids this moves thousands
  of frontier cells per C-level operation.  Meeting distance on the far
  side is recovered from the stored per-level frontier bitsets.

The dispatcher picks the bitset search for large mazes whose walls
cover under 45% of the grid and the cell search otherwise; the bitset
search converts itself to the cell search mid-run if the frontiers
stay thin for many levels (a long corridor in disguise).  Input is
read from the single file in
/input and answers are written to /output/<id>.out; when /input is
absent (the listing's free sample check) it falls back to stdin/stdout.
"""

import os
import sys

# '#' -> '0', everything else ('.', 'S', 'E') -> '1', for bitset masks.
_TABLE = bytes(48 if i == 35 else 49 for i in range(256))
_INF = 1 << 30


def _cell_search(g, w, qa, qb, ha, hb, ea, eb, da, db, dist_a, dist_b):
    """Bidirectional BFS loop over a prepared padded grid.

    ``g`` holds 35 for walls, 46 for unvisited open cells, 1/2 for cells
    reached from S/E.  ``qa[ha:ea]`` and ``qb[hb:eb]`` are the current
    frontier levels at distances ``da``/``db``; dist arrays give the
    far-side distance needed for meeting candidates.
    """
    apqa = qa.append
    apqb = qb.append
    inf = _INF
    while ha < ea and hb < eb:
        if ea - ha <= eb - hb:
            da += 1
            best = inf
            for n in qa[ha:ea]:
                nb = n - w
                v = g[nb]
                if v == 46:
                    g[nb] = 1
                    dist_a[nb] = da
                    apqa(nb)
                elif v == 2:
                    cand = da + dist_b[nb]
                    if cand < best:
                        best = cand
                nb = n + w
                v = g[nb]
                if v == 46:
                    g[nb] = 1
                    dist_a[nb] = da
                    apqa(nb)
                elif v == 2:
                    cand = da + dist_b[nb]
                    if cand < best:
                        best = cand
                nb = n - 1
                v = g[nb]
                if v == 46:
                    g[nb] = 1
                    dist_a[nb] = da
                    apqa(nb)
                elif v == 2:
                    cand = da + dist_b[nb]
                    if cand < best:
                        best = cand
                nb = n + 1
                v = g[nb]
                if v == 46:
                    g[nb] = 1
                    dist_a[nb] = da
                    apqa(nb)
                elif v == 2:
                    cand = da + dist_b[nb]
                    if cand < best:
                        best = cand
            if best != inf:
                return best
            ha = ea
            ea = len(qa)
        else:
            db += 1
            best = inf
            for n in qb[hb:eb]:
                nb = n - w
                v = g[nb]
                if v == 46:
                    g[nb] = 2
                    dist_b[nb] = db
                    apqb(nb)
                elif v == 1:
                    cand = db + dist_a[nb]
                    if cand < best:
                        best = cand
                nb = n + w
                v = g[nb]
                if v == 46:
                    g[nb] = 2
                    dist_b[nb] = db
                    apqb(nb)
                elif v == 1:
                    cand = db + dist_a[nb]
                    if cand < best:
                        best = cand
                nb = n - 1
                v = g[nb]
                if v == 46:
                    g[nb] = 2
                    dist_b[nb] = db
                    apqb(nb)
                elif v == 1:
                    cand = db + dist_a[nb]
                    if cand < best:
                        best = cand
                nb = n + 1
                v = g[nb]
                if v == 46:
                    g[nb] = 2
                    dist_b[nb] = db
                    apqb(nb)
                elif v == 1:
                    cand = db + dist_a[nb]
                    if cand < best:
                        best = cand
            if best != inf:
                return best
            hb = eb
            eb = len(qb)
    return -1


def _padded(rows, c_count):
    w = c_count + 2
    wall = b"#" * w
    parts = [wall]
    ap = parts.append
    for row in rows:
        ap(b"#")
        ap(row)
        ap(b"#")
    ap(wall)
    return b"".join(parts), w


def solve_cells(rows, r_count, c_count, s_pos, e_pos):
    """Bidirectional BFS over a flat wall-padded bytearray."""
    raw, w = _padded(rows, c_count)
    g = bytearray(raw)
    n_cells = len(g)
    si = (s_pos[0] + 1) * w + s_pos[1] + 1
    ei = (e_pos[0] + 1) * w + e_pos[1] + 1
    dist_a = [-1] * n_cells
    dist_b = [-1] * n_cells
    g[si] = 1
    g[ei] = 2
    dist_a[si] = 0
    dist_b[ei] = 0
    return _cell_search(g, w, [si], [ei], 0, 0, 1, 1, 0, 0, dist_a, dist_b)


def _bits_to_cells(raw, w, levels_a, levels_b, fa, fb, da, db):
    """Convert bitset search state to cell search state and finish."""
    g = bytearray(raw)
    n_cells = len(g)
    dist_a = [-1] * n_cells
    dist_b = [-1] * n_cells
    for lvl, bits in enumerate(levels_a):
        while bits:
            lsb = bits & -bits
            idx = lsb.bit_length() - 1
            g[idx] = 1
            dist_a[idx] = lvl
            bits ^= lsb
    for lvl, bits in enumerate(levels_b):
        while bits:
            lsb = bits & -bits
            idx = lsb.bit_length() - 1
            g[idx] = 2
            dist_b[idx] = lvl
            bits ^= lsb
    qa = []
    while fa:
        lsb = fa & -fa
        qa.append(lsb.bit_length() - 1)
        fa ^= lsb
    qb = []
    while fb:
        lsb = fb & -fb
        qb.append(lsb.bit_length() - 1)
        fb ^= lsb
    return _cell_search(
        g, w, qa, qb, 0, 0, len(qa), len(qb), da, db, dist_a, dist_b
    )


def solve_bits(rows, r_count, c_count, s_pos, e_pos):
    """Bidirectional BFS with big-integer bitsets (one bit per cell).

    Bitset levels cost the same however small the frontier is, so a
    long thin corridor would waste them.  If many levels pass while
    both frontiers stay tiny relative to the grid, the search state is
    converted and finished with the cell search instead.
    """
    raw, w = _padded(rows, c_count)
    open_mask = int(raw.translate(_TABLE)[::-1], 2)
    si = (s_pos[0] + 1) * w + s_pos[1] + 1
    ei = (e_pos[0] + 1) * w + e_pos[1] + 1
    vis_a = 1 << si
    vis_b = 1 << ei
    fa = vis_a
    fb = vis_b
    levels_a = [fa]
    levels_b = [fb]
    da = 0
    db = 0
    thin = max(8, len(raw) // 300)
    while fa and fb:
        if fa.bit_count() <= fb.bit_count():
            nb = ((fa << 1) | (fa >> 1) | (fa << w) | (fa >> w)) & open_mask & ~vis_a
            da += 1
            meet = nb & vis_b
            if meet:
                for lvl, lb in enumerate(levels_b):
                    if meet & lb:
                        return da + lvl
            vis_a |= nb
            fa = nb
            levels_a.append(fa)
        else:
            nb = ((fb << 1) | (fb >> 1) | (fb << w) | (fb >> w)) & open_mask & ~vis_b
            db += 1
            meet = nb & vis_a
            if meet:
                for lvl, la in enumerate(levels_a):
                    if meet & la:
                        return db + lvl
            vis_b |= nb
            fb = nb
            levels_b.append(fb)
        if (
            da + db >= 120
            and fa
            and fb
            and fa.bit_count() + fb.bit_count() <= thin
        ):
            return _bits_to_cells(raw, w, levels_a, levels_b, fa, fb, da, db)
    return -1


def solve_maze(rows, r_count, c_count):
    s_pos = None
    e_pos = None
    for i, row in enumerate(rows):
        if s_pos is None:
            p = row.find(83)  # 'S'
            if p >= 0:
                s_pos = (i, p)
        if e_pos is None:
            p = row.find(69)  # 'E'
            if p >= 0:
                e_pos = (i, p)
        if s_pos is not None and e_pos is not None:
            break
    cells = r_count * c_count
    if cells >= 3000:
        walls = 0
        for row in rows:
            walls += row.count(35)  # '#'
        # Bitsets win whenever frontiers run broad, which holds until
        # walls approach half the grid (one-cell corridors, perfect
        # mazes); the bitset search also bails out to cells if a maze
        # under this line still turns into a long thin corridor.
        if walls * 20 < cells * 9:
            return solve_bits(rows, r_count, c_count, s_pos, e_pos)
    return solve_cells(rows, r_count, c_count, s_pos, e_pos)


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
    in_dir = "/input"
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
        out_path = os.path.join("/output", name[:-3] + ".out")
        with open(out_path, "wb") as fh:
            fh.write(result)
        os.chmod(out_path, 0o644)
    else:
        data = sys.stdin.buffer.read()
        sys.stdout.buffer.write(solve_batch(data))


if __name__ == "__main__":
    main()
