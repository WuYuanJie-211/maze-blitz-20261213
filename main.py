import posix

_T = bytes.maketrans(b"#.SE", b"0111")


def _bits(w, si, ei, m):
    fa = 1 << si
    fb = 1 << ei
    ua = m ^ fa
    ub = m ^ fb
    da = 0
    db = 0
    while True:
        nb = (fa << 1 | fa >> 1 | fa << w | fa >> w) & ua
        da += 1
        if nb & fb:
            return da + db
        if not nb:
            return -1
        ua ^= nb
        fa = nb
        nb = (fb << 1 | fb >> 1 | fb << w | fb >> w) & ub
        db += 1
        if nb & fa:
            return da + db
        if not nb:
            return -1
        ub ^= nb
        fb = nb
        if da == 6:
            if fa.bit_count() + fb.bit_count() <= 4:
                return None
        elif da == 14:
            if fa.bit_count() + fb.bit_count() <= 3:
                return None


def _lattice(rows, r_count, c_count, sr, sc, er, ec):
    vw = c_count // 2
    vh = r_count // 2
    eh = 0
    ev = 0
    last_col = (1 << vw) - 1 ^ (1 << (vw - 1))
    for vr in range(vh):
        row = rows[2 * vr + 1]
        eh |= (int(row[2::2][::-1].translate(_T), 2) & last_col) << (vr * vw)
        if vr + 1 < vh:
            ev |= int(rows[2 * vr + 2][1::2][::-1].translate(_T), 2) << (vr * vw)
    def entries(r, c):
        if r & 1 and c & 1:
            return 1 << ((r // 2) * vw + c // 2), 0
        if r & 1:
            vc = c // 2
            return (1 << ((r // 2) * vw + vc - 1) if vc > 0 else 0) | (1 << ((r // 2) * vw + vc) if vc < vw else 0), 1
        vr = r // 2
        return (1 << ((vr - 1) * vw + c // 2) if vr > 0 else 0) | (1 << (vr * vw + c // 2) if vr < vh else 0), 1

    fa, ba = entries(sr, sc)
    fb, bb = entries(er, ec)
    if fa & fb:
        return ba + bb
    vm = (1 << (vw * vh)) - 1
    ua = vm ^ fa
    ub = vm ^ fb
    da = 0
    db = 0
    while True:
        nb = ((fa & eh) << 1 | (fa >> 1) & eh | (fa & ev) << vw | (fa >> vw) & ev) & ua
        da += 1
        if nb & fb:
            return ba + bb + 2 * (da + db)
        if not nb:
            return -1
        ua ^= nb
        fa = nb
        nb = ((fb & eh) << 1 | (fb >> 1) & eh | (fb & ev) << vw | (fb >> vw) & ev) & ub
        db += 1
        if nb & fa:
            return ba + bb + 2 * (da + db)
        if not nb:
            return -1
        ub ^= nb
        fb = nb


def _resolve(kb, ke, fe_k):
    if fe_k is not None and fe_k <= kb and fe_k <= ke:
        return fe_k, 2
    if ke <= kb and ke < (1 << 30):
        return ke, 3
    if kb < (1 << 30):
        return kb, 1
    return 0, 0


def _scan_h(g, w, c, step):
    # corridor scan from branch cell c in direction step (+1/-1); g[c+step] open (46/69/83).
    # returns (k, kind): kind 0 dead, 1 branch at c+step*k, 2 E at c+step*k, 3 E beside c+step*k
    rs = c - c % w
    if step > 0:
        end = g.find(35, c + 1, rs + w)
        fe = g.find(69, c + 1, end)
        if fe > 0:
            end = fe
        kb = 1 << 30
        ke = 1 << 30
        for off in (-w, w):
            for ch in (46, 83):
                x = g.find(ch, c + 1 + off, end + off)
                if x > 0 and x - (c + off) < kb:
                    kb = x - (c + off)
            x = g.find(69, c + 1 + off, end + off)
            if x > 0 and x - (c + off) < ke:
                ke = x - (c + off)
        return _resolve(kb, ke, fe - c if fe > 0 else None)
    end = g.rfind(35, rs, c)
    fe = g.rfind(69, end, c)
    if fe > end:
        end = fe
    kb = 1 << 30
    ke = 1 << 30
    for off in (-w, w):
        for ch in (46, 83):
            x = g.rfind(ch, end + 1 + off, c + off)
            if x > 0 and (c + off) - x < kb:
                kb = (c + off) - x
        x = g.rfind(69, end + 1 + off, c + off)
        if x > 0 and (c + off) - x < ke:
            ke = (c + off) - x
    return _resolve(kb, ke, c - fe if fe > 0 and fe == end else None)


def _scan_v(g, w, c, step):
    col = c % w
    p = c // w
    cc = bytes(g[col::w])
    lc = bytes(g[col - 1::w])
    rc = bytes(g[col + 1::w])
    if step > 0:
        end = cc.find(35, p + 1)
        fe = cc.find(69, p + 1, end)
        if fe > 0:
            end = fe
        kb = 1 << 30
        ke = 1 << 30
        for colb in (lc, rc):
            for ch in (46, 83):
                x = colb.find(ch, p + 1, end)
                if x > 0 and x - p < kb:
                    kb = x - p
            x = colb.find(69, p + 1, end)
            if x > 0 and x - p < ke:
                ke = x - p
        return _resolve(kb, ke, fe - p if fe > 0 else None)
    end = cc.rfind(35, 0, p)
    fe = cc.rfind(69, end, p)
    if fe > end:
        end = fe
    kb = 1 << 30
    ke = 1 << 30
    for colb in (lc, rc):
        for ch in (46, 83):
            x = colb.rfind(ch, end + 1, p)
            if x > 0 and p - x < kb:
                kb = p - x
        x = colb.rfind(69, end + 1, p)
        if x > 0 and p - x < ke:
            ke = p - x
    return _resolve(kb, ke, p - fe if fe > 0 and fe == end else None)


def _seg(g, w, si, ei):
    dist = {si: 0}
    heap = [(0, si)]
    while heap:
        d, c = heap[0]
        last = heap.pop()
        if heap:
            heap[0] = last
            i = 0
            n = len(heap)
            while True:
                l = 2 * i + 1
                r = l + 1
                s = i
                if l < n and heap[l] < heap[s]:
                    s = l
                if r < n and heap[r] < heap[s]:
                    s = r
                if s == i:
                    break
                heap[i], heap[s] = heap[s], heap[i]
                i = s
        if d != dist.get(c):
            continue
        if c == ei:
            return d
        for step in (1, -1, w, -w):
            nb = c + step
            v = g[nb]
            if v == 35:
                continue
            if v == 69:
                return d + 1
            if step == 1 or step == -1:
                k, kind = _scan_h(g, w, c, step)
            else:
                k, kind = _scan_v(g, w, c, step)
            if kind == 2:
                nc = ei
                nd = d + k
            elif kind == 3:
                nc = ei
                nd = d + k + 1
            elif kind == 1:
                nc = c + step * k
                nd = d + k
            else:
                continue
            if nd < dist.get(nc, 1 << 30):
                dist[nc] = nd
                heap.append((nd, nc))
                i = len(heap) - 1
                while i > 0:
                    par = (i - 1) // 2
                    if heap[par] <= heap[i]:
                        break
                    heap[par], heap[i] = heap[i], heap[par]
                    i = par
    return -1


def _expand_side(g, w, frontier, own, other, d_own, d_other):
    if len(frontier) == 1:
        c = frontier[0]
        while True:
            nxt = []
            for nb in (c - w, c + w, c - 1, c + 1):
                v = g[nb]
                if v == 46:
                    nxt.append(nb)
                elif v == other:
                    return d_own + d_other + 1
            if not nxt:
                return -1
            d_own += 1
            if len(nxt) > 1:
                for nb in nxt:
                    g[nb] = own
                return nxt, d_own
            c = nxt[0]
            g[c] = own
    nf = []
    ap = nf.append
    for c in frontier:
        for nb in (c - w, c + w, c - 1, c + 1):
            v = g[nb]
            if v == 46:
                g[nb] = own
                ap(nb)
            elif v == other:
                return d_own + d_other + 1
    return nf, d_own + 1


def _cells(g, w, si, ei, switch=False):
    g[si] = 1
    g[ei] = 2
    fa = [si]
    fb = [ei]
    da = 0
    db = 0
    while fa and fb:
        if switch and da + db >= 10 and len(fa) + len(fb) > 48:
            return None
        if len(fa) <= len(fb):
            r = _expand_side(g, w, fa, 1, 2, da, db)
            if type(r) is int:
                return r
            fa, da = r
        else:
            r = _expand_side(g, w, fb, 2, 1, db, da)
            if type(r) is int:
                return r
            fb, db = r
    return -1


def _lat_expand(g, w, frontier, own, other, la, lb, base):
    nf = []
    ap = nf.append
    w2 = 2 * w
    for p in frontier:
        if g[p - 1] != 35:
            nb = p - 2
            v = g[nb]
            if v == other:
                return base + 2 * (la + lb + 1)
            if v != own and v != 35:
                g[nb] = own
                ap(nb)
        if g[p + 1] != 35:
            nb = p + 2
            v = g[nb]
            if v == other:
                return base + 2 * (la + lb + 1)
            if v != own and v != 35:
                g[nb] = own
                ap(nb)
        if g[p - w] != 35:
            nb = p - w2
            v = g[nb]
            if v == other:
                return base + 2 * (la + lb + 1)
            if v != own and v != 35:
                g[nb] = own
                ap(nb)
        if g[p + w] != 35:
            nb = p + w2
            v = g[nb]
            if v == other:
                return base + 2 * (la + lb + 1)
            if v != own and v != 35:
                g[nb] = own
                ap(nb)
    return nf, la + 1


def _lattice_cells(g, w, si, ei, r_count, c_count):
    def entries(idx):
        r, c = divmod(idx, w)
        r -= 1
        c -= 1
        if r & 1 and c & 1:
            return [idx], 0
        nodes = []
        if r & 1:
            if c > 0:
                nodes.append(idx - 1)
            if c < c_count - 1:
                nodes.append(idx + 1)
        else:
            if r > 0:
                nodes.append(idx - w)
            if r < r_count - 1:
                nodes.append(idx + w)
        return nodes, 1

    fa, base_a = entries(si)
    fb, base_b = entries(ei)
    for p in fa:
        g[p] = 1
    for p in fb:
        if g[p] == 1:
            return base_a + base_b
        g[p] = 2
    base = base_a + base_b
    la = 0
    lb = 0
    while fa and fb:
        if len(fa) <= len(fb):
            r = _lat_expand(g, w, fa, 1, 2, la, lb, base)
            if type(r) is int:
                return r
            fa, la = r
        else:
            r = _lat_expand(g, w, fb, 2, 1, lb, la, base)
            if type(r) is int:
                return r
            fb, lb = r
    return -1


def _is_lattice(rows):
    for r, row in enumerate(rows):
        if r & 1:
            if 35 in row[1::2]:
                return False
        else:
            seg = row[0::2]
            if seg.count(35) != len(seg):
                return False
    return True


def _build_g(rows, w):
    border = b"#" * w
    parts = [border]
    pap = parts.append
    for row in rows:
        pap(b"#" + row + b"#")
    pap(border)
    return bytearray(b"".join(parts))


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
        w = c_count + 2
        if r_count >= 3 and c_count >= 3 and _is_lattice(rows):
            sr = sc = er = ec = -1
            for r, row in enumerate(rows):
                if sr < 0:
                    c = row.find(83)
                    if c >= 0:
                        sr, sc = r, c
                if er < 0:
                    c = row.find(69)
                    if c >= 0:
                        er, ec = r, c
                if sr >= 0 and er >= 0:
                    break
            if (r_count // 2) * (c_count // 2) <= 1500:
                ap(str(_lattice(rows, r_count, c_count, sr, sc, er, ec)))
            else:
                g = _build_g(rows, w)
                ap(str(_lattice_cells(g, w, (sr + 1) * w + 1 + sc, (er + 1) * w + 1 + ec, r_count, c_count)))
            continue
        g = _build_g(rows, w)
        si = g.find(83)
        ei = g.find(69)
        if r_count * c_count < 100:
            ap(str(_cells(g, w, si, ei)))
            continue
        m = int(g.translate(_T), 2)
        n = len(g) - 1
        v = m.bit_count()
        e = ((m >> 1) & m).bit_count() + ((m >> w) & m).bit_count()
        if e < v + (v >> 5):
            bc = (m & ((m << 1) | (m >> 1)) & ((m << w) | (m >> w))).bit_count()
            if bc * 6 < v:
                r = _seg(g, w, si, ei)
            else:
                r = _cells(g, w, si, ei, True)
                if r is None:
                    r = _bits(w, n - si, n - ei, m)
                    if r is None:
                        r = _cells(_build_g(rows, w), w, si, ei)
        elif v * 4 < r_count * c_count:
            r = _cells(g, w, si, ei, True)
            if r is None:
                r = _bits(w, n - si, n - ei, m)
                if r is None:
                    r = _cells(_build_g(rows, w), w, si, ei)
        else:
            r = _bits(w, n - si, n - ei, m)
            if r is None:
                bc = (m & ((m << 1) | (m >> 1)) & ((m << w) | (m >> w))).bit_count()
                if bc * 6 < v:
                    r = _seg(g, w, si, ei)
                else:
                    r = _cells(g, w, si, ei)
        ap(str(r))
    return ("\n".join(out) + "\n").encode()


def main():
    in_dir = posix.environ.get(b"MAKEFUN_INPUT_DIR", b"/input").decode()
    names = []
    try:
        for entry in posix.listdir(in_dir):
            if entry.endswith(".in"):
                names.append(entry)
    except OSError:
        names = []
    if names:
        out_dir = posix.environ.get(b"MAKEFUN_OUTPUT_DIR", b"/output").decode()
        for name in sorted(names):
            fd = posix.open(in_dir + "/" + name, posix.O_RDONLY)
            chunks = []
            while True:
                chunk = posix.read(fd, 262144)
                if not chunk:
                    break
                chunks.append(chunk)
            posix.close(fd)
            result = solve_batch(b"".join(chunks))
            fd = posix.open(out_dir + "/" + name[:-3] + ".out", posix.O_WRONLY | posix.O_CREAT | posix.O_TRUNC, 0o644)
            try:
                view = memoryview(result)
                while view:
                    view = view[posix.write(fd, view):]
                posix.fchmod(fd, 0o644)
            finally:
                posix.close(fd)
    else:
        import sys
        sys.stdout.buffer.write(solve_batch(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
