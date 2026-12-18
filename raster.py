"""A tiny anti-aliased vector rasteriser using only the Python standard library.

Shapes are lists of polygons (each a list of (x, y)). A scanline fill with
four sub-scanlines per pixel row and exact horizontal span coverage gives
smooth edges; flat interiors are written as whole byte slices, so a
1024x1024 scene with a few hundred shapes renders in a few seconds.
"""
import math
import struct
import zlib

SUB = 4


def ellipse(cx, cy, rx, ry, rot=0.0, n=None):
    if n is None:
        n = max(16, min(72, int(max(rx, ry) * 0.6)))
    cr, sr = math.cos(rot), math.sin(rot)
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        x, y = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + x * cr - y * sr, cy + x * sr + y * cr))
    return pts


def spline(pts, closed=True, n=8):
    """Catmull-Rom curve through pts, flattened to a polyline."""
    m = len(pts)
    out = []
    span = m if closed else m - 1
    for i in range(span):
        if closed:
            p0, p1, p2, p3 = pts[(i - 1) % m], pts[i], pts[(i + 1) % m], pts[(i + 2) % m]
        else:
            p0 = pts[max(i - 1, 0)]
            p1, p2 = pts[i], pts[i + 1]
            p3 = pts[min(i + 2, m - 1)]
        for t in range(n):
            u = t / n
            u2, u3 = u * u, u * u * u
            out.append(tuple(
                0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * u
                       + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * u2
                       + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * u3)
                for k in (0, 1)))
    if not closed:
        out.append(pts[-1])
    return out


def offset_ring(pts, width, closed):
    """Polygons covering a stroke of the given width along a polyline."""
    n = len(pts)
    hw = width / 2.0
    left, right = [], []
    for i in range(n):
        a = pts[i - 1] if (i > 0 or closed) else pts[i]
        b = pts[i]
        c = pts[(i + 1) % n] if (i < n - 1 or closed) else pts[i]
        n1 = _unit_normal(a, b)
        n2 = _unit_normal(b, c)
        if n1 == (0.0, 0.0):
            n1 = n2
        if n2 == (0.0, 0.0):
            n2 = n1
        nx, ny = n1[0] + n2[0], n1[1] + n2[1]
        ln = math.hypot(nx, ny)
        if ln < 1e-6:
            nx, ny = n2
            k = 1.0
        else:
            nx, ny = nx / ln, ny / ln
            k = 1.0 / max(nx * n2[0] + ny * n2[1], 0.5)
        left.append((b[0] + nx * hw * k, b[1] + ny * hw * k))
        right.append((b[0] - nx * hw * k, b[1] - ny * hw * k))
    if closed:
        return [left, right[::-1]]
    caps = [ellipse(pts[0][0], pts[0][1], hw, hw, n=12), ellipse(pts[-1][0], pts[-1][1], hw, hw, n=12)]
    return [_orient(p) for p in [left + right[::-1]] + caps]


