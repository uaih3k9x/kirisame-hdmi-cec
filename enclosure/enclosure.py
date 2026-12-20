"""Kirisame CEC A5. All dimensions mm. XY from board's upper left in top view.
Local Z runs from the exterior print bed toward the seam in both parts."""
import math, struct, collections, zipfile
from itertools import product
from pathlib import Path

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
R_TILE = 2.50    # isolated deformation boundary around each screw


HEAD_DEPTH = 5.80
NUT_DEPTH = 3.00
NUT_SEAT = 0.80
BRIDGE = 0.20
# Length measured from the bearing face under the cap head.
TIP = 16.0 - (2 * H - HEAD_DEPTH - NUT_DEPTH) - 1.60
assert 0.6 < TIP < NUT_DEPTH - 1.60
assert NUT_DEPTH + NUT_SEAT < 3.85  # below HDMI clearance


def model(top, window=False, *, sample=False):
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

    # Close all four sides of each nut well and leave a continuous seat
    # above it. Stay below the connector envelope on the TV side.
    for sx, sy in SCREWS:
        if not top:
            box(sx - 3.10, sx + 3.10, sy - 2.90, sy + 2.90,
                1.60, NUT_DEPTH + NUT_SEAT)
        else:
            # Extend the head support along X, clear of the HDMI body.
            y, Y = (-0.20, 3.95) if sy < 12 else (20.05, 24.20)
            box(sx - 3.10, sx + 3.10, y, Y, 1.60, HEAD_DEPTH + 1.00)

    # Raise whole edges, including the rounded ends. HOST and USB-C
    # share one continuous L on the base. TV rises from the lid, so
    # return to the main seam briefly inside the TV/USB-C corner.
    rise = 3.20
    # Clearance is lateral only. The wall ends bear on the rebate floors.
    lateral = 0.15
    step = round(H - rise, 6)
    front = 25.65
    tv_end = front - 0.40
    hdmi_wall = (44.25, X1) if top else (X0, -0.25)
    box(*hdmi_wall, Y0, tv_end if top else Y1, H, H + rise)
    box(*hdmi_wall, 4.20, 19.80, H + 0.70, H + rise, False)
    if top:
        box(X0, -0.25 + lateral, Y0, Y1, step, H, False)
        box(X0, 0.50, 4.20, 19.80, 3.85, H, False)
        box(X0, X1, front - lateral, Y1, step, H, False)
        box(13.25, 31.75, 24.00, 25.55, 5.60, H, False)
        box(17.75, 27.25, 25.55, Y1, 5.60, H, False)
    else:
        box(44.25 - lateral, X1, Y0, tv_end + lateral, step, H, False)
        box(43.50, X1, 4.20, 19.80, 3.85, H, False)
        box(X0, X1, front, Y1, H, H + rise)
        box(17.75, 27.25, front, Y1, H + 1.75, H + rise, False)

    # Bridge the wide pocket in one direction before starting the round bore.
    depth = HEAD_DEPTH if top else NUT_DEPTH
    r_outer = R_CBORE if top else R_HEX
    for sx, sy in SCREWS:
        box(sx - r_outer, sx + r_outer, sy - r_outer, sy + r_outer, 0, depth, False)
        box(sx - r_outer, sx + r_outer, sy - R_BORE, sy + R_BORE, depth, depth + BRIDGE, False)
        box(sx - R_BORE, sx + R_BORE, sy - R_BORE, sy + R_BORE, depth + BRIDGE, H, False)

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

    # Crop the HOST corner for a quick fit test using the same geometry.
    if sample:
        box(7.50, X1, Y0, Y1, 0, H + rise, False)
        box(X0, X1, 7.00, Y1, 0, H + rise, False)

    def refine(axes):
        # Sample both sides of the rounded joints on the same grid.
        axes[0].update([-0.25, -0.10, 44.10, 44.25])
        axes[1].update([5.70, 18.30, tv_end, tv_end + lateral, front - lateral, 25.55, front])
        usb_radius = 1.50 if top else 1.20
        for i in range(13):
            inset = usb_radius * (1 - math.cos(i * math.pi / 24))
            axes[0].update([17.75 + inset, 27.25 - inset])

    def profile(x, y, z):
        usb_radius = 1.50 if top else 1.20
        # Raise the edges of the HDMI notch by 1.5 mm at 45 degrees.
        # Interpolate intermediate layers without moving the split plane.
        if hdmi_wall[0] <= x <= hdmi_wall[1] and 4.20 <= y <= 19.80:
            if 11.90 <= z < 14.40:
                z += max(0, abs(y - 12) - 6.30) * (14.40 - z) / 2.50

        # Circular USB-C corners on both halves, clear of the XIAO step.
        if y >= 25.65 and 17.75 <= x <= 27.25:
            d = max(0, abs(x - 22.50) - (4.75 - usb_radius))
            arc = usb_radius - math.sqrt(max(0, usb_radius**2 - d**2))
            if top and 5.60 <= z < step:
                z += arc * (step - z) / (step - 5.60)
            elif not top and 12.95 <= z < 14.40:
                z += arc * (14.40 - z) / 1.45

        return z

    verts, tri = mesh(boxes, top, refine, profile, (X0, X1, Y0, Y1),
                      (R_BORE, R_CBORE, R_HEX, R_TILE, R_TILE))
    if sample and not top:
        verts = [(x, round(y - (Y1 - 7.00), 6), z) for x, y, z in verts]
    return verts, tri


