"""Kirisame CEC A5. All dimensions mm. XY from board's upper left in top view.
Local Z runs from the exterior print bed toward the seam in both parts."""
import math, struct, collections, zipfile
from itertools import product

H = 11.2
W = 46.5   # X: -1.25 .. 45.25
D = 29.6   # Y: -2.80 .. 26.80
X0, X1 = -1.25, 45.25
Y0, Y1 = -2.80, 26.80
R_CORNER = 2.20

SCREWS = list(product((2.80, 41.20), (2.00, 22.00)))
R_BORE = 1.125   # Ø2.25 mm M2 screw shaft clearance
R_CBORE = 2.15   # Ø4.30 mm top screw head counterbore (Lid)
R_HEX = 2.06     # 4.12 mm across-flats bottom M2 hex nut pocket (Base)
R_TILE = 2.42    # isolated deformation boundary around each screw


def model(top, window=False):
    boxes = []
    def box(x, X, y, Y, z, Z, add=True):
        boxes.append((add, x, X, y, Y, z, Z))

    # Main exterior block up to the split seam z = H
    box(X0, X1, Y0, Y1, 0, H)

    # Interior connector & component chambers (leaving corner clamping blocks solid)
    box(-0.20, 44.20, 3.95, 20.05, 1.60, H, False)
    box(10.50, 34.20, -0.20, 24.20, 1.60, H, False)
    for cx0, cx1 in [(4.40, 10.50), (34.20, 39.60)]:
        box(cx0, cx1, -0.20, 24.20, 1.60, H, False)

    # 44.4 x 24.4 PCB seat pocket (0.85 mm per half -> 1.70 mm across 1.60 mm PCB)
    box(-0.20, 44.20, -0.20, 24.20, H - 0.85, H, False)

    # Form-fitting D-shaped HDMI & stadium-rounded USB-C openings with interlocking lips
    if top:
        # Left HDMI (J1, Top): open-bottom U-slot in Lid with small top corner fillets
        box(X0, 0.50, 4.20, 19.80, 3.85, H, False)
        # Right HDMI (J2, Bottom): interlocking downward D-bevel lip closing Base's U-slot
        box(44.25, X1, 4.30, 19.70, H, H + 0.70, True)
        box(44.25, X1, 4.30, 5.85, H + 0.70, H + 2.20, True)
        box(44.25, X1, 18.15, 19.70, H + 0.70, H + 2.20, True)
        # Front USB-C (U1, Top): inner step for XIAO overhang + stadium-rounded upper mouth
        box(13.25, 31.75, 24.00, 25.55, 5.60, H, False)
        box(17.75, 27.25, 25.55, Y1, 5.60, H, False)
        box(17.75, 19.25, 25.65, Y1, 5.60, 7.05, True)
        box(25.75, 27.25, 25.65, Y1, 5.60, 7.05, True)
    else:
        # Left HDMI (J1, Top): interlocking upward D-bevel lip hiding PCB & D-shoulder corners
        box(X0, -0.25, 4.30, 19.70, H, H + 0.70, True)
        box(X0, -0.25, 4.30, 5.85, H + 0.70, H + 2.20, True)
        box(X0, -0.25, 18.15, 19.70, H + 0.70, H + 2.20, True)
        # Right HDMI (J2, Bottom): open-top U-slot in Base for vertical PCB drop-in
        box(43.50, X1, 4.20, 19.80, 3.85, H, False)
        # Front USB-C (U1, Top): interlocking upward stadium-rounded cradle lip
        box(17.85, 27.15, 25.65, Y1, H, H + 1.75, True)
        box(17.85, 19.15, 25.65, Y1, H + 1.75, H + 2.95, True)
        box(25.85, 27.15, 25.65, Y1, H + 1.75, H + 2.95, True)

    # 4 through-PCB M2 fasteners: top counterbore in Lid, deep hex nut pocket in Base
    for sx, sy in SCREWS:
        if top:
            box(sx - R_CBORE, sx + R_CBORE, sy - R_CBORE, sy + R_CBORE, 0, 3.00, False)
            box(sx - R_CBORE, sx + R_CBORE, sy - R_BORE, sy + R_BORE, 3.00, 3.20, False)
            box(sx - R_BORE, sx + R_BORE, sy - R_BORE, sy + R_BORE, 3.20, H, False)
        else:
            box(sx - R_HEX, sx + R_HEX, sy - R_HEX, sy + R_HEX, 0, 5.00, False)
            box(sx - R_HEX, sx + R_HEX, sy - R_BORE, sy + R_BORE, 5.00, 5.20, False)
            box(sx - R_BORE, sx + R_BORE, sy - R_BORE, sy + R_BORE, 5.20, H, False)

    # Optional service window shifted +1.25 mm in Y with XIAO U1
    if top and window:
        box(14.90, 30.10, 4.50, 19.15, 0, 1.60, False)

    # Direction icons (0.50 mm deep top relief) or bottom decorative grille
    if top:
        # Left (HOST / PC): Open Laptop (hollow screen frame + wider keyboard base deck)
        box(4.50, 10.70, 8.20, 12.90, 0, 0.50, False)
        box(5.50, 9.70, 9.20, 11.90, 0, 0.50, True)
        box(3.30, 11.90, 13.55, 14.80, 0, 0.50, False)
        # Right (TV): Widescreen 16:9 TV + splayed dual-leg stand
        box(32.30, 40.50, 8.20, 13.30, 0, 0.50, False)
        box(33.30, 39.50, 9.20, 12.30, 0, 0.50, True)
        box(34.20, 35.25, 13.30, 15.30, 0, 0.50, False)
        box(37.55, 38.60, 13.30, 15.30, 0, 0.50, False)
    else:
        for i in range(4):
            box(14.50, 29.50, 7.80 + i * 2.50, 8.90 + i * 2.50, 0, 0.40, False)

    axes = [set() for _ in range(3)]
    for _, *p in boxes:
        for n in range(3):
            axes[n].update(p[2 * n:2 * n + 2])

    # Refine screw tiles (including exact ±R/√3 vertices for sharp regular hexagon corners)
    r_outer = R_CBORE if top else R_HEX
    s3 = math.sqrt(3.0)
    for a, b in SCREWS:
        axes[0].update([round(a - R_TILE, 6), round(a + R_TILE, 6)])
        axes[1].update([round(b - R_TILE, 6), round(b + R_TILE, 6)])
        for r in (R_BORE, r_outer):
            for i in range(-6, 7):
                axes[0].add(round(a + r * i / 6, 6))
                axes[1].add(round(b + r * i / 6, 6))
        if not top:
            for sgn in (-1, 1):
                axes[0].add(round(a + sgn * R_HEX / s3, 6))

    # Refine 2.20 mm rounded exterior corners
    cx0, cx1 = X0 + R_CORNER, X1 - R_CORNER
    cy0, cy1 = Y0 + R_CORNER, Y1 - R_CORNER
    for a, b in product((cx0, cx1), (cy0, cy1)):
        for i in range(-8, 9):
            axes[0].add(round(a + R_CORNER * i / 8, 6))
            axes[1].add(round(b + R_CORNER * i / 8, 6))

    # Refine USB-C stadium corner Z layers for smooth rounded pill arcs
    for i in range(1, 7):
        if top:
            axes[2].add(round(5.60 + 1.45 * i / 6, 6))
        else:
            axes[2].add(round(H + 1.75 + 1.20 * i / 6, 6))

    # Refine TV stand slant transition zone
    if top:
        axes[0].add(36.40)
        axes[1].update([13.30, 15.30, 16.30])

    X, Y, Z = [sorted(set(round(v, 6) for v in l)) for l in axes]
    X = [x for x in X if X0 <= x <= X1]
    Y = [y for y in Y if Y0 <= y <= Y1]

    def idx(v, x):
        return v.index(round(x, 6))

    solids = set()
    for add, x, Xa, y, Ya, z, Za in boxes:
        cells = product(range(idx(X, x), idx(X, Xa)), range(idx(Y, y), idx(Y, Ya)), range(idx(Z, z), idx(Z, Za)))
        (solids.update if add else solids.difference_update)(cells)

    verts = []
    lookup = {}
    tri = []

    def vertex(v):
        if v in lookup:
            return lookup[v]
        i, j, k = v
        x, y, z = X[i], Y[j], Z[k]

        # 1. Conformal mapping inside each isolated screw tile
        for a, b in SCREWS:
            dx, dy = x - a, y - b
            u = max(abs(dx), abs(dy))
            if 1e-9 < u < R_TILE - 1e-7:
                hyp = math.hypot(dx, dy)
                ca, sa = dx / hyp, dy / hyp
                rho1 = R_BORE
                if top:
                    rho2 = R_CBORE
                else:
                    h_norm = max(abs(sa), 0.5 * (s3 * abs(ca) + abs(sa)))
                    rho2 = R_HEX / h_norm
                rho3 = R_TILE * hyp / u
                if u <= R_BORE + 1e-7:
                    rho = (u / R_BORE) * rho1
                elif u <= r_outer + 1e-7:
                    t = (u - R_BORE) / (r_outer - R_BORE)
                    rho = rho1 + t * (rho2 - rho1)
                else:
                    t = (u - r_outer) / (R_TILE - r_outer)
                    rho = rho2 + t * (rho3 - rho2)
                x, y = a + rho * ca, b + rho * sa
                break

        # 2. 45-degree HDMI D-profile bevel on interlocking lips (z > H + 0.70)
        if z > H + 0.70 + 1e-7 and ((not top and x < 0.0) or (top and x > 44.0)):
            t_d = min(1.0, (z - (H + 0.70)) / 1.50)
            if 4.30 < y <= 5.85 + 1e-7:
                y = 4.30 + (y - 4.30) * (1.55 - 1.45 * t_d) / 1.55
            elif 18.15 - 1e-7 <= y < 19.70:
                y = 19.70 - (19.70 - y) * (1.55 - 1.45 * t_d) / 1.55

        # 3. Stadium-rounded USB-C mouth arcs (smooth circular fillets on upper & lower corners)
        if y > 25.60:
            if top and 5.60 < z <= 7.05 + 1e-7:
                dz = z - 5.60
                arc_w = 1.50 - math.sqrt(max(0.0, 1.50 * 1.50 - (1.50 - dz) ** 2))
                if 17.75 < x <= 19.25 + 1e-7:
                    x = 17.75 + (x - 17.75) * (arc_w / 1.50)
                elif 25.75 - 1e-7 <= x < 27.25:
                    x = 27.25 - (27.25 - x) * (arc_w / 1.50)
            elif not top and H + 1.75 < z <= H + 2.95 + 1e-7:
                dz = z - (H + 1.75)
                arc_w = 1.30 - math.sqrt(max(0.0, 1.30 * 1.30 - (1.30 - dz) ** 2))
                if 17.85 < x <= 19.15 + 1e-7:
                    x = 17.85 + (x - 17.85) * (arc_w / 1.30)
                elif 25.85 - 1e-7 <= x < 27.15:
                    x = 27.15 - (27.15 - x) * (arc_w / 1.30)

        # 4. Splayed dual-leg TV stand slant inside isolated top-lid tile [32.30, 40.50] x [13.30, 16.30]
        if top and 32.30 < x < 40.50 and 13.30 < y < 16.30:
            sy_t = (y - 13.30) / 2.00 if y <= 15.30 else (16.30 - y) / 1.00
            if x <= 34.20:
                dx_t = -1.10 * (x - 32.30) / (34.20 - 32.30)
            elif x <= 35.25:
                dx_t = -1.10
            elif x <= 36.40:
                dx_t = -1.10 * (36.40 - x) / (36.40 - 35.25)
            elif x <= 37.55:
                dx_t = 1.10 * (x - 36.40) / (37.55 - 36.40)
            elif x <= 38.60:
                dx_t = 1.10
            else:
                dx_t = 1.10 * (40.50 - x) / (40.50 - 38.60)
            x += sy_t * dx_t

        # 5. Clip each 2.20 mm exterior corner by radial mapping with smooth tangent to the sides
        a = cx0 if x < cx0 else cx1 if x > cx1 else x
        b = cy0 if y < cy0 else cy1 if y > cy1 else y
        dx, dy = x - a, y - b
        if dx and dy:
            t = max(abs(dx), abs(dy)) / math.hypot(dx, dy)
            x, y = a + t * dx, b + t * dy

        # Top flips around X when assembled. Bottom faces the print bed.
        p = tuple(round(n, 6) for n in (x - X0, y - Y0 if top else Y1 - y, z))
        lookup[v] = len(verts)
        verts.append(p)
        return len(verts) - 1

    for q in sorted(solids):
        for d in range(3):
            for step in (-1, 1):
                s = list(q)
                s[d] += step
                if tuple(s) in solids:
                    continue
                face = []
                for u, v in [(0, 0), (1, 0), (1, 1), (0, 1)]:
                    t = list(q)
                    t[d] += int(step > 0)
                    t[(d + 1) % 3] += u
                    t[(d + 2) % 3] += v
                    face.append(vertex(tuple(t)))
                if (step < 0) == top:
                    face.reverse()
                a, b, c, f = face
                tri.extend([(a, b, c), (a, c, f)])
    return verts, tri


