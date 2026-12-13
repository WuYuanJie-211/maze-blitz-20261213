import posix
import sys

_T = bytes.maketrans(b"#.SE", b"0111")


def _bits(w, si, ei, m, switch=False):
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
        if switch and da == 6:
            ka = fa.bit_count()
            kb = fb.bit_count()
            words = m.bit_length() // 30
            if ka + kb <= 3 or (ka + kb <= 6 and words >= 180) or (min(ka, kb) <= 1 and words >= 250):
                return None
        if switch and da == 14:
            if fa.bit_count() + fb.bit_count() <= 4:
                return None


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
            if len(fa) == 1:
                c = fa[0]
                while True:
                    m1 = -1
                    lst = None
                    nb = c - w
                    v = g[nb]
                    if v == 46:
                        g[nb] = 1
                        m1 = nb
                    elif v == 2:
                        return da + db + 1
                    nb = c + w
                    v = g[nb]
                    if v == 46:
                        g[nb] = 1
                        if m1 < 0:
                            m1 = nb
                        else:
                            lst = [m1, nb]
                    elif v == 2:
                        return da + db + 1
                    nb = c - 1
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
                    nb = c + 1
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
                        break
                    c = m1
                continue
            nf = []
            ap = nf.append
            for c in fa:
                nb = c - w
                v = g[nb]
                if v == 46:
                    g[nb] = 1
                    ap(nb)
                elif v == 2:
                    return da + db + 1
                nb = c + w
                v = g[nb]
                if v == 46:
                    g[nb] = 1
                    ap(nb)
                elif v == 2:
                    return da + db + 1
                nb = c - 1
                v = g[nb]
                if v == 46:
                    g[nb] = 1
                    ap(nb)
                elif v == 2:
                    return da + db + 1
                nb = c + 1
                v = g[nb]
                if v == 46:
                    g[nb] = 1
                    ap(nb)
                elif v == 2:
                    return da + db + 1
            fa = nf
            da += 1
        else:
            if len(fb) == 1:
                c = fb[0]
                while True:
                    m1 = -1
                    lst = None
                    nb = c - w
                    v = g[nb]
                    if v == 46:
                        g[nb] = 2
                        m1 = nb
                    elif v == 1:
                        return da + db + 1
                    nb = c + w
                    v = g[nb]
                    if v == 46:
                        g[nb] = 2
                        if m1 < 0:
                            m1 = nb
                        else:
                            lst = [m1, nb]
                    elif v == 1:
                        return da + db + 1
                    nb = c - 1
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
                    nb = c + 1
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
                        break
                    c = m1
                continue
            nf = []
            ap = nf.append
            for c in fb:
                nb = c - w
                v = g[nb]
                if v == 46:
                    g[nb] = 2
                    ap(nb)
                elif v == 1:
                    return da + db + 1
                nb = c + w
                v = g[nb]
                if v == 46:
                    g[nb] = 2
                    ap(nb)
                elif v == 1:
                    return da + db + 1
                nb = c - 1
                v = g[nb]
                if v == 46:
                    g[nb] = 2
                    ap(nb)
                elif v == 1:
                    return da + db + 1
                nb = c + 1
                v = g[nb]
                if v == 46:
                    g[nb] = 2
                    ap(nb)
                elif v == 1:
                    return da + db + 1
            fb = nf
            db += 1
    return -1


def _is_lattice(tokens, start, r_count):
    for r in range(r_count):
        row = tokens[start + r]
        if r & 1:
            if 35 in row[1::2]:
                return False
        else:
            seg = row[0::2]
            if seg.count(35) != len(seg):
                return False
    return True


