"""Upright filament scale enclosure (parametric CadQuery model).

The spool stands upright on two rollers. An upright cheek (the "bookend") carries the
PN532 reader facing the spool's side, where Bambu Lab keeps its tags. Rollers, platform
and bookend are all weighed together on one bar load cell, so the spool may lean on the
bookend without disturbing the reading.

Axes: X is the spool axis, -Y is the front (display), Z is up, origin on the desk under
the centre of the load cell. All dimensions are millimetres.

    python scale.py            # writes STL and STEP files to ./out
    python render.py           # writes PNG renders to ./renders

Every number that depends on a bought part is a parameter in `Params`. Measure your own
parts before printing: see README.md for the list.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import cadquery as cq


@dataclass
class Params:
    # --- spool and reader -------------------------------------------------
    spool_d: float = 200.0          # flange diameter the geometry is tuned for
    spool_w: float = 67.0           # only used for the ghost spool in renders
    tag_radius: float = 56.5        # hub axis to tag centre: 87 mm core / 2 + 13 mm, as measured
    reader_w: float = 43.5          # PN532 board (Elechouse style 42.7 x 40.4) + slack
    reader_h: float = 41.5
    reader_window: float = 1.2      # plastic between antenna and spool side

    # --- body -------------------------------------------------------------
    body_w: float = 132.0           # X
    tub_front: float = -75.0        # Y of the weighed platform's front edge
    tub_back: float = 75.0
    corner_r: float = 12.0
    wall: float = 3.0
    floor: float = 3.0
    tub_h: float = 34.0             # top of the base walls; leaves room for jumper wires
    gap: float = 2.0                # shadow gap between base and platform
    plate_t: float = 4.0

    # --- console (display) ------------------------------------------------
    console_front: float = -127.0
    console_lip: float = 8.0        # height of the front edge
    console_top_y: float = -79.5
    console_h: float = 54.0
    display: str = "cyd28"          # "cyd28" or "oled13"
    fascia_w: float = 104.0
    fascia_l: float = 56.0
    fascia_t: float = 2.4

    # --- boards inside the base (length along Y, width along X) ---------
    esp_l: float = 21.0             # Seeed XIAO ESP32-C6 (21 x 17.8 mm)
    esp_w: float = 17.8
    esp_lift: float = 6.0           # board sits pins-up, components towards the floor
    esp_x: float = 36.0             # also the centre of the USB slot
    amp_l: float = 34.0             # HX711 board: MEASURE yours
    amp_w: float = 21.0
    amp_lift: float = 3.0
    amp_x: float = -32.0
    amp_y: float = 30.0
    pcb_t: float = 1.6

    # --- load cell (5 kg bar, 80 x 12.7 x 12.7) ---------------------------
    cell_l: float = 80.0
    cell_w: float = 12.7
    cell_h: float = 12.7
    cell_hole_end: float = 5.0      # first hole from each end
    cell_hole_pitch: float = 15.0
    cell_fixed_bolt: float = 5.0    # M5 into the base end
    cell_live_bolt: float = 4.0     # M4 into the platform end
    pedestal_h: float = 6.0         # solid spacer under the fixed end

    # --- rollers ----------------------------------------------------------
    roller_d: float = 28.0
    roller_y: float = 45.0          # +/- from centre
    roller_clear: float = 2.0       # roller to platform
    stub_d: float = 8.0             # axle pins, to suit the bearing bore
    stub_l: float = 5.5             # pin depth in the bookend
    bearing_od: float = 22.0        # 608 bearing: 8 x 22 x 7
    bearing_w: float = 7.0
    roller_gap: float = 1.0         # roller end to its supports
    lug_t: float = 6.0

    # --- bookend ----------------------------------------------------------
    cheek_t: float = 10.0
    cheek_foot: float = 60.0        # half width at the platform
    cheek_head_r: float = 38.0
    cover_r: float = 33.0           # round reader cover

    # ---- derived ----------------------------------------------------------
    @property
    def plate_z0(self) -> float:
        return self.tub_h + self.gap

    @property
    def plate_z1(self) -> float:
        return self.plate_z0 + self.plate_t

    @property
    def roller_z(self) -> float:
        return self.plate_z1 + self.roller_clear + self.roller_d / 2

    @property
    def hub_z(self) -> float:
        r = self.spool_d / 2 + self.roller_d / 2
        return self.roller_z + math.sqrt(r * r - self.roller_y ** 2)

    @property
    def reader_z(self) -> float:
        return self.hub_z - self.tag_radius

    @property
    def cheek_x0(self) -> float:        # outer face
        return -self.body_w / 2

    @property
    def cheek_x1(self) -> float:        # face the spool leans on
        return self.cheek_x0 + self.cheek_t

    @property
    def lug_x0(self) -> float:
        return self.body_w / 2 - 10.0 - self.lug_t

    @property
    def cell_z0(self) -> float:
        return self.floor + self.pedestal_h

    @property
    def cell_z1(self) -> float:
        return self.cell_z0 + self.cell_h

    @property
    def slope(self):
        """Console face: start point, unit direction, outward normal, length, angle."""
        a = (self.console_front, self.console_lip)
        b = (self.console_top_y, self.console_h)
        length = math.dist(a, b)
        d = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        n = (-d[1], d[0])
        return a, d, n, length, math.degrees(math.atan2(d[1], d[0]))


# ---------------------------------------------------------------------------
# helpers


def _footprint(p: Params, inset: float, height: float, z0: float = 0.0) -> cq.Workplane:
    """Rounded-rectangle prism covering console and tub, optionally inset."""
    length = p.tub_back - p.console_front - 2 * inset
    yc = (p.tub_back + p.console_front) / 2
    return (
        cq.Workplane("XY")
        .workplane(offset=z0)
        .center(0, yc)
        .rect(p.body_w - 2 * inset, length)
        .extrude(height)
        .edges("|Z")
        .fillet(max(p.corner_r - inset, 1.0))
    )


def _yz_prism(points, width: float) -> cq.Workplane:
    """Extrude a (y, z) polygon symmetrically along X."""
    return cq.Workplane("YZ").polyline(points).close().extrude(width / 2, both=True)


def _on_slope(p: Params, solid: cq.Workplane, along: float, depth: float) -> cq.Workplane:
    """Place a solid modelled flat (X width, Y along slope, Z outward) on the console face.

    `along` is the distance up the slope of the solid's origin; `depth` moves it along
    the outward normal (negative is into the console).
    """
    a, d, n, _, angle = p.slope
    y = a[0] + d[0] * along + n[0] * depth
    z = a[1] + d[1] * along + n[1] * depth
    return solid.rotate((0, 0, 0), (1, 0, 0), angle).translate((0, y, z))


def _cbore_z(x, y, z_head, d, head_d, head_h, length, up: bool) -> cq.Workplane:
    """Vertical counterbored clearance hole; the head sits at z_head."""
    sign = 1 if up else -1
    shank = cq.Workplane("XY").workplane(offset=z_head).center(x, y).circle(d / 2 + 0.25).extrude(sign * length)
    head = cq.Workplane("XY").workplane(offset=z_head).center(x, y).circle(head_d / 2).extrude(sign * head_h)
    return shank.union(head)


def _cell_holes(p: Params):
    """Y positions of the fixed (back) and live (front) bolt pairs."""
    e, s, half = p.cell_hole_end, p.cell_hole_pitch, p.cell_l / 2
    fixed = [half - e, half - e - s]
    live = [-half + e, -half + e + s]
    return fixed, live


# ---------------------------------------------------------------------------
# parts


def base(p: Params) -> cq.Workplane:
    a, d, n, length, _ = p.slope
    outer_profile = [
        (p.console_front, 0),
        (p.console_front, p.console_lip),
        (p.console_top_y, p.console_h),
        (p.tub_front, p.console_h),
        (p.tub_front, p.tub_h),
        (p.tub_back, p.tub_h),
        (p.tub_back, 0),
    ]
    top = p.console_h + 5
    outer = _footprint(p, 0, top).intersect(_yz_prism(outer_profile, p.body_w + 2))

    # inner cavity: tub open at the top, console closed by its roof and back wall
    w = p.wall
    ai = (a[0] - n[0] * w, a[1] - n[1] * w)          # slope moved inward
    yi_front = p.console_front + w
    zi_front = ai[1] + (yi_front - ai[0]) * d[1] / d[0]
    zi_roof = p.console_h - w
    yi_roof = ai[0] + (zi_roof - ai[1]) * d[0] / d[1]
    yi_back = p.tub_front - w
    inner_profile = [
        (yi_front, p.floor),
        (yi_front, zi_front),
        (yi_roof, zi_roof),
        (yi_back, zi_roof),
        (yi_back, p.tub_h),
        (p.tub_front, p.tub_h),
        (p.tub_front, top),
        (p.tub_back - w, top),
        (p.tub_back - w, p.floor),
    ]
    inner = _footprint(p, w, top).intersect(_yz_prism(inner_profile, p.body_w))
    body = outer.cut(inner)

    # fascia opening with a rebate the fascia plate drops into, on a thickened ledge
    mid = length / 2
    frame = cq.Workplane("XY").box(p.fascia_w + 6, p.fascia_l + 6, 4.0)
    body = body.union(_on_slope(p, frame, mid, -p.wall - 1.5).intersect(outer))
    rebate = cq.Workplane("XY").box(p.fascia_w + 0.4, p.fascia_l + 0.4, p.fascia_t * 2)
    body = body.cut(_on_slope(p, rebate, mid, 0))
    opening = cq.Workplane("XY").box(p.fascia_w - 6, p.fascia_l - 6, 20)
    body = body.cut(_on_slope(p, opening, mid, 0))
    for sx in (-1, 1):  # one M3 self-tapping screw each side of the display
        x = sx * (p.fascia_w / 2 - 4.5)
        boss = cq.Workplane("XY").center(x, 0).circle(3.5).extrude(-6.0)
        pilot = cq.Workplane("XY").center(x, 0).circle(1.25).extrude(-8.0)
        body = body.union(_on_slope(p, boss, mid, -p.fascia_t)).cut(_on_slope(p, pilot, mid, 0.5))

    # recesses for four stick-on feet
    for x in (-p.body_w / 2 + 16, p.body_w / 2 - 16):
        for y in (p.console_front + 16, p.tub_back - 16):
            body = body.cut(cq.Workplane("XY").center(x, y).circle(5.2).extrude(1.2))

    # solid pedestal under the fixed end of the load cell, bolted from below
    fixed, _ = _cell_holes(p)
    ped_y0, ped_y1 = min(fixed) - 8, p.cell_l / 2 + 1
    pedestal = (
        cq.Workplane("XY")
        .workplane(offset=p.floor - 0.01)
        .center(0, (ped_y0 + ped_y1) / 2)
        .rect(p.cell_w + 6, ped_y1 - ped_y0)
        .extrude(p.pedestal_h + 0.01)
    )
    body = body.union(pedestal)
    for y in fixed:
        body = body.cut(_cbore_z(0, y, 0, p.cell_fixed_bolt, 9.5, p.floor + p.pedestal_h - 4, 30, up=True))

    # board cradles: the ESP32's USB socket faces the slot in the back wall
    esp_y = p.tub_back - p.wall - 1.0 - p.esp_l / 2
    body = _cradle(p, body, p.esp_x, esp_y, p.esp_l, p.esp_w, p.esp_lift)
    body = _cradle(p, body, p.amp_x, p.amp_y, p.amp_l, p.amp_w, p.amp_lift)
    usb = cq.Workplane("XY").box(13, 10, 7.5).edges("|Y").fillet(3)
    body = body.cut(usb.translate((p.esp_x, p.tub_back, p.floor + p.esp_lift - 1.6)))
    return body


def _clip_post(p: Params, cx, cy, l, lift):
    return cx, cy - l / 2 - 5.0, p.floor + lift + p.pcb_t


def _cradle(p: Params, body, cx, cy, l, w, lift):
    """Four corner posts for a bare board. The +Y corners hook over the board; the -Y
    end is held by a screwed clip, so the board goes in at an angle and drops flat."""
    z_board = p.floor + lift
    top = z_board + p.pcb_t + 1.5
    for sx in (-1, 1):
        for sy in (-1, 1):
            post = (
                cq.Workplane("XY").workplane(offset=p.floor - 0.01)
                .center(cx + sx * (w / 2 + 0.5), cy + sy * (l / 2 + 0.5))
                .rect(5, 5).extrude(top - p.floor)
            )
            body = body.union(post)
    slack = 0.4
    seat = cq.Workplane("XY").box(w + slack, l + slack, p.pcb_t + 0.3).translate((cx, cy, z_board + (p.pcb_t + 0.3) / 2))
    body = body.cut(seat)
    # open the -Y corners upwards so the board can drop in
    drop = cq.Workplane("XY").box(w + slack, l / 2, 10).translate((cx, cy - l / 4, z_board + 5))
    body = body.cut(drop)
    px, py, pz = _clip_post(p, cx, cy, l, lift)
    post = cq.Workplane("XY").workplane(offset=p.floor - 0.01).center(px, py).circle(3.5).extrude(pz - p.floor)
    pilot = cq.Workplane("XY").workplane(offset=pz - 8).center(px, py).circle(1.25).extrude(9)
    return body.union(post).cut(pilot)


def board_clip(p: Params, which: str = "esp") -> cq.Workplane:
    """Small screwed tab that holds the free end of a board down (print two)."""
    if which == "esp":
        cx, cy, l, lift = p.esp_x, p.tub_back - p.wall - 1.0 - p.esp_l / 2, p.esp_l, p.esp_lift
    else:
        cx, cy, l, lift = p.amp_x, p.amp_y, p.amp_l, p.amp_lift
    px, py, pz = _clip_post(p, cx, cy, l, lift)
    tab = cq.Workplane("XY").box(8, 13, 2.0).edges("|Z").fillet(2).translate((px, py + 2.5, pz + 1.0))
    hole = cq.Workplane("XY").workplane(offset=pz - 1).center(px, py).circle(1.7).extrude(5)
    return tab.cut(hole)


def platform(p: Params) -> cq.Workplane:
    plate = _footprint(p, 0, p.plate_t, p.plate_z0).intersect(
        cq.Workplane("XY")
        .workplane(offset=p.plate_z0)
        .center(0, (p.tub_front + p.gap + p.tub_back) / 2)
        .rect(p.body_w + 2, p.tub_back - p.tub_front - p.gap)
        .extrude(p.plate_t)
    )
    try:
        plate = plate.faces(">Z").edges().fillet(1.2)
    except Exception:  # cosmetic only
        pass

    # dust lip hanging inside the base walls
    lip_w = p.body_w - 16
    lip_l = (p.tub_back - 8) - (p.tub_front + 5)
    lip_c = ((p.tub_back - 8) + (p.tub_front + 5)) / 2
    lip = (
        cq.Workplane("XY").workplane(offset=p.plate_z0 - 6).center(0, lip_c)
        .rect(lip_w, lip_l).extrude(6.01).edges("|Z").fillet(5)
        .cut(
            cq.Workplane("XY").workplane(offset=p.plate_z0 - 7).center(0, lip_c)
            .rect(lip_w - 4, lip_l - 4).extrude(8).edges("|Z").fillet(3)
        )
    )
    plate = plate.union(lip)

    # solid spacer down onto the live end of the load cell, bolted from above
    _, live = _cell_holes(p)
    y0, y1 = -p.cell_l / 2 - 1, max(live) + 8
    boss = (
        cq.Workplane("XY")
        .workplane(offset=p.cell_z1)
        .center(0, (y0 + y1) / 2)
        .rect(p.cell_w + 6, y1 - y0)
        .extrude(p.plate_z0 - p.cell_z1 + 0.01)
    )
    plate = plate.union(boss)
    for y in live:
        plate = plate.cut(_cbore_z(0, y, p.plate_z1, p.cell_live_bolt, 8.0, 2.6, 30, up=False))

    # right-hand roller lugs: closed eyes, the axle pins push in from outside
    for sy in (-1, 1):
        y = sy * p.roller_y
        lug = (
            cq.Workplane("YZ")
            .workplane(offset=p.lug_x0)
            .sketch()
            .segment((y - 11, p.plate_z1 - 0.01), (y + 11, p.plate_z1 - 0.01))
            .arc((y, p.roller_z), 8.5, 0, 360)
            .hull()
            .finalize()
            .extrude(p.lug_t)
        )
        eye = (
            cq.Workplane("YZ").workplane(offset=p.lug_x0 - 1).center(y, p.roller_z)
            .circle(p.stub_d / 2 + 0.15).extrude(p.lug_t + 2)
        )
        plate = plate.union(lug).cut(eye)

    # bookend fixing: two M3 screws up through the plate, and a wire hole
    for y in (-p.cheek_foot + 14, p.cheek_foot - 14):
        plate = plate.cut(_cbore_z(p.cheek_x0 + p.cheek_t / 2, y, p.plate_z0, 3.0, 6.0, 2.0, 30, up=True))
    wire = cq.Workplane("XY").box(3.5, 10, 30).translate((p.cheek_x0 + 5.25, 0, p.plate_z0))
    plate = plate.cut(wire)
    return plate


def bookend(p: Params) -> cq.Workplane:
    z0 = p.plate_z1
    body = (
        cq.Workplane("YZ")
        .workplane(offset=p.cheek_x0)
        .sketch()
        .segment((-p.cheek_foot, z0), (p.cheek_foot, z0))
        .arc((0, p.reader_z), p.cheek_head_r, 0, 360)
        .hull()
        .finalize()
        .extrude(p.cheek_t)
    )
    try:
        body = body.faces("<X or >X").edges("not <Z").fillet(1.5)
    except Exception:
        pass

    # reader pocket from the outer face, leaving a thin window towards the spool
    depth = p.cheek_t - p.reader_window
    pocket = cq.Workplane("XY").box(depth, p.reader_w, p.reader_h).translate(
        (p.cheek_x0 + depth / 2 - 0.01, 0, p.reader_z)
    )
    cover_rebate = (
        cq.Workplane("YZ").workplane(offset=p.cheek_x0 - 0.01).center(0, p.reader_z).circle(p.cover_r + 0.2).extrude(1.6)
    )
    # wire channel down to the platform, under the same cover
    ch_h = p.reader_z - z0
    channel = cq.Workplane("XY").box(7.0, 10, ch_h).translate((p.cheek_x0 + 3.5 - 0.01, 0, z0 + ch_h / 2))
    ch_rebate = cq.Workplane("XY").box(1.6, 15, ch_h).translate((p.cheek_x0 + 0.8 - 0.01, 0, z0 + ch_h / 2))
    body = body.cut(pocket).cut(cover_rebate).cut(channel).cut(ch_rebate)
    for y in _cover_screws(p):  # M2.5 self-tapping screws
        pilot = cq.Workplane("YZ").workplane(offset=p.cheek_x0).center(y, p.reader_z).circle(1.0).extrude(7.5)
        body = body.cut(pilot)

    # target ring on the spool side: where a tag should pass
    ring = (
        cq.Workplane("YZ")
        .workplane(offset=p.cheek_x1 - 0.4)
        .center(0, p.reader_z)
        .circle(24)
        .circle(23)
        .extrude(0.5)
    )
    body = body.cut(ring)

    # blind holes for the left axle pins
    for sy in (-1, 1):
        hole = (
            cq.Workplane("YZ")
            .workplane(offset=p.cheek_x1 - p.stub_l - 0.5)
            .center(sy * p.roller_y, p.roller_z)
            .circle(p.stub_d / 2 + 0.1)
            .extrude(p.stub_l + 1)
        )
        body = body.cut(hole)

    # pilot holes for the two M3 fixing screws
    for y in (-p.cheek_foot + 14, p.cheek_foot - 14):
        pilot = cq.Workplane("XY").workplane(offset=z0 - 0.01).center(p.cheek_x0 + p.cheek_t / 2, y).circle(1.25).extrude(12)
        body = body.cut(pilot)
    return body


def _cover_screws(p: Params):
    y = (p.reader_w / 2 + p.cover_r) / 2
    return (-y, y)


def reader_cover(p: Params) -> cq.Workplane:
    z0 = p.plate_z1
    ch_h = p.reader_z - z0
    head = cq.Workplane("YZ").workplane(offset=p.cheek_x0).center(0, p.reader_z).circle(p.cover_r).extrude(1.5)
    spine = cq.Workplane("XY").box(1.5, 14.6, ch_h).translate((p.cheek_x0 + 0.75, 0, z0 + ch_h / 2))
    cover = head.union(spine)
    for y in _cover_screws(p):
        hole = cq.Workplane("YZ").workplane(offset=p.cheek_x0 - 1).center(y, p.reader_z).circle(1.45).extrude(4)
        cover = cover.cut(hole)
    return cover


def _roller_span(p: Params):
    return p.cheek_x1 + p.roller_gap, p.lug_x0 - p.roller_gap


def roller(p: Params, y: float) -> cq.Workplane:
    """Hollow roller with a 608 bearing pressed into each end. Print it standing up."""
    x0, x1 = _roller_span(p)
    at = lambda x: cq.Workplane("YZ").workplane(offset=x).center(y, p.roller_z)
    body = at(x0).circle(p.roller_d / 2).extrude(x1 - x0)
    body = body.faces("<X or >X").chamfer(1.0)
    bore_r = p.bearing_od / 2 - 3.0
    body = body.cut(at(x0 - 1).circle(bore_r).extrude(x1 - x0 + 2))
    pocket_r = p.bearing_od / 2 + 0.05
    for x, sign in ((x0, 1), (x1, -1)):
        pocket = at(x - sign * 0.01).circle(pocket_r).extrude(sign * (p.bearing_w + 0.01))
        # 45 degree lead-out so the lower pocket prints without support
        cone = (
            at(x + sign * p.bearing_w).circle(pocket_r)
            .workplane(offset=sign * (pocket_r - bore_r)).circle(bore_r).loft()
        )
        body = body.cut(pocket).cut(cone)
    return body


def axle_pin(p: Params, y: float, side: str) -> cq.Workplane:
    """Printed 8 mm pin a bearing runs on (print four: two "left", two "right").

    Left pins sit in the bookend's blind holes, with a collar that holds the bearing's
    inner race off the bookend. Right pins push in through the lug from outside, so
    they cannot carry a collar: `axle_spacer` does that job on the right.
    """
    x0, x1 = _roller_span(p)
    at = lambda x: cq.Workplane("YZ").workplane(offset=x).center(y, p.roller_z)
    r = p.stub_d / 2 - 0.05
    if side == "left":
        pin = at(p.cheek_x1 - p.stub_l).circle(r).extrude(p.stub_l + p.roller_gap + p.bearing_w)
        collar = at(p.cheek_x1).circle(5.5).extrude(p.roller_gap - 0.2)
        return pin.union(collar)
    pin = at(x1).circle(r).extrude(p.roller_gap + p.lug_t + 0.01)
    pin = pin.union(at(x1).circle(r).extrude(-p.bearing_w))
    head = at(p.lug_x0 + p.lug_t).circle(6.0).extrude(1.6)
    return pin.union(head)


def axle_spacer(p: Params, y: float) -> cq.Workplane:
    """Loose ring on a right-hand pin, between the lug and the bearing (print two).

    It bears only on the bearing's inner race, as the collar on a left pin does, so the
    roller cannot slide along its pins and rub on the lug.
    """
    _, x1 = _roller_span(p)
    return (
        cq.Workplane("YZ").workplane(offset=x1 + 0.1).center(y, p.roller_z)
        .circle(5.5).circle(p.stub_d / 2 + 0.15).extrude(p.roller_gap - 0.2)
    )


def ghost_bearings(p: Params) -> cq.Workplane:
    x0, x1 = _roller_span(p)
    out = None
    for y in (-p.roller_y, p.roller_y):
        for x in (x0, x1 - p.bearing_w):
            b = (
                cq.Workplane("YZ").workplane(offset=x).center(y, p.roller_z)
                .circle(p.bearing_od / 2).circle(p.stub_d / 2).extrude(p.bearing_w)
            )
            out = b if out is None else out.union(b)
    return out


#: display modules: window (w, h), mounting post spacing (x, y), post height
DISPLAYS = {
    # 2.8 inch "ESP32-32E" resistive display (LCDwiki E32R28T-1 size drawing): 86 x 50
    # board, 78 x 42 hole centres, 57.6 x 43.2 active area, 4.0 mm of LCD above the PCB.
    # The drawing does not label where the active area sits along the board, so it is
    # assumed central: CHECK against your board before printing.
    "cyd28": {"window": (58.6, 44.2), "posts": (78.0, 42.0), "post_h": 4.2},
    # 1.3 inch SH1106 OLED module. VERIFY: these boards vary between sellers.
    "oled13": {"window": (31.0, 16.5), "posts": (30.5, 28.5), "post_h": 2.5},
}


def fascia(p: Params) -> cq.Workplane:
    spec = DISPLAYS[p.display]
    plate = cq.Workplane("XY").box(p.fascia_w, p.fascia_l, p.fascia_t).edges("|Z").fillet(1.0)
    win = cq.Workplane("XY").box(spec["window"][0], spec["window"][1], 10).edges("|Z").fillet(1.5)
    plate = plate.cut(win)
    px, py = spec["posts"]
    for sx in (-1, 1):
        for sy in (-1, 1):
            post = (
                cq.Workplane("XY")
                .workplane(offset=-p.fascia_t / 2 - spec["post_h"])
                .center(sx * px / 2, sy * py / 2)
                .circle(3.0)
                .circle(1.1)
                .extrude(spec["post_h"] + 0.01)
            )
            plate = plate.union(post)
    for sx in (-1, 1):
        hole = cq.Workplane("XY").center(sx * (p.fascia_w / 2 - 4.5), 0).circle(1.7).extrude(10, both=True)
        plate = plate.cut(hole)
    _, _, _, length, _ = p.slope
    return _on_slope(p, plate, length / 2, -p.fascia_t / 2)


# ---------------------------------------------------------------------------
# reference geometry for renders only (not printed)


def ghost_spool(p: Params) -> cq.Workplane:
    x0 = p.cheek_x1 + 0.3
    flange = lambda x: (
        cq.Workplane("YZ").workplane(offset=x).center(0, p.hub_z).circle(p.spool_d / 2).circle(27.5).extrude(3.5)
    )
    core = cq.Workplane("YZ").workplane(offset=x0).center(0, p.hub_z).circle(44).circle(27.5).extrude(p.spool_w)
    return flange(x0).union(flange(x0 + p.spool_w - 3.5)).union(core)


def ghost_filament(p: Params) -> cq.Workplane:
    x0 = p.cheek_x1 + 0.3 + 3.5
    return cq.Workplane("YZ").workplane(offset=x0).center(0, p.hub_z).circle(88).circle(44).extrude(p.spool_w - 7)


def ghost_boards(p: Params) -> cq.Workplane:
    esp_y = p.tub_back - p.wall - 1.0 - p.esp_l / 2
    esp = cq.Workplane("XY").box(p.esp_w, p.esp_l, p.pcb_t).translate((p.esp_x, esp_y, p.floor + p.esp_lift + p.pcb_t / 2))
    amp = cq.Workplane("XY").box(p.amp_w, p.amp_l, p.pcb_t).translate((p.amp_x, p.amp_y, p.floor + p.amp_lift + p.pcb_t / 2))
    return esp.union(amp)


def ghost_cell(p: Params) -> cq.Workplane:
    return cq.Workplane("XY").box(p.cell_w, p.cell_l, p.cell_h).translate((0, 0, p.cell_z0 + p.cell_h / 2))


def parts(p: Params) -> dict[str, cq.Workplane]:
    return {
        "base": base(p),
        "platform": platform(p),
        "bookend": bookend(p),
        "reader_cover": reader_cover(p),
        "roller_front": roller(p, -p.roller_y),
        "roller_back": roller(p, p.roller_y),
        "fascia": fascia(p),
        "board_clip_esp": board_clip(p, "esp"),
        "board_clip_amp": board_clip(p, "amp"),
        "axle_pin_left_front": axle_pin(p, -p.roller_y, "left"),
        "axle_pin_left_back": axle_pin(p, p.roller_y, "left"),
        "axle_pin_right_front": axle_pin(p, -p.roller_y, "right"),
        "axle_pin_right_back": axle_pin(p, p.roller_y, "right"),
        "axle_spacer_front": axle_spacer(p, -p.roller_y),
        "axle_spacer_back": axle_spacer(p, p.roller_y),
    }


def ghosts(p: Params) -> dict[str, cq.Workplane]:
    return {"spool": ghost_spool(p), "filament": ghost_filament(p), "load_cell": ghost_cell(p), "boards": ghost_boards(p), "bearings": ghost_bearings(p)}


def main() -> None:
    p = Params()
    out = Path(__file__).parent / "out"
    out.mkdir(exist_ok=True)
    for name, solid in {**parts(p), **{f"ghost_{k}": v for k, v in ghosts(p).items()}}.items():
        cq.exporters.export(solid, str(out / f"{name}.stl"), tolerance=0.05, angularTolerance=0.15)
    assembly = cq.Assembly()
    for name, solid in parts(p).items():
        assembly.add(solid, name=name)
    assembly.save(str(out / "upright_scale.step"))
    print(f"hub height {p.hub_z:.1f} mm, reader centre {p.reader_z:.1f} mm above the desk")


if __name__ == "__main__":
    main()