def normal(a, b, c):
    x, y, z = [v - u for u, v in zip(a, b)]
    i, j, k = [v - u for u, v in zip(a, c)]
    return (y * k - j * z, z * i - k * x, x * j - i * y)


def export(filename, m):
    verts, tri = m
    edges = collections.Counter()
    vol = 0
    with open(filename + '.stl', 'wb') as out:
        out.write(bytes(80) + struct.pack('<I', len(tri)))
        for i, j, k in tri:
            a, b, c = verts[i], verts[j], verts[k]
            n = normal(a, b, c)
            s = math.hypot(*n)
            assert s > 1e-10
            out.write(struct.pack('<12fH', *[u / s for u in n], *a, *b, *c, 0))
            edges.update([(i, j), (j, k), (k, i)])
            vol += sum(x * y for x, y in zip(n, a)) / 6
    assert all(n == 1 and edges[j, i] == 1 for (i, j), n in edges.items()) and vol > 0
    print(filename, len(tri), 'faces', round(vol / 1000, 2), 'cm3, manifold')


def plate(path, objects):
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources>',
    ]
    items = []
    for n, (name, (v, f)) in enumerate(objects, 1):
        lines.append(f'<object id="{n}" type="model" name="{name}"><mesh><vertices>')
        lines.extend(f'<vertex x="{x}" y="{y}" z="{z}"/>' for x, y, z in v)
        lines.append('</vertices><triangles>')
        lines.extend(f'<triangle v1="{x}" v2="{y}" v3="{z}"/>' for x, y, z in f)
        lines.append('</triangles></mesh></object>')
        items.append(f'<item objectid="{n}" transform="1 0 0 0 1 0 0 0 1 {68 + (n - 1) * 55} 100 0"/>')
    lines += ['</resources><build>', *items, '</build></model>']
    with zipfile.ZipFile(path + '.3mf', 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr(
            '[Content_Types].xml',
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>',
        )
        z.writestr(
            '_rels/.rels',
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>',
        )
        z.writestr('3D/3dmodel.model', ''.join(lines))


if __name__ == '__main__':
    base = model(False)
    lid = model(True)
    service = model(True, True)
    for name, m in [('Base', base), ('Lid', lid), ('Service', service)]:
        export(name, m)
    for name, m in [('Closed', lid), ('Window', service)]:
        plate('A5-' + name, [('Base', base), (name, m)])