def _lattice(g, w, si, ei, r_count, c_count):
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
    la = 0
    lb = 0
    w2 = 2 * w
    while fa and fb:
        if len(fa) <= len(fb):
            nf = []
            ap = nf.append
            for p in fa:
                if g[p - 1] != 35:
                    nb = p - 2
                    v = g[nb]
                    if v == 2:
                        return base_a + base_b + 2 * (la + lb + 1)
                    if v != 1 and v != 35:
                        g[nb] = 1
                        ap(nb)
                if g[p + 1] != 35:
                    nb = p + 2
                    v = g[nb]
                    if v == 2:
                        return base_a + base_b + 2 * (la + lb + 1)
                    if v != 1 and v != 35:
                        g[nb] = 1
                        ap(nb)
                if g[p - w] != 35:
                    nb = p - w2
                    v = g[nb]
                    if v == 2:
                        return base_a + base_b + 2 * (la + lb + 1)
                    if v != 1 and v != 35:
                        g[nb] = 1
                        ap(nb)
                if g[p + w] != 35:
                    nb = p + w2
                    v = g[nb]
                    if v == 2:
                        return base_a + base_b + 2 * (la + lb + 1)
                    if v != 1 and v != 35:
                        g[nb] = 1
                        ap(nb)
            fa = nf
            la += 1
        else:
            nf = []
            ap = nf.append
            for p in fb:
                if g[p - 1] != 35:
                    nb = p - 2
                    v = g[nb]
                    if v == 1:
                        return base_a + base_b + 2 * (la + lb + 1)
                    if v != 2 and v != 35:
                        g[nb] = 2
                        ap(nb)
                if g[p + 1] != 35:
                    nb = p + 2
                    v = g[nb]
                    if v == 1:
                        return base_a + base_b + 2 * (la + lb + 1)
                    if v != 2 and v != 35:
                        g[nb] = 2
                        ap(nb)
                if g[p - w] != 35:
                    nb = p - w2
                    v = g[nb]
                    if v == 1:
                        return base_a + base_b + 2 * (la + lb + 1)
                    if v != 2 and v != 35:
                        g[nb] = 2
                        ap(nb)
                if g[p + w] != 35:
                    nb = p + w2
                    v = g[nb]
                    if v == 1:
                        return base_a + base_b + 2 * (la + lb + 1)
                    if v != 2 and v != 35:
                        g[nb] = 2
                        ap(nb)
            fb = nf
            lb += 1
    return -1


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
        w = c_count + 2
        border = b"#" * w
        parts = [border]
        pap = parts.append
        for i in range(r_count):
            pap(b"#" + tokens[idx + i] + b"#")
        idx += r_count
        pap(border)
        g = bytearray(b"".join(parts))
        si = g.find(83)
        ei = g.find(69)
        if r_count * c_count < 100:
            ap(str(_cells(g, w, si, ei)))
            continue
        m = int(g.translate(_T), 2)
        n = len(g) - 1
        v = m.bit_count()
        e = ((m >> 1) & m).bit_count() + ((m >> w) & m).bit_count()
        if e < v + (v >> 4) and r_count >= 3 and c_count >= 3 and _is_lattice(tokens, idx - r_count, r_count):
            ap(str(_lattice(g, w, si, ei, r_count, c_count)))
        elif e < v + (v >> 5):
            r = _cells(g, w, si, ei, True)
            ap(str(_bits(w, n - si, n - ei, m) if r is None else r))
        else:
            r = _bits(w, n - si, n - ei, m, True)
            ap(str(_cells(g, w, si, ei) if r is None else r))
    return ("\n".join(out) + "\n").encode()


def main():
    in_dir = posix.environ.get(b"MAKEFUN_INPUT_DIR", b"/input").decode()
    name = None
    try:
        for entry in posix.listdir(in_dir):
            if entry.endswith(".in"):
                name = entry
                break
    except OSError:
        name = None
    if name is not None:
        fd = posix.open(in_dir + "/" + name, posix.O_RDONLY)
        chunks = []
        while True:
            chunk = posix.read(fd, 262144)
            if not chunk:
                break
            chunks.append(chunk)
        posix.close(fd)
        result = solve_batch(b"".join(chunks))
        out_dir = posix.environ.get(b"MAKEFUN_OUTPUT_DIR", b"/output").decode()
        fd = posix.open(out_dir + "/" + name[:-3] + ".out", posix.O_WRONLY | posix.O_CREAT | posix.O_TRUNC, 0o644)
        try:
            posix.write(fd, result)
            posix.fchmod(fd, 0o644)
        finally:
            posix.close(fd)
    else:
        sys.stdout.buffer.write(solve_batch(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
