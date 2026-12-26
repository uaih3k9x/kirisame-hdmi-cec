"""Verify published STL files and sample mating surfaces on fresh meshes."""
from tempfile import TemporaryDirectory

import enclosure
import pa12
from collections import Counter
from math import ceil, floor
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

ROOT = Path(__file__).parent
SCALE = 10  # samples per mm


def surfaces(mesh, flip_y):
    """Rasterize the highest surface facing the joint, ignoring vertical faces."""
    vertices = []
    for v in mesh.find('{*}vertices'):
        x, y, z = (float(v.get(axis)) for axis in 'xyz')
        vertices.append((x * SCALE, (flip_y - y if flip_y else y) * SCALE, z))
    heights = {}
    edges = Counter()
    for t in mesh.find('{*}triangles'):
        i, j, k = (int(t.get(key)) for key in ('v1', 'v2', 'v3'))
        edges.update(((i, j), (j, k), (k, i)))
        (a, b, c), (d, e, f), (g, h, l) = vertices[i], vertices[j], vertices[k]
        det = (d-a)*(h-b) - (e-b)*(g-a)
        if abs(det) < 1e-10:
            continue
        for x in range(ceil(min(a,d,g)), floor(max(a,d,g))+1):
            for y in range(ceil(min(b,e,h)), floor(max(b,e,h))+1):
                u = ((x-a)*(h-b) - (y-b)*(g-a)) / det
                v = ((d-a)*(y-b) - (e-b)*(x-a)) / det
                if min(u, v, 1-u-v) >= -1e-8:
                    heights[x,y] = max(heights.get((x,y), 0), c + u*(f-c) + v*(l-c))
    assert all(n == 1 and edges[j,i] == 1 for (i,j), n in edges.items())
    return heights


def check_arm_sections(mesh):
    # The highest-surface raster cannot see the stops underneath the arms.
    # Inspect both faces of every air gap on the exported mesh instead.
    points = {(round(float(v.get('x')) - 1.8, 5),
               round(27.55 - float(v.get('y')), 5),
               round(float(v.get('z')), 5)) for v in mesh.find('{*}vertices')}
    for y in (0.35, 2.75, 21.25, 23.65):
        for mirror in (False, True):
            def levels(x):
                u = round(44 - x if mirror else x, 5)
                return sorted(z for a, b, z in points if a == u and b == y)
            for x in (7.5, 8.2, 9.1):
                heights = levels(x)
                assert 7.6 in heights and 9.05 in heights, (x, y, heights)
                assert not any(7.6 < z < 9.05 for z in heights)
            assert 7.55 in levels(21.2) and 9.05 in levels(19.7)
            assert 11.9 in levels(8.2) and 10.35 in levels(9.1)


def check_pa12_seats(mesh, lid):
    # Reverse Z to measure the first surface reached from the exterior.
    for vertex in mesh.find('{*}vertices'):
        vertex.set('z', str(20 - float(vertex.get('z'))))
    outside = surfaces(mesh, 0)
    for x in (4.60, 43.00):
        for y in (5.15, 25.15) if lid else (5.55, 25.55):
            # Sample under the head on both sides and away from HDMI.
            for dx, dy in ((-1.6, 0), (1.6, 0), (0, -1.6 if y < 15 else 1.6)):
                point = round((x + dx) * SCALE), round((y + dy) * SCALE)
                depth = round(20 - outside[point], 5)
                assert depth == (6.55 if lid else 3.10), (point, depth)


def check(path, width, depth, height, hdmi, usb):
    with ZipFile(path) as archive:
        base, lid = ElementTree.fromstring(archive.read('3D/3dmodel.model')).findall('.//{*}mesh')
    bottom = surfaces(base, 0)
    top = surfaces(lid, depth)
    gaps = {p: round(height - bottom[p] - top[p], 5) for p in bottom.keys() & top.keys()}
    assert min(gaps.values()) >= 0, (path, min(gaps, key=gaps.get), min(gaps.values()))

    def expect(x, y, gap=0):
        actual = gaps[round(x*SCALE), round(y*SCALE)]
        assert actual == gap, (path, x, y, actual, gap)

    for x in (0.5, width - 0.5):
        for y in (5, 6, 24, 25):
            expect(x, y)
        expect(x, 15, hdmi)
    for x in (5, 10, 15, 32, 37, 42):
        expect(x, 1)
        expect(x, depth - 0.5)
    expect(24, 1, usb)
    if path.name.startswith('A5-PA12-'):
        # Sample in the assembled frame (base Y runs opposite to board Y).
        # Only the four flexible tips may enter the nominal PCB envelope.
        for (i, j), z in bottom.items():
            x, y = i/SCALE - 1.8, 27.55 - j/SCALE
            if 0 <= x <= 44 and 0 <= y <= 24:
                assert top.get((i, j), 0) <= 10.4 + 1e-6, (x, y)
                if z > 11.2 + 1e-6:
                    assert abs(min(x, 44-x) - 8.2) <= 0.701, (x, y)
                    assert 0.349 <= min(y, 24-y) <= 2.751, (x, y)
                    assert z <= 11.9 + 1e-6
        for x in (10, 37.6):
            for y in (5.1, 26):
                expect(x, y, 0.90)  # 1.60 mm PCB deflects tip by 0.70 mm
                assert abs(top[round(x*SCALE), round(y*SCALE)] - 10.4) < 1e-6
        check_arm_sections(base)
        check_pa12_seats(base, False)
        check_pa12_seats(lid, True)
        # HOST opening must extend through the post area, not just the wall.
        for x in (2, 4.6, 7):
            for y in (7.6, 23.8):
                assert top.get((round(x*SCALE), round(y*SCALE)), 0) <= 3.55 + 1e-6
    print(path.name, len(gaps), 'samples OK')


if __name__ == '__main__':
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        pa12.generate(work / 'pa12', extras=True)
        for name in ('Base.stl', 'Lid.stl'):
            assert (ROOT / name).read_bytes() == (work / 'pa12' / name).read_bytes(), name
        enclosure.generate(work / 'fdm')
        for variant in ('Closed', 'Window'):
            check(work / 'fdm' / f'A5-{variant}.3mf', 46.5, 29.6, 22.4, 6.65, 3.85)
            check(work / 'pa12' / f'A5-PA12-{variant}.3mf', 47.6, 30.7, 23.2, 7.30, 4.55)
