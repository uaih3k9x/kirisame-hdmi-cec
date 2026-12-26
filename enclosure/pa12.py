"""PA12 powder-bed version. Run python3 pa12.py from the enclosure directory."""
import math
from pathlib import Path

from enclosure import SCREWS, export, mesh, plate

X0, X1, Y0, Y1 = -1.80, 45.80, -3.15, 27.55
LID, BASE = 11.20, 12.00
RISE, LATERAL = 3.35, 0.65
FRONT, TV_END = 26.20, 24.25
BORE, CAP, HEX = 1.40, 2.35, 2.175
CAP_DEPTH = 6.55
NUT_DEPTH = 3.10
BOARD_GAP = 2.20  # rigid travel stops at screw holes
PCB = 1.60
PRELOAD = 0.70  # free tip travel when the board is seated
ARM_TOP, ARM_THICK = 10.35, 1.30
ROOT, FILLET = 21.20, 1.50
ARM_EDGE, ARM_WIDTH = 0.35, 2.40
STOP_TRAVEL = 1.45  # unloaded clearance under the tip
TIP_X, TIP_RADIUS = 8.20, 0.70
HDMI = (3.85, 20.15)
USB = (17.40, 27.60)


def model(top, window=False):
    h = LID if top else BASE
    floor = h - 9.30
    roof = h + RISE
    # Match the opposite wall height exactly. Keep clearance in XY only.
    step = round(h - RISE, 6)
    boxes = []

    def box(x, X, y, Y, z, Z, add=False):
        assert x < X and y < Y and z < Z
        boxes.append((add, x, X, y, Y, z, Z))

    box(X0, X1, Y0, Y1, 0, h, True)
    box(-0.45, 44.45, -0.45, 24.45, floor, h)
    for sx, sy in SCREWS:
        end = int(sx > 22)
        depth = CAP_DEPTH if top else NUT_DEPTH
        seat = 7.85 if top else (8.60, 4.35)[end]
        assert seat - depth >= 1.19
        x, X = (-0.45, 6.65) if not end else (37.35, 44.45)
        y, Y = (-0.45, 5.65) if sy < 12 else (18.35, 24.45)
        if top and not end:
            # The HOST shell occupies the space below the shallow shoulder.
            # Continue a C-shaped seat around the head, open toward HDMI.
            shoulder = round(h - 7.65, 6)
            box(x, X, y, Y, floor, shoulder, True)
            inner = sy + 1.20 if sy < 12 else sy - 1.20
            box(x, X, y if sy < 12 else inner, inner if sy < 12 else Y,
                shoulder, seat, True)
        else:
            box(x, X, y, Y, floor, seat, True)
        # Half-round channels near the board leave room for solder tabs.
        box(x, X, y if sy < 12 else sy, sy if sy < 12 else Y,
            seat, h - BOARD_GAP / 2, True)
        r = CAP if top else HEX
        box(sx - r, sx + r, sy - r, sy + r, 0, depth)
        box(sx - BORE, sx + BORE, sy - BORE, sy + BORE, depth, h)

    # Opposing lands keep the loaded PCB centred on the split plane.
    # Two pairs of cantilevers share central piers on the bottom shell.
    tip_z = BASE - PCB / 2 + PRELOAD
    underside = ARM_TOP - ARM_THICK
    stop_z = underside - STOP_TRAVEL
    assert stop_z > floor and STOP_TRAVEL > PRELOAD + 0.60
    for y in (ARM_EDGE, 24 - ARM_EDGE - ARM_WIDTH):
        Y = y + ARM_WIDTH
        if top:
            for x in (TIP_X, 44 - TIP_X):
                box(x - 1.1, x + 1.1, y, Y, floor, h - PCB / 2, True)
        else:
            box(ROOT, 44 - ROOT, y, Y, floor, underside, True)
            box(TIP_X - TIP_RADIUS, 44 - TIP_X + TIP_RADIUS,
                y, Y, underside, ARM_TOP, True)
            for x in (TIP_X, 44 - TIP_X):
                # Independent stops extend inward from the tip, leaving
                # both long sides open for powder removal.
                start = x - TIP_RADIUS if x < 22 else x + TIP_RADIUS - 1.60
                box(start, start + 1.60, y, Y, floor, stop_z, True)
                box(x - TIP_RADIUS, x + TIP_RADIUS, y, Y, ARM_TOP, tip_z, True)

    # Raised full edges and matching rebates. The front and TV walls
    # exchange sides at the corner without crossing each other.
    wall = (44.45, X1) if top else (X0, -0.45)
    box(*wall, Y0, TV_END if top else Y1, h, roof, True)
    box(*wall, *HDMI, h + 0.35, roof)
    if top:
        box(X0, -0.45 + LATERAL, Y0, Y1, step, h)
        box(X0, 0.50, *HDMI, h - 7.65, h)
        box(X0, X1, FRONT - LATERAL, Y1, step, h)
        box(12.85, 32.15, 24.45, FRONT, 5.25, h)
        box(*USB, FRONT, Y1, 5.25, h)
    else:
        box(44.45 - LATERAL, X1, Y0, TV_END + LATERAL, step, h)
        box(43.50, X1, *HDMI, h - 7.65, h)
        box(X0, X1, FRONT, Y1, h, roof, True)
        box(*USB, FRONT, Y1, h + 1.40, roof)

    if top:
        if window:
            box(14.90, 30.10, 4.50, 19.15, 0, floor)
        # Recessed laptop and TV. Leave 1.4 mm behind the marks.
        box(4.50, 10.70, 8.20, 12.90, 0, 0.50)
        box(5.60, 9.60, 9.30, 11.80, 0, 0.50, True)
        box(3.30, 11.90, 14.00, 15.20, 0, 0.50)
        box(32.30, 40.50, 8.20, 13.30, 0, 0.50)
        box(33.40, 39.40, 9.30, 12.20, 0, 0.50, True)
        box(34.20, 35.25, 13.30, 15.30, 0, 0.50)
        box(37.55, 38.60, 13.30, 15.30, 0, 0.50)

    radius = 1.50 if top else 1.20

    def refine(axes):
        if not top:
            for i in range(13):
                angle = i * math.pi / 24
                for x in (ROOT - FILLET * (1 - math.cos(angle)),
                          TIP_X - TIP_RADIUS * math.cos(angle),
                          TIP_X + TIP_RADIUS * math.cos(angle)):
                    axes[0].update((x, 44 - x))
        axes[0].update([12.85, 14.85, 30.15, 32.15, -0.45, -0.45 + LATERAL, 44.45 - LATERAL, 44.45])
        axes[1].update([5.35, 18.65, TV_END, TV_END + LATERAL, FRONT - LATERAL, FRONT])
        for i in range(13):
            inset = radius * (1 - math.cos(i * math.pi / 24))
            axes[0].update([USB[0] + inset, USB[1] - inset])

    def profile(x, y, z):
        if not top and ARM_EDGE <= round(min(y, 24 - y), 6) <= ARM_EDGE + ARM_WIDTH:
            u = min(x, 44 - x)
            # Round the root beneath each arm and crown the contact tip.
            if floor < z < round(underside, 6) and u >= ROOT - 1e-7:
                # Compress intermediate grid layers too, so the pier sides
                # stay ordered when the fillet lowers the root by FILLET.
                z -= FILLET * (z - floor) / (underside - floor)
            elif z == round(underside, 6) and ROOT - FILLET <= u <= ROOT + 1e-7:
                z -= FILLET - math.sqrt(max(0, FILLET**2 - (u - ROOT + FILLET)**2))
            if z == round(tip_z, 6) and abs(u - TIP_X) <= TIP_RADIUS + 1e-7:
                z -= TIP_RADIUS - math.sqrt(max(0, TIP_RADIUS**2 - (u - TIP_X)**2))
        if wall[0] <= x <= wall[1] and HDMI[0] <= y <= HDMI[1]:
            if h + 0.35 <= z < roof:
                z += max(0, abs(y - 12) - 6.65) * (roof - z) / (RISE - 0.35)
        if y >= FRONT and USB[0] <= x <= USB[1]:
            start, stop = (5.25, step) if top else (h + 1.40, roof)
            if start <= z < stop:
                d = max(0, abs(x - 22.50) - (5.10 - radius))
                arc = radius - math.sqrt(max(0, radius**2 - d**2))
                z += arc * (stop - z) / (stop - start)
        return z

    verts, faces = mesh(boxes, top, refine, profile, (X0, X1, Y0, Y1),
                        (BORE, CAP, HEX, 2.60, 2.45), corner=1.60)

    # Bring the USB-C landing forward toward the board by 0.55 mm,
    # keeping its wall thickness and the front corner bearing lands.
    def recess(x, y, z):
        board_x = x + X0
        board_y = y + Y0 if top else Y1 - y
        ramp = max(0, min(1, (board_x - 12.85) / 2, (32.15 - board_x) / 2))
        shift = 0.55 * ramp * max(0, min(1, (board_y - 24.45) / (FRONT - 24.45)))
        return x, round(y - shift if top else y + shift, 6), z

    return [recess(*v) for v in verts], faces


def generate(out, *, extras=False):
    out.mkdir(parents=True, exist_ok=True)
    base = ('Base', model(False))
    closed = ('Closed', model(True))
    export(str(out / 'Base'), base[1])
    export(str(out / 'Lid'), closed[1])
    if not extras:
        return
    window = ('Window', model(True, True))
    export(str(out / 'Service'), window[1])
    parts = out / 'parts'
    parts.mkdir(exist_ok=True)
    plate(str(parts / 'Base'), [base])
    for lid in (closed, window):
        plate(str(out / ('A5-PA12-' + lid[0])), [base, lid])
        plate(str(parts / ('Lid-' + lid[0])), [lid])


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--all', action='store_true', help='Generate all variants under generated/pa12')
    args = parser.parse_args()
    root = Path(__file__).parent
    generate(root / 'generated' / 'pa12' if args.all else root, extras=args.all)