def mesh(boxes, top, refine, profile, bounds, radii, corner=R_CORNER):
    """Triangulate an ordered box CSG, then shape the fasteners and ports."""
    X0, X1, Y0, Y1 = bounds
    R_BORE, R_CBORE, R_HEX, tile_x, tile_y = radii
    r_outer = R_CBORE if top else R_HEX
    axes = [set() for _ in range(3)]
    for _, *p in boxes:
        for n in range(3):
            axes[n].update(p[2 * n:2 * n + 2])

    # Refine screw tiles (including exact ±R/√3 vertices for sharp regular hexagon corners)
    s3 = math.sqrt(3.0)
    for a, b in SCREWS:
        axes[0].update([round(a - tile_x, 6), round(a + tile_x, 6)])
        axes[1].update([round(b - tile_y, 6), round(b + tile_y, 6)])
        for r in (R_BORE, r_outer):
            for i in range(-6, 7):
                axes[0].add(round(a + r * i / 6, 6))
                axes[1].add(round(b + r * i / 6, 6))
        if not top:
            for sgn in (-1, 1):
                axes[0].add(round(a + sgn * R_HEX / s3, 6))

    # Refine rounded exterior corners
    cx0, cx1 = X0 + corner, X1 - corner
    cy0, cy1 = Y0 + corner, Y1 - corner
    for a, b in product((cx0, cx1), (cy0, cy1)):
        for i in range(-8, 9):
            axes[0].add(round(a + corner * i / 8, 6))
            axes[1].add(round(b + corner * i / 8, 6))

    refine(axes)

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
            if u > 1e-9 and abs(dx) < tile_x - 1e-7 and abs(dy) < tile_y - 1e-7:
                # Stop exactly at the PCB pocket or rebate, even on a
                # rectangular tile with a wider hexagon along X.
                limit = u / max(abs(dx) / tile_x, abs(dy) / tile_y)
                hyp = math.hypot(dx, dy)
                ca, sa = dx / hyp, dy / hyp
                rho1 = R_BORE
                if top:
                    rho2 = R_CBORE
                else:
                    h_norm = max(abs(sa), 0.5 * (s3 * abs(ca) + abs(sa)))
                    rho2 = R_HEX / h_norm
                rho3 = limit * hyp / u
                if u <= R_BORE + 1e-7:
                    rho = (u / R_BORE) * rho1
                elif u <= r_outer + 1e-7:
                    t = (u - R_BORE) / (r_outer - R_BORE)
                    rho = rho1 + t * (rho2 - rho1)
                else:
                    t = (u - r_outer) / (limit - r_outer)
                    rho = rho2 + t * (rho3 - rho2)
                x, y = a + rho * ca, b + rho * sa
                break

        z = profile(x, y, z)

        # 2. Splayed dual-leg TV stand slant inside isolated top-lid tile [32.30, 40.50] x [13.30, 16.30]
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

        # 3. Clip each exterior corner by radial mapping with smooth tangent to the sides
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


def plate(path, objects, spacing=55):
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
        items.append(f'<item objectid="{n}" transform="1 0 0 0 1 0 0 0 1 {68 + (n - 1) * spacing} 100 0"/>')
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


def generate(out):
    out.mkdir(parents=True, exist_ok=True)
    base = model(False)
    lid = model(True)
    service = model(True, True)
    for name, m in [('Base', base), ('Lid', lid), ('Service', service)]:
        export(str(out / name), m)
    for name, m in [('Closed', lid), ('Window', service)]:
        plate(str(out / ('A5-' + name)), [('Base', base), (name, m)])
    plate(str(out / 'A5-Fit'), [('Base corner', model(False, sample=True)),
                     ('Lid corner', model(True, sample=True))], spacing=15)


if __name__ == '__main__':
    generate(Path(__file__).parent / 'generated' / 'fdm')