def _unit_normal(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    ln = math.hypot(dx, dy)
    if ln < 1e-9:
        return (0.0, 0.0)
    return (-dy / ln, dx / ln)


def segments(pts, width):
    """Round-capped stroke built from one quad per segment plus a disc per vertex."""
    hw = width / 2.0
    polys = []
    for i, p in enumerate(pts):
        polys.append(ellipse(p[0], p[1], hw, hw, n=10))
        if i:
            q = pts[i - 1]
            nx, ny = _unit_normal(q, p)
            polys.append([(q[0] + nx * hw, q[1] + ny * hw), (p[0] + nx * hw, p[1] + ny * hw),
                          (p[0] - nx * hw, p[1] - ny * hw), (q[0] - nx * hw, q[1] - ny * hw)])
    return [_orient(p) for p in polys]


def _orient(poly):
    s = 0.0
    for i in range(len(poly)):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % len(poly)]
        s += x0 * y1 - x1 * y0
    return poly if s >= 0 else poly[::-1]


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.rows = [bytearray(bytes(bg) * w) for _ in range(h)]
        self._tabs = {}

    def _tab(self, c, a):
        key = (c, int(a * 255))
        t = self._tabs.get(key)
        if t is None:
            t = bytes(min(255, max(0, int(v + (c - v) * a + 0.5))) for v in range(256))
            self._tabs[key] = t
        return t

    def fill(self, polys, color, alpha=1.0, evenodd=False):
        """Fill polygons; color is an (r, g, b) tuple or a function of the row y."""
        if polys and not isinstance(polys[0][0], (tuple, list)):
            polys = [polys]
        edges = []
        top, bottom = 1e9, -1e9
        for poly in polys:
            n = len(poly)
            for i in range(n):
                x0, y0 = poly[i]
                x1, y1 = poly[(i + 1) % n]
                if y0 == y1:
                    continue
                if y0 < y1:
                    edges.append((y0, y1, x0, (x1 - x0) / (y1 - y0), 1))
                else:
                    edges.append((y1, y0, x1, (x0 - x1) / (y0 - y1), -1))
                top = min(top, y0, y1)
                bottom = max(bottom, y0, y1)
        if not edges:
            return
        edges.sort()
        first = max(0, int(math.floor(top)))
        last = min(self.h - 1, int(math.ceil(bottom)))
        w = self.w
        active = []
        nxt = 0
        total = len(edges)
        wt = 1.0 / SUB
        for y in range(first, last + 1):
            while nxt < total and edges[nxt][0] < y + 1:
                active.append(edges[nxt])
                nxt += 1
            active = [e for e in active if e[1] > y]
            if not active:
                continue
            part, diff = {}, {}
            for s in range(SUB):
                sy = y + (s + 0.5) / SUB
                xs = [(e[2] + e[3] * (sy - e[0]), e[4]) for e in active if e[0] <= sy < e[1]]
                if not xs:
                    continue
                xs.sort()
                wind = 0
                start = 0.0
                for x, d in xs:
                    was = wind
                    wind += d
                    inside_before = (was & 1) if evenodd else (was != 0)
                    inside_after = (wind & 1) if evenodd else (wind != 0)
                    if not inside_before and inside_after:
                        start = x
                    elif inside_before and not inside_after:
                        a = min(max(start, 0.0), w)
                        b = min(max(x, 0.0), w)
                        if b <= a:
                            continue
                        ia, ib = int(a), int(b)
                        if ia == ib:
                            part[ia] = part.get(ia, 0.0) + (b - a) * wt
                        else:
                            part[ia] = part.get(ia, 0.0) + (ia + 1 - a) * wt
                            part[ib] = part.get(ib, 0.0) + (b - ib) * wt
                            diff[ia + 1] = diff.get(ia + 1, 0.0) + wt
                            diff[ib] = diff.get(ib, 0.0) - wt
            if part or diff:
                col = color(y) if callable(color) else color
                self._compose(self.rows[y], part, diff, col, alpha)

    def _compose(self, row, part, diff, col, alpha):
        w = self.w
        keys = sorted(set(part) | set(diff))
        run = 0.0
        last = len(keys) - 1
        for i, k in enumerate(keys):
            run += diff.get(k, 0.0)
            if 0 <= k < w:
                c = (run + part.get(k, 0.0)) * alpha
                if c >= 0.998:
                    row[3 * k:3 * k + 3] = bytes(col)
                elif c > 0.004:
                    for ch in range(3):
                        v = row[3 * k + ch]
                        row[3 * k + ch] = int(v + (col[ch] - v) * c + 0.5)
            nx = keys[i + 1] if i < last else k + 1
            if run > 0.004 and nx > k + 1:
                x0, x1 = max(k + 1, 0), min(nx, w)
                if x0 < x1:
                    a = min(run, 1.0) * alpha
                    if a >= 0.998:
                        row[3 * x0:3 * x1] = bytes(col) * (x1 - x0)
                    else:
                        for ch in range(3):
                            seg = row[3 * x0 + ch:3 * x1:3]
                            row[3 * x0 + ch:3 * x1:3] = seg.translate(self._tab(col[ch], a))

    def disc(self, cx, cy, rx, ry, color, alpha=1.0, rot=0.0):
        self.fill([ellipse(cx, cy, rx, ry, rot)], color, alpha)

    def stroke(self, pts, width, color, closed=False, alpha=1.0):
        self.fill(offset_ring(pts, width, closed), color, alpha)

    def line(self, pts, width, color, alpha=1.0):
        self.fill(segments(pts, width), color, alpha)

    def shape(self, pts, color, line=None, lw=6, alpha=1.0):
        """Closed outline-and-fill cartoon shape."""
        self.fill([pts], color, alpha)
        if line:
            self.stroke(pts, lw, line, closed=True)

    def png(self):
        raw = b"".join(b"\x00" + bytes(r) for r in self.rows)
        def chunk(tag, data):
            body = tag + data
            return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xffffffff)
        head = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head)
                + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
