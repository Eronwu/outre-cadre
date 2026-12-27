# SPDX-License-Identifier: GPL-3.0-or-later
#
# This OutreCadre Blender script is free software. You can redistribute
# and/or modify it under version 3 of the GNU General Public License as
# published by the Free Software Foundation, or any later version.
# It is distributed without any warranty, including implied warranties
# of merchantability and fitness for a particular purpose.
# See ../docs/licenses/GPL-3.0.txt or https://www.gnu.org/licenses/.

"""Anatomical fitting and facial movements for the seated Joconde.
The small neutral head, neck and hand cages in anatomy.npz are from Dan
Ulrich's CC0 meshes in Blender Studio's Human Base Meshes 1.4.1. The final
character, her facial measurements, expression, pose and costume are local.
"""

from itertools import pairwise

import numpy as np
from studio import (
    ROOT,
    D,
    K,
    curve,
    ease,
    expression,
    lift,
    mix,
    part,
    project,
    refine,
    rings,
    tint,
    unit,
)

BASE = np.load(ROOT / "tools/anatomy.npz")


def template(name, levels=1):
    v = BASE[name + "_v"].astype(float) * 1000
    f = [row[row >= 0].tolist() for row in BASE[name + "_f"]]
    if len(BASE[name + "_cap"]):
        f.append(BASE[name + "_cap"].tolist())
    return refine(v, f, levels) if levels else (v, f)


def globe(center, radius, cols=28, rows=17):
    a = np.arange(cols)[None, :] * 2 * np.pi / cols
    b = np.linspace(-1.549, 1.549, rows)[:, None]
    p = np.stack(np.broadcast_arrays(np.cos(b) * np.sin(a), np.sin(b), np.cos(b) * np.cos(a)), -1)
    return rings(p * np.asarray(radius) + np.asarray(center))


def sculpt_basis(v):
    # Millimetre coordinates on the neutral cage. The planes of the eyes,
    # nose, lips and chin have deliberately different depths.
    x, y, h = v.T
    z = -y
    face = ease(65, 128, z)
    cheek = np.exp(-(((h - 1493) / 36) ** 2) - ((abs(x) - 38) / 30) ** 2)
    x = x * (1 + 0.033 * cheek + 0.059 * face * np.exp(-(((h - 1444) / 35) ** 2)))
    z = z + 2.4 * cheek * face - 0.9 * np.exp(-(((h - 1475) / 19) ** 2)) * face
    # Closed, slightly rising lip line, and a soft lower jaw.
    lips = face * np.exp(-(((h - 1466) / 16) ** 2)) * ease(46, 24, abs(x))
    # Bring the neutral model's parted lips into soft contact.
    a = abs(x)
    centre = 1467.03 - 0.0011 * a * a - 0.0000038 * a**4
    half_gap = 0.85 * np.maximum(0, 1.0 - (a / 22.3) ** 2)
    h = h - half_gap * np.tanh((h - centre) * 2.23) * lips
    h = h + lips * (0.55 * ease(0, 23, abs(x)) - 0.15)
    z -= 6.25 * lips * ease(23, 6, abs(x))
    z -= 0.86 * face * np.exp(-(((a - 24) / 6) ** 2) - ((h - 1468) / 5.5) ** 2)
    z += 0.75 * face * np.exp(-(((a - 26) / 11) ** 2) - ((h - 1478) / 9.5) ** 2)
    z -= 0.92 * face * np.exp(-(((a - 37) / 24) ** 2) - ((h - 1495) / 18) ** 2)
    z += 3.2 * np.exp(-(((h - 1438) / 13) ** 2)) * face
    neck = ease(1440, 1360, h)
    yaw = -0.253 + 0.068 * neck
    pitch = curve(
        [
            [1180, 907],
            [1240, 821],
            [1290, 741],
            [1320, 684],
            [1360, 620],
            [1400, 553],
            [1419, 528],
            [1435, 509],
            [1466, 471],
            [1494, 430],
            [1503, 415],
            [1518, 390],
            [1534, 363],
            [1545, 345],
            [1585, 274],
            [1615, 220],
            [1642, 168],
        ],
        h,
    )[:, 0]
    # The neck turns into the right shoulder. The jaw remains free of the throat.
    nose = np.exp(-(((h - 1503) / 21) ** 2) - (x / 20) ** 2) * face
    pitch += 10 * nose
    z -= 5.35 * nose
    z -= 1.08 * face * np.exp(-(((h - 1502) / 9.8) ** 2) - (x / 11) ** 2)
    k = 1.53
    horizontal = k * (x * np.cos(yaw) + (z - 48) * np.sin(yaw))
    forward = k * ((z - 48) * np.cos(yaw) - x * np.sin(yaw))
    shoulders = ease(1424, 1325, h)
    # Fit the clavicle to the three-quarter turn of the enclosed bodice.
    horizontal *= 1.0 - 0.22 * shoulders
    forward += shoulders * (0.08 * horizontal + 50 * ease(-35, 59, z))
    forward *= 1 - 0.20 * ease(1300, 1210, h)
    return np.column_stack(
        (
            475 + horizontal + 14 * neck + 2 * lips,
            pitch + 0.012 * horizontal - 0.05 * (z - 120) * ease(1460, 1530, h),
            64 + forward - 13 * neck,
        )
    )


# (neutral cage x, forward, height in mm, measured panel u, v).
# These points affect the geometry only, no image is mapped onto the head.
SITES = np.array(
    [
        [-45, 125, 1534, 362.8, 334.4],
        [-32, 133, 1540, 385, 326.7],
        [-32, 133, 1529, 386, 340.6],
        [-18, 132, 1531, 407, 337],
        [18, 132, 1531, 455.6, 338.7],
        [45, 125, 1534, 511.1, 331.5],
        [32, 133, 1540, 482, 325.4],
        [32, 133, 1529, 484, 338.3],
        [-36, 138, 1550, 377, 306],
        [34, 138, 1550, 481, 307],
        [0, 143, 1536, 425, 325],
        [0, 140, 1570, 425, 263],
        [0, 159, 1518, 416.7, 367],
        [0, 168, 1502, 415.5, 408],
        [-14, 149, 1498, 403, 412],
        [14, 149, 1498, 448, 412],
        [-10, 156, 1496, 407, 416],
        [10, 156, 1496, 439, 417],
        [0, 159, 1494, 422, 423],
        [0, 154, 1468, 426, 449.5],
        [0, 157, 1475, 426, 440],
        [0, 154, 1462, 426, 454.7],
        [-25, 143, 1466, 394.8, 445.5],
        [25, 143, 1466, 466.2, 444.6],
        [-38, 137, 1500, 371, 394],
        [38, 137, 1500, 495, 393],
        [-47, 121, 1466, 356, 443],
        [47, 121, 1466, 518, 449],
        [-39, 116, 1436, 378, 478],
        [39, 116, 1436, 513, 489],
        [-61, 109, 1530, 346, 342],
        [61, 109, 1530, 547, 343],
        [0, 139, 1425, 429, 506],
        [0, 123, 1420, 442, 516],
        [-25, 124, 1427, 398, 495],
        [25, 124, 1427, 489, 500],
    ],
    dtype=float,
)
PINS = SITES[:, :3] * [1, -1, 1]


def kernel(samples):
    a = samples / [22, 22, 17]
    b = PINS / [22, 22, 17]
    sq = (a * a).sum(1)[:, None] + (b * b).sum(1)[None, :] - 2 * a @ b.T
    return np.exp(-0.5 * sq)


def correction():
    neutral = sculpt_basis(PINS)
    delta = (SITES[:, 3:] - project(neutral)) * (1 - neutral[:, 2:] / D)
    return np.linalg.solve(kernel(PINS) + np.eye(len(PINS)) * 0.053, delta)


FIT = correction()


def fit_face(v):
    p = sculpt_basis(v)
    p[:, :2] += kernel(v) @ FIT
    # Seat the lids, globe, lashes and iris in the same recess. Continue
    # the lower orbit over the cheekbone instead of isolating the eye.
    x, y, h = v.T
    mass = ease(61, 111, -y) * ease(4, 25, abs(x)) * ease(60, 39, abs(x))
    orbit = 2.05 * np.exp(-0.5 * ((h - 1534.4) / 10.1) ** 2)
    u, w = project(p).T
    return lift(u, w, p[:, 2] - mass * orbit)


def flesh(v):
    """The earth-colour ground is continuous over the entire anatomical cage."""
    x, y, h = v.T
    a = abs(x)
    front = ease(79, 121, -y)
    rgb = mix([164, 102, 54], [229, 178, 99], front)
    rgb = mix(rgb, [241, 199, 138], front * ease(1483, 1573, h))
    # Half-tones at the temples, beneath the mandible and next to the hair.
    rgb = mix(rgb, [91, 45, 30], 0.61 * ease(34, 66, a) * ease(1418, 1472, h))
    rgb = mix(rgb, [77, 38, 26], 0.42 * ease(28, 62, x) * ease(1390, 1435, h))
    rgb = mix(rgb, [114, 63, 32], 0.50 * ease(1472, 1423, h) * ease(1330, 1406, h))
    rgb = mix(rgb, [74, 38, 24], 0.66 * ease(1440, 1412, h) * ease(1370, 1412, h))
    rgb = mix(rgb, [226, 173, 93], 0.55 * ease(1394, 1356, h))
    rgb = mix(rgb, [94, 49, 23], 0.64 * ease(1585, 1626, h) * front)

    def wash(c, width, height, rise, amount, color):
        nonlocal rgb
        g = ((a - c) / width) ** 2 + ((h - height) / rise) ** 2
        rgb = mix(rgb, color, front * amount * np.exp(-0.5 * g))

    wash(36, 18, 1500, 13, 0.19, [222, 119, 60])
    wash(31, 19, 1537, 10, 0.59, [104, 53, 25])
    wash(45, 8, 1537, 6, 0.49, [72, 40, 21])
    wash(12, 6, 1537, 7, 0.36, [90, 49, 25])
    roll = 1539.85 - 0.034 * (a - 33) ** 2 + 0.052 * (a - 33)
    wash(33, 12, roll + 0.05, 1.67, 0.79, [68, 35, 16])
    wash(33, 10, roll + 3, 1.52, 0.69, [242, 188, 94])
    wash(33, 11, roll + 7.45, 1.85, 0.59, [92, 50, 22])
    wash(30, 13, 1522.6, 2.2, 0.29, [92, 53, 24])
    wash(7, 7, 1495, 4, 0.43, [89, 49, 21])
    # An arc of umber on the recessed inner lip of each nostril and
    # a shorter half-tone where the wing turns into the cheek.
    rim = 1497.4 - 0.048 * (a - 9.1) ** 2
    wash(9.4, 3.2, rim, 1.18, 0.34, [51, 28, 15])
    wash(17.9, 1.54, 1501.1, 4.01, 0.2, [98, 53, 25])
    wash(0, 8, 1479, 8, 0.24, [211, 126, 62])
    wash(22, 6, 1468, 5, 0.47, [100, 54, 21])
    wash(7, 13, 1468, 5, 0.39, [134, 59, 27])
    wash(2, 11, 1453, 4, 0.37, [114, 63, 31])
    # Along the contact line the lips gradually lose their red.
    centre = 1467.03 - 0.0011 * a * a - 0.0000038 * a**4
    wash(8, 13, centre, 1.37, 0.62, [97, 46, 24])
    return rgb


def lid_line(pos):
    """Closure seam in millimetres along the three-quarter turn of the face."""
    x = (pos[:, 0] - 475) * (1000 * K)
    d = (pos[:, 2] - 64) * (1000 * K)
    lateral = 0.968 * x + 0.25 * d
    depth = 0.968 * d - 0.25 * x
    # The two arcs rise a little toward the corners. The wet edge also
    # slopes down slightly from the inside to the outside of the lid.
    u = np.where(lateral < 0, -lateral - 35, lateral - 22.3)
    height = np.where(lateral < 0, 1276.19 + 0.010 * u * u, 1274.72 + 0.0064 * u * u)
    rim = np.where(lateral < 0, 87.9 - 0.036 * u * u, 88.1 - 0.03 * (u - 6) ** 2)
    return height - 0.06 * (depth - rim), depth, lateral


def blink(p, v, lashes=False):
    """Roll the two lid margins over the globe, following the fitted fissure.

    The aperture in millimetres differs between the two eyes. Measure it
    on the shaped head, but use the neutral cage to separate the two lids
    and leave the inner socket untouched. The second key is the outward
    bow halfway through a blink, applied with weight 4t(1-t).
    """
    x, y, h = v.T
    a = abs(x)
    opening, near = curve(
        [
            [20.9, 0, 0],
            [22.5, 3.16, 2.9],
            [25, 5.84, 5.39],
            [29, 7.93, 7.17],
            [32.6, 8.68, 7.77],
            [35, 8.18, 7.3],
            [39, 6.06, 5.45],
            [42, 3.9, 3.4],
            [44, 2.32, 2.11],
            [45.6, 0, 0],
        ],
        a,
    ).T
    gap = np.where(x < 0, opening, near)
    mid = 1534.34 - 0.009 * (a - 34) ** 2 + 0.021 * (a - 34)
    upper = ease(-1.5, 1.5, h - mid)
    margin = abs(h - mid) - 0.62 * gap
    lid = ease(14.5, 0.0, margin) * ease(113.5, 126.4, -y)
    # Rotate the tiny lash fans down with their roots.
    tip = 0.0
    if lashes:
        gap = np.repeat(gap[::24], 24)
        upper, lid = np.ones_like(h), 1.0
        tip = np.tile(np.repeat(np.linspace(0, 1, 6), 4), len(p) // 24)
    span = lid * gap / 8.5 * ease(21.3, 22.7, a) * ease(45.12, 44.25, a)
    down = (upper - 0.205) * 9.3 + 2.04 * tip
    front = 1.58 + 0.77 * upper - 0.57 * tip
    # Follow the depth of the cornea along the three-quarter turn.
    arc = np.array([-0.249, 0.0, 0.968])
    scale = span[:, None] / (1000 * K)
    closed = p + scale * (
        np.column_stack((0.24 * span, down, np.zeros_like(span))) + front[:, None] * arc
    )
    bow = p + scale * (0.17 + 0.72 * upper)[:, None] * arc
    if not lashes:
        # Compress the tissue gently on either side of the seam. Preserve
        # the canthi and keep the two returns from passing through each other.
        travel = np.linalg.norm(closed - p, axis=1) * (1000 * K)
        side = np.where(h > mid, 1, -1)
        closed += (0.09 / (1000 * K) * ease(0.1, 2.2, travel) * (side > 0))[:, None] * arc
        line = lid_line(closed)[0]
        separation = (1045 + (715.5 - closed[:, 1]) * (1000 * K) - line) * side
        padding = 0.032 * np.logaddexp(0, (0.003 - separation) / 0.032)
        contact = ease(21.65, 22.6, a) * ease(45, 44, a) * ease(0, 0.5, travel)
        closed[:, 1] -= padding * side * contact / (1000 * K)
    return closed, bow


def smile(obj, p, v):
    """Lift the mouth corners and upper cheeks together without parting the lips."""
    x, y, h = v.T
    a = abs(x)
    skin = ease(95, 126, -y) * ease(52, 33, a)
    corner = skin * ease(31, 0, abs(h - 1467)) * ease(24, 0, abs(a - 22))
    cheek = skin * ease(35, 0, abs(h - 1490)) * ease(24, 0, abs(a - 30))
    lift = (1.54 + 0.15 * np.tanh(x / 9)) * corner + 0.66 * cheek
    sideways = np.tanh(x / 13) * (1.05 * corner + 0.34 * cheek)
    depth = -0.51 * corner + 0.68 * cheek
    offset = np.column_stack(
        (0.968 * sideways - 0.25 * depth, -lift, 0.25 * sideways + 0.968 * depth)
    )
    expression(obj, "Smile", p + offset / (1000 * K))


def eyelashes(sign, label):
    # Follow the upper margin of the actual eyelid. Taper the individual
    # lashes into the outer canthus. The lower margin stays bare.
    rng = np.random.default_rng(45 + sign)
    count = 43
    x = np.linspace(21.5, 45.2, count) + rng.uniform(-0.14, 0.14, count)
    d, h = curve(
        [
            [21.1, 130.8, 1533.3],
            [24, 131.4, 1536.7],
            [29, 132.6, 1539.1],
            [33.8, 133.0, 1539.95],
            [38.2, 131.68, 1539.23],
            [42, 129.22, 1537.72],
            [44.5, 126.8, 1535.94],
            [45.6, 125.9, 1534.9],
        ],
        x,
    ).T
    root = np.column_stack((x * sign, -d, h))
    root[:, 1] -= 0.3 * sign
    length = (
        (1.44 + 1.8 * ease(21, 36, x))
        * (1.0 - 0.54 * ease(40, 46, x))
        * rng.uniform(0.76, 1.13, count)
    )
    t = np.linspace(0, 1, 6)[None, :]
    q = (0.053 + 0.87 * ease(31, 48, x) + rng.uniform(-0.15, 0.15, count))[:, None]
    reach = length[:, None] * t
    direction = np.stack(
        [q * sign * reach, -reach + 0.22 * t * reach, (-0.16 + 0.58 * t) * reach], -1
    )
    profile = root[:, None] + direction
    a = np.arange(4)[None, None, :] * np.pi / 2
    r = (0.095 + 0.02 * np.sin(x[:, None])) * (1.0 - 0.93 * t)
    sx = np.cos(a) * r[:, :, None]
    sy = np.sin(a) * r[:, :, None]
    bundle = profile[:, :, None] + np.stack([sx, sx * q[:, :, None] * sign, sy], -1)
    p = fit_face(bundle.reshape(-1, 3))
    p[:, 1] += 1.13 * ease(-31, -42, bundle.reshape(-1, 3)[:, 0])
    p[:, 1] += 1.23 * ease(48, 35, abs(bundle.reshape(-1, 3)[:, 0]))
    p[:, 1] += 0.18
    p[:, 1] -= 1.68 * ease(27, 46, bundle.reshape(-1, 3)[:, 0])
    side = bundle.reshape(-1, 3)[:, 0]
    p[:, 1] += 1.74 * ease(30, 43, side) - 0.98 * ease(44, 27, abs(side))
    fs = rings(bundle[0])[1]
    faces = [[i * 24 + j for j in poly] for i in range(count) for poly in fs]
    closed, bow = blink(p, bundle.reshape(-1, 3), True)

    # The dark, moist rim behind the roots follows the upper lid. It
    # fills the tiny slit between the two skin surfaces at full closure.
    def roots(points):
        return points.reshape(count, 6, 4, 3)[:, 0].mean(axis=1)

    hoop = np.arange(8)[None, :] * np.pi / 4
    start = roots(p)
    end = roots(closed)
    end += (1.86 * ease(42, 45, x))[:, None] * np.array([0.968, 0, 0.25]) * sign / (1000 * K)
    line, depth, lateral = lid_line(end)
    radius = np.where(
        sign < 0, 86.45 - 0.038 * (lateral + 35.6) ** 2, 87.75 - 0.034 * (lateral - 28.2) ** 2
    )
    if sign > 0:
        radius -= 1.67 * ease(41, 44.4, x)
    forward = np.array([-0.25, 0, 0.968]) / (1000 * K)
    up = np.array([0, -1, 0]) / (1000 * K)
    end += (radius - depth)[:, None] * forward
    corner = 0.55 * ease(40.5, 44.2, x) + 0.86 * ease(24.5, 21.5, x)
    end[:, 1] = 715.5 + (1045 - line - corner) / (1000 * K)
    # Round off the fine inner corner where the lashes disappear.
    taper = 0.12 + 0.88 * ease(21.35, 22.79, x[:, None]) if sign > 0 else 1.0
    rim_x, rim_y = taper * np.cos(hoop), taper * np.sin(hoop)
    ring = start[:, None] + (0.51 * rim_x - 0.55)[..., None] * forward
    ring += (0.15 * rim_y + 0.18)[..., None] * up
    folded = end[:, None] + ((0.76 + 0.64 * corner[:, None]) * rim_x)[..., None] * forward
    folded += ((0.43 + 0.82 * corner[:, None]) * rim_y)[..., None] * up
    contour, seam = rings(ring)
    faces.extend([[len(p) + j for j in poly] for poly in seam])
    lashes = part("Cils" + label, np.vstack([p, contour]), faces, "Cils", [78, 39, 22])
    expression(lashes, "Blink", np.vstack([closed, folded.reshape(-1, 3)]))
    arc = ring + (roots(bow) - start)[:, None]
    expression(lashes, "LidArc", np.vstack([bow, arc.reshape(-1, 3)]))


def eyes(sign):
    centre = np.array([sign * 32.85, -120.9 - 0.7 * sign, 1534.44])
    label = " • " + ("left" if sign > 0 else "right")
    r = 12.22
    sphere, fs = globe(centre, r, 36, 24)
    a = sphere[:, 0] * sign
    h = sphere[:, 2]
    rgb = mix([116, 69, 33], [218, 173, 94], ease(1538.5, 1530, h))
    rgb = mix(rgb, [95, 57, 30], 0.81 * ease(32.5, 43, a))
    rgb = mix(rgb, [154, 103, 52], 0.36 * ease(31.5, 23, a))
    rgb = mix(rgb, [97, 53, 24], 0.53 * ease(1534, 1538, h))
    part("Sclère" + label, fit_face(sphere), fs, "Sclera", rgb)
    # A curved iris and pupil over the globe, directed at the painter.
    # The iris moves on this sphere, independently of the visitor's camera.
    normal = unit(np.array([-0.001 - sign * 0.070, -1.0, 0.071]))
    right = unit(np.cross([0.0, 0.0, 1.0], normal))
    up = unit(np.cross(normal, right))
    a = np.arange(68)[None, :] * 2 * np.pi / 68
    radius = np.array([0.07, 1.5, 2.5, 2.8, 3, 3.4, 4.1, 4.7, 5.45, 5.88, 6.13, 6.34, 6.41])[
        :, None
    ]
    rr = radius * (0.900 + sign * 0.008)
    depth = np.sqrt(r * r - rr**2) + 0.083 + 0.19 * (1 - radius / 6.42) ** 2
    cap = (
        centre
        + normal * depth[..., None]
        + rr[..., None] * (np.cos(a)[..., None] * right + np.sin(a)[..., None] * up)
    )
    fibres = (
        0.68 + 0.09 * np.cos(18 * a + radius * 0.6) + 0.09 * np.sin(31 * a) + 0.09 * np.cos(7 * a)
    )
    iris = mix([100, 55, 27], [142, 84, 39], ease(1536, 1529, cap[..., 2]))
    iris = mix(iris, [87, 47, 25], 0.71 * ease(5.6, 6.4, radius))
    iris = mix(iris, [47, 23, 10], 0.74 * ease(3.2, 2.17, radius))
    iris = mix(iris, [167, 105, 58], 0.37 * ease(1533, 1529, cap[..., 2]))
    iris *= 1.0 + 0.52 * (fibres[..., None] - 0.68)
    # Return to a point just inside the globe, sealing the cap.
    cap[-1] -= normal * 0.2
    pts, fs = rings(cap)
    eye = part("Iris" + label, fit_face(pts), fs, "Iris", iris.reshape(-1, 3))
    for name, axis, angle in (
        ("LookLeft", 0, -7),
        ("LookRight", 0, 7),
        ("LookUp", 2, 4),
        ("LookDown", 2, -4),
    ):
        delta = pts - centre
        c, s = np.cos(np.deg2rad(angle)), np.sin(np.deg2rad(angle))
        delta[:, [axis, 1]] = delta[:, [axis, 1]] @ np.array([[c, s], [-s, c]])
        expression(eye, name, fit_face(centre + delta))
    eyelashes(sign, label)


def face():
    v, f = template("head", 2)
    p = fit_face(v)
    # Relax sharp transitions around the upper lip, the wings of the nose
    # and the jaw. Keep the rim of each eyelid registered to the eyeball.
    x, y, h = v.T
    a = abs(x)
    link = np.array([[t[i], t[i - 1]] for t in f for i in range(len(t))])
    row, col = link.T
    den = np.maximum(np.bincount(row, minlength=len(v)), 1)
    weight = (
        (0.41 + 0.33 * ease(11, 25, a))
        * ease(1517, 1504, h)
        * ease(1400, 1425, h)
        * ease(54, 110, -y)
    )
    weight *= 1.0 - 0.78 * ease(27, 16, a) * ease(9, 1, abs(h - 1467))
    for _ in range(23):
        mean = np.stack([np.bincount(row, weights=c[col], minlength=len(v)) / den for c in p.T], 1)
        p += weight[:, None] * (mean - p)
    # The far cheek tapers into the chin. The nearer cheek carries
    # a little more volume above the corner of the mouth.
    cheek = np.exp(-(((h - 1461) / 29) ** 2)) * ease(47, 96, -y)
    p[:, 0] += 7.1 * ease(-19, -52, x) * cheek
    p[:, 0] += 3.5 * ease(-6, -34, x) * np.exp(-(((h - 1437) / 19) ** 2)) * ease(72, 114, -y)
    p[:, 2] += 2.12 * np.exp(-(((x - 31) / 15) ** 2) - ((h - 1476) / 13.0) ** 2) * ease(90, 138, -y)
    # Soften the shaded corners without opening the mouth.
    seam = 1467.03 - 0.0011 * a * a - 0.0000038 * a**4
    contact = ease(28, 15, a) * ease(134, 150, -y) * ease(5.7, 0.0, abs(h - seam))
    lip_plane = curve([[0, 472.6], [15, 471.08], [24, 468.0]], a)[:, 0] - 0.045 * x
    # The lip plane recedes at the corners, so its height is fitted locally.
    p[:, 1] = p[:, 1] * (1 - 0.32 * contact) + 0.32 * contact * lip_plane
    # Draw the upper and lower lids over each globe and model the fold.
    upper_lid = 1539.85 - 0.034 * (a - 33) ** 2 + 0.052 * (a - 33)
    band = ease(114, 128, -y) * ease(16, 25, a) * ease(52, 42, a)
    arch = h - upper_lid
    p[:, 2] += band * (
        1.81 * np.exp(-(((arch - 2.36) / 2.8) ** 2)) - 0.85 * np.exp(-(((arch - 6.38) / 2.67) ** 2))
    )
    p[:, 1] += 0.32 * band * np.exp(-(((arch + 0.3) / 1.6) ** 2))
    lower = 1529.2 + 0.019 * (a - 34) ** 2
    p[:, 2] += band * (1.11 * np.exp(-(((h - lower + 0.41) / 2.3) ** 2)))
    p[:, 1] -= 0.36 * band * np.exp(-(((h - lower) / 2.4) ** 2))
    # The gaze rises to meet the painter. Lift the outer edge of the
    # nearer lid slightly and give the lower lid its own convex roll.
    p[:, 1] -= 1.68 * ease(27, 46, x) * np.exp(-(((h - 1538) / 12) ** 2)) * band
    p[:, 2] -= 0.59 * band * np.exp(-(((h - lower + 6.15) / 3.1) ** 2))
    # Taper the aperture at the two canthi without flattening the globe.
    p[:, 1] -= 1.13 * band * ease(32, 43, a) * ease(1537, 1530, h) * ease(1522, 1530, h)
    p[:, 1] += 0.8 * band * ease(32, 43, a) * np.exp(-(((h - upper_lid) / 2.0) ** 2))
    p[:, 2] += 1.02 * band * ease(32, 43, a) * np.exp(-(((h - 1535) / 5.0) ** 2))
    # Clavicles and the small hollow at the base of the throat.
    collar = ease(48, 100, -y) * ease(1300, 1340, h) * ease(1391, 1352, h)
    hollow = np.exp(-((x / 12) ** 2) - ((h - 1347) / 8) ** 2)
    ridge = np.exp(-(((h - 1343 - a * 0.16) / 5.8) ** 2)) * ease(0, 24, a)
    p[:, 2] += collar * (3.6 * ridge - 4.9 * hollow)
    # The nasal wing blends into the cheek, and the septum does not
    # extend all the way to the shadow cast below the tip.
    nose = ease(106, 148, -y)
    p[:, 1] -= 2.14 * nose * np.exp(-(((h - 1494.3) / 5.2) ** 2) - (a / 5.3) ** 2)
    p[:, 2] -= 0.94 * nose * np.exp(-(((h - 1501.0) / 8.8) ** 2) - ((a - 13.1) / 3.8) ** 2)
    p[:, 2] += 1.27 * nose * np.exp(-(((h - 1497.0) / 2.8) ** 2) - ((a - 7.0) / 6.9) ** 2)
    p[:, 2] -= 1.27 * nose * np.exp(-(((h - 1504) / 9.2) ** 2) - (a / 10.1) ** 2)
    p[:, 2] += 1.63 * nose * np.exp(-(((h - 1500) / 6.4) ** 2) - ((a - 14) / 4.7) ** 2)
    # Very slight asymmetry where the lip meets the cheek.
    mouth = ease(118, 144, -y) * np.exp(-(((h - 1467) / 11.5) ** 2))
    p[:, 1] += mouth * (0.44 * np.cos(x / 5.1) + 0.27 * np.exp(-(((x + 11) / 8) ** 2)))
    p[:, 2] += 0.98 * mouth * np.exp(-(((h - 1462.7) / 3.1) ** 2)) * ease(23, 4, a)
    p[:, 1] -= 0.78 * mouth * np.exp(-(((x + 19.0) / 6.3) ** 2))
    p[:, 1] -= 0.24 * mouth * np.exp(-(((x - 22.3) / 7.8) ** 2))
    p[:, 2] += 0.47 * mouth * np.exp(-(((h - 1471.5) / 3.8) ** 2)) * ease(17, 4, a)
    # A narrower, gently rising jaw and a distinct plane under the chin.
    jawline = np.exp(-(((h - 1440) / 27) ** 2)) * ease(45, 101, -y)
    p[:, 0] -= 10.7 * ease(6, 52, x) * jawline
    p[:, 1] -= (3.8 + 3.9 * ease(4, 32, x)) * jawline
    p[:, 2] -= 6.2 * ease(1, 37, x) * jawline
    p[:, 0] += 11.3 * ease(-16, -51, x) * ease(1447, 1399, h) * ease(1332, 1403, h)
    p[:, 2] -= 2.3 * np.exp(-(((h - 1450) / 14) ** 2) - ((a - 24) / 18) ** 2) * ease(71, 122, -y)
    # The lip seam dips to the right of the centre of the philtrum.
    p[:, 1] += mouth * (
        0.57 * np.exp(-(((x + 19) / 8.1) ** 2))
        - 0.26 * np.exp(-(((x + 5) / 7.7) ** 2))
        + 1.46 * np.exp(-(((x - 13.1) / 6.8) ** 2))
        - 0.75 * np.exp(-(((x - 23.3) / 6.8) ** 2))
    )
    p[:, 0] += 1.1 * mouth * ease(-20, 15, x)
    p[:, 2] += 0.47 * mouth * np.exp(-(((h - 1462) / 3.3) ** 2)) * ease(17, 5, a)
    # Draw the lid at the temple down over the far iris and lift the
    # inner corner on the nearer side. Keep the two profiles asymmetric.
    temple = np.exp(-(((h - 1537) / 7.2) ** 2)) * band
    p[:, 1] += temple * (1.13 * ease(-31, -42, x) - 0.46 * ease(34, 18, a) * ease(10, 17, x))
    p[:, 2] += 0.56 * band * np.exp(-(((arch - 2.4) / 3.55) ** 2))
    # Sidewall, alar groove, reflected light on the end of the nose.
    p[:, 0] -= 1.25 * (x / 9.0) * nose * np.exp(-((x / 13.5) ** 2) - ((h - 1513) / 17) ** 2)
    p[:, 1] -= 1.3 * nose * np.exp(-(((x + 2) / 5.9) ** 2) - ((h - 1495) / 6) ** 2)
    p[:, 2] -= 1.04 * nose * np.exp(-(((a - 7.6) / 4.3) ** 2) - ((h - 1514.0) / 13.2) ** 2)
    p[:, 2] -= 0.98 * nose * np.exp(-(((a - 15.9) / 2.9) ** 2) - ((h - 1501.0) / 8.1) ** 2)
    # Place the eyelid roll just over the top third of the iris.
    p[:, 1] += 1.30 * band * np.exp(-(((arch - 0.5) / 2.7) ** 2)) * ease(48, 35, a)
    p[:, 1] -= 0.48 * band * np.exp(-(((h - lower - 0.5) / 2) ** 2))
    # Relax the commissures and the sides of the chin. Give the mouth's
    # two corners a small difference in height without opening the cheek.
    p[:, 2] -= 1.86 * mouth * np.exp(-(((a - 7.8) / 11.6) ** 2) - ((h - 1472) / 6.1) ** 2)
    p[:, 1] += 0.48 * mouth * ease(4, 17, x) * ease(36, 23, x)
    p[:, 2] += 2.76 * mouth * np.exp(-(((a - 22.8) / 6) ** 2))
    p[:, 1] += 1.5 * ease(45, 101, -y) * ease(1453, 1418, h) * ease(1390, 1420, h)
    p[:, 2] -= 3.66 * np.exp(-(((h - 1438) / 24) ** 2)) * ease(65, 121, -y)
    relax = (
        ease(128, 145, -y) * ease(12, 26, a) * ease(40, 25, a) * np.exp(-(((h - 1466) / 7.7) ** 2))
    )
    for _ in range(11):
        mean = np.stack([np.bincount(row, weights=c[col], minlength=len(v)) / den for c in p.T], 1)
        p += (0.71 * relax[:, None]) * (mean - p)
    # Roll the lower eyelid gently under the iris, and relax the furrow of the nose.
    p[:, 1] += 0.82 * band * np.exp(-(((h - lower + 0.1) / 2.2) ** 2))
    p[:, 1] -= 0.44 * band * np.exp(-(((h - upper_lid + 0.3) / 2.2) ** 2))
    p[:, 1] += 0.63 * mouth * np.exp(-(((x - 13) / 7.5) ** 2))
    p[:, 2] -= 1.4 * nose * np.exp(-(((h - 1501) / 10.3) ** 2) - ((a - 16) / 4.3) ** 2)
    # A rounded turn at the cheek extends to the corner of the eye.
    p[:, 0] -= 3.1 * np.exp(-(((h - 1521) / 61) ** 2)) * ease(-30, -70, x)
    p[:, 0] += 2.1 * ease(31, 59, x) * np.exp(-(((h - 1524) / 37) ** 2))
    # A wide upper temple supports the sheer veil directly. Without
    # this mass the inner return of the mantle shows between silk and skin.
    temple = ease(1541, 1594, h) * ease(1646, 1609, h) * ease(-14, -60, x)
    p[:, 0] -= 16.1 * temple
    p[:, 2] += 9.5 * temple * ease(38, 110, -y)
    # The far cheek runs into the jaw without a notch below the lower lip.
    p[:, 0] += 2.7 * ease(-28, -52, x) * ease(62, 116, -y) * np.exp(-(((h - 1449) / 25) ** 2))
    # The vermilion follows a shallow asymmetric arc.
    p[:, 1] -= 1.88 * mouth * np.exp(-(((x - 20.7) / 6.15) ** 2))
    p[:, 1] += 1.04 * mouth * np.exp(-(((x - 10.1) / 6.95) ** 2))
    p[:, 1] += 0.85 * mouth * np.exp(-(((x + 8.8) / 7.6) ** 2))
    # The crease falls very slightly at the outer corner, with a softer
    # curvature of the lower lid below the cornea.
    upper_edge = np.exp(-(((h - upper_lid - 0.9) / 4.9) ** 2))
    p[:, 1] += 1.74 * band * ease(30, 43, x) * upper_edge
    p[:, 1] -= 0.98 * band * ease(44, 27, a) * upper_edge
    p[:, 1] -= 1.12 * band * ease(30, 43, a) * np.exp(-(((h - lower) / 2.78) ** 2))
    p[:, 2] += 1.11 * band * np.exp(-(((h - lower + 1.6) / 2.78) ** 2)) * ease(29, 40, a)
    p[:, 1] -= 0.41 * band * np.exp(-(((a - 30) / 7.1) ** 2) - ((h - lower) / 3.5) ** 2)
    # Set the alar base into the cheek. Define a separate soft groove
    # for the nostril instead of a continuous bulb beneath the bridge.
    p[:, 2] -= 0.74 * nose * np.exp(-(((h - 1495.5) / 3.0) ** 2) - ((a - 7.3) / 4.2) ** 2)
    p[:, 2] += 0.88 * nose * np.exp(-(((h - 1500.5) / 3.9) ** 2) - ((a - 7.4) / 3.7) ** 2)
    p[:, 1] += 0.91 * nose * np.exp(-(((h - 1498.0) / 4.8) ** 2) - ((a - 13.8) / 5.5) ** 2)
    p[:, 2] += 1.06 * nose * np.exp(-(((h - 1513) / 14.0) ** 2) - ((x + 2) / 5.8) ** 2)
    # The shaded cheek slopes into the side of the neck.
    p[:, 1] -= 0.88 * ease(30, 50, x) * ease(128, 67, -y) * np.exp(-(((h - 1435) / 30.0) ** 2))
    p[:, 0] -= 2.31 * ease(26, 54, x) * ease(71, 113, -y) * np.exp(-(((h - 1442) / 29.0) ** 2))
    # Trace the fitted contact of the lips, keeping the two corners at
    # different heights. The pull is shared by the surrounding muscles.
    pull = curve(
        [
            [-40, 0],
            [-26, 0],
            [-20, -0.38],
            [-14, -0.99],
            [-9, -0.75],
            [-4, -0.43],
            [0, -0.85],
            [4, -1.53],
            [8, -1.36],
            [11, -1.19],
            [14, -0.11],
            [17, 1.62],
            [20, 2.87],
            [22, 2.18],
            [24, 1.13],
            [28, 0.22],
            [36, 0],
        ],
        x,
    )[:, 0]
    p[:, 1] += pull * np.exp(-(((h - 1466) / 10.9) ** 2)) * ease(123, 139, -y)
    p[:, 2] += (
        0.77 * np.exp(-(((h - 1462) / 5.1) ** 2) - ((x + 4.5) / 11.2) ** 2) * ease(138, 152, -y)
    )
    p[:, 0] -= 15.2 * ease(-11, -65, x) * ease(1394, 1326, h) * ease(1245, 1311, h)
    # In profile the tip has a short turn beneath it. Blend the alae into
    # the cheek and soften the transition from the bridge to the eyebrows.
    p[:, 2] -= nose * (
        3.05 * np.exp(-(((h - 1516) / 11.0) ** 2) - (a / 9.0) ** 2)
        + 1.24 * np.exp(-(((h - 1500) / 8.0) ** 2) - (a / 5.1) ** 2)
        + 1.72 * np.exp(-(((h - 1499) / 8.7) ** 2) - ((a - 13.4) / 5.4) ** 2)
    )
    p[:, 1] -= 1.85 * nose * np.exp(-(((h - 1499.1) / 8.4) ** 2) - (a / 8.4) ** 2)
    p[:, 2] += 2.45 * nose * np.exp(-(((h - 1502) / 11.0) ** 2) - ((a - 20.1) / 5.4) ** 2)
    # Balance the profile of the lips against the chin. Preserve the
    # contact of the lips and the small hollow below the lower lip.
    lower_face = ease(101, 134, -y) * ease(36, 17, a)
    p[:, 2] -= lower_face * (
        2.8 * np.exp(-(((h - 1475) / 11.5) ** 2))
        + 1.38 * np.exp(-(((h - 1465) / 11.5) ** 2))
        + 2.35 * np.exp(-(((h - 1437) / 18.4) ** 2))
    )
    p[:, 2] += (
        3.94 * ease(74, 120, -y) * np.exp(-(((a - 31.0) / 12.4) ** 2) - ((h - 1455) / 27.2) ** 2)
    )
    # Fair broad areas of the jaw and the side of the neck. The lips,
    # ear, front of the chin and lower eyelid do not participate.
    below = ease(1484, 1433, h) * ease(1334, 1391, h)
    soften = below * ease(22, 45, a) * ease(-18, 42, -y)
    for _ in range(19):
        mean = np.stack([np.bincount(row, weights=c[col], minlength=len(p)) / den for c in p.T], 1)
        p += (0.61 * soften[:, None]) * (mean - p)
    # Soften the silhouette under the cheekbone and articulate the turn
    # from the corner of the jaw toward the chin.
    jaw = ease(22, 51, a) * ease(146, 92, -y) * ease(-28, 53, -y)
    p[:, 0] += (
        np.sign(x)
        * jaw
        * (
            4.1 * np.exp(-(((h - 1454.0) / 17.0) ** 2))
            - 1.8 * np.exp(-(((h - 1485.0) / 15.0) ** 2))
        )
    )
    p[:, 2] += 2.6 * jaw * np.exp(-(((h - 1453.0) / 26.0) ** 2))
    p[:, 1] += (
        1.7
        * ease(1418.0, 1431.0, h)
        * ease(1453.0, 1434.0, h)
        * ease(75, 121, -y)
        * ease(37, 17, a)
    )
    # The outer corners turn gently up into shadow. Keep both eyes
    # asymmetrical, with a shallower roll over the farther eye.
    p[:, 1] -= 0.22 * band * upper_edge * ease(-22, -35, x)
    p[:, 1] -= 0.53 * band * upper_edge * ease(30, 43, x)
    p[:, 1] += 0.17 * band * upper_edge * ease(37, 28, a)
    p[:, 2] += 0.21 * band * upper_edge * ease(31, 44, x)
    # Refine the midsagittal curve in millimetres. Keep the view from
    # Leonardo's easel registered while shaping the relief in both profiles.
    u, w = project(p).T
    height = 1045 - (p[:, 1] - 715.5) * 943 / 1431
    pigments_mm = (p - [480, 715.5, 0]) * [1, -1, 1] * 943 / 1431 + [0, 1045, 0]
    frontal = ease(71, 127, -y)

    def gauss(value, centre, radius):
        return np.exp(-0.5 * ((value - centre) / radius) ** 2)

    # Keep a small break at the root and support the full length of the
    # dorsum. Deltas in millimetres relative to the landmark-fitted cage.
    bridge = curve(
        [
            [1217, 0],
            [1222, -1.36],
            [1226, -0.82],
            [1231, -1.21],
            [1236, 0.54],
            [1239, 0.39],
            [1244, 0.37],
            [1254, -0.57],
            [1271, -1.49],
            [1282, -2.38],
            [1289, -0.39],
            [1297, 0.24],
            [1306, 0.55],
            [1332, 0.07],
            [1351, 0],
        ],
        height,
    )[:, 0]
    nose = bridge * gauss(x, 0, 8.9) * ease(113, 136, -y)
    nose -= 5.21 * gauss(a, 10.1, 4.1) * gauss(height, 1234, 10.9) * ease(109, 141, -y)
    nose += 3.65 * gauss(a, 13.1, 3.65) * gauss(height, 1230.6, 4.0) * ease(109, 141, -y)
    nose -= 1.92 * gauss(a, 6.5, 2.4) * gauss(height, 1225.1, 2.1) * ease(109, 141, -y)
    # A short philtrum, the two gently rolled edges of the lips and a
    # shallow labiomental fold. Both mouth corners recede into the cheek.
    lips = curve(
        [
            [1160, 0],
            [1174, -2.78],
            [1182, -2.47],
            [1186, -2.87],
            [1194, -3.48],
            [1198, -4.1],
            [1201, -3.88],
            [1204, -3.65],
            [1206, -3.78],
            [1209, -3.45],
            [1212, -3.43],
            [1216, -4.4],
            [1220, -5.47],
            [1224, -4.76],
            [1229, 0],
        ],
        height,
    )[:, 0]
    lips *= ease(43, 13, a) * ease(92, 138, -y)
    lips -= ease(108, 134, -y) * gauss(a, 24, 11.7) * gauss(height, 1207, 16) * 3.8
    lips -= ease(96, 132, -y) * gauss(a, 12, 7.2) * gauss(height, 1204, 7) * 2.14
    # Carry the cheek out to the temple, turn the lower jaw up to the ear.
    jaw = frontal * (
        2.3 * gauss(a, 40, 15) * gauss(h, 1513, 14) - 2.2 * gauss(a, 39, 13.5) * gauss(h, 1477, 19)
    )
    rise = ease(1401, 1429, h) * ease(1477, 1428, h) * ease(10, 51, a) * ease(36, 93, -y)
    w -= 2.25 * rise
    w -= 11.6 * ease(130, 89, -y) * ease(30, 75, -y) * gauss(h, 1427, 17)
    w -= 1.3 * gauss(height, 1238, 8) * gauss(a, 13.9, 6.3) * ease(110, 132, -y)
    nose += 0.95 * gauss(a, 0, 3.2) * gauss(height, 1228, 5) * ease(129, 148, -y)
    nose -= 1.1 * gauss(a, 16.1, 2.2) * gauss(height, 1233, 5) * ease(100, 132, -y)
    jaw -= 1.52 * gauss(x, 32, 18) * gauss(h, 1505, 14) * frontal
    jaw -= 1.22 * gauss(a, 16, 9) * gauss(height, 1214, 7) * frontal
    w -= 2.62 * gauss(height, 1232, 7) * gauss(x, 0, 9) * ease(129, 155, -y)
    u -= 2.2 * ease(-23, -56, x) * gauss(h, 1442, 22) * ease(60, 92, -y)
    u += 1.3 * ease(26, 53, x) * gauss(h, 1440, 22) * ease(60, 99, -y)
    p = lift(u, w, p[:, 2] + (nose + lips + jaw) * 1.54)
    fair = frontal * (
        0.41 * gauss(height, 1238, 13) * gauss(a, 10, 10)
        + 0.65 * gauss(height, 1209, 20) * gauss(a, 26, 13)
    )
    for _ in range(10):
        mean = np.stack([np.bincount(row, weights=c[col], minlength=len(p)) / den for c in p.T], 1)
        p += fair[:, None] * (mean - p)
    # Blend from the painted landmarks to the full volume of the
    # mandible, which turns away from the easel behind the chin.
    side = 0.945 * x - 1.2
    depth = (-y - 48) * 0.975 - 2.0
    level = h - 257.0 + 5.2 * gauss(h, 1421, 18)
    target = np.column_stack(
        (
            474.5 + 1.5175 * (side * 0.968 - depth * 0.25),
            715.5 + 1.5175 * (1045.0 - level),
            64 + 1.5175 * (depth * 0.968 + side * 0.25),
        )
    )
    mask = ease(1506, 1450, h) * ease(1368, 1425, h) * ease(8, 37, a) * ease(5, 62, -y)
    mask *= 1.0 - ease(1452, 1467, h) * ease(32, 20, a)
    p += (target - p) * mask[:, None] * 0.89
    softness = ease(1497, 1459, h) * ease(1356, 1403, h) * ease(9, 27, a) * ease(12, 87, -y)
    softness *= 1 - 0.92 * gauss(h, 1466, 10) * ease(32, 21, a)
    for _ in range(25):
        mean = np.stack([np.bincount(row, weights=c[col], minlength=len(p)) / den for c in p.T], 1)
        p += (mean - p) * softness[:, None] * 0.68
    # Let the bridge turn into the tip, then roll back into the upper
    # lip. Maintain separate alar wings and fill the hollow beside them.
    u, w = project(p).T
    level = 1045 - (p[:, 1] - 715.5) * 943 / 1431
    ridge = curve(
        [
            [1210, 0.0],
            [1216, -1.37],
            [1220, -2.25],
            [1223, -2.11],
            [1227, -1.85],
            [1230, -1.42],
            [1234, -0.26],
            [1237, -0.52],
            [1241, -1.44],
            [1249, -1.2],
            [1259, -0.84],
            [1271, -1.47],
            [1282, -0.59],
            [1292, 0.25],
            [1308, 0.0],
        ],
        level,
    )[:, 0]
    relief = ridge * gauss(x, 0, 8.8) * ease(107, 135, -y)
    relief += 1.75 * gauss(a, 10, 5) * gauss(level, 1224, 4.1)
    relief += 1.9 * gauss(a, 16, 8) * gauss(level, 1218, 9.2)
    relief -= 1.16 * gauss(a, 12, 6) * gauss(level, 1234, 5)
    # Give each alar rim its own curved undercut. Lift the base of
    # the columella gently clear of the philtrum.
    relief -= 1.47 * gauss(a, 17.5, 1.97) * gauss(h, 1500, 5)
    relief -= 1.34 * gauss(a, 8.8, 2.62) * gauss(h, 1497, 1.56)
    w -= 3.4 * gauss(a, 0, 8) * gauss(level, 1222, 6) * ease(107, 138, -y)
    # Recede from lower lip to chin. Reconnect the soft mass under
    # the cheek to the side plane of the mandible.
    relief -= 1.28 * gauss(a, 0, 11) * gauss(level, 1204, 4.2)
    relief -= 2.41 * gauss(a, 0, 19) * gauss(level, 1183, 11)
    relief += 1.6 * gauss(a, 28, 12) * gauss(level, 1207, 16)
    relief -= 3.5 * gauss(x, 31, 13) * gauss(level, 1243, 12)
    relief += 0.72 * gauss(a, 7, 6) * gauss(level, 1209, 3.2)
    relief -= 1.05 * gauss(x, 0, 10) * gauss(level, 1215, 3.8)
    # Soften the change in plane at the jaw angle under the cheekbone.
    u += np.sign(x) * 3.12 * gauss(a, 43, 14) * gauss(level, 1201, 18) * ease(40, 84, -y)
    w -= 1.86 * gauss(level, 1174, 14) * ease(9, 36, a) * ease(25, 82, -y)
    p = lift(u, w, p[:, 2] + relief * frontal * (1431 / 943))
    blend = ease(1500, 1477, h) * ease(1421, 1447, h) * ease(10, 35, a) * ease(34, 90, -y)
    for _ in range(16):
        mean = np.stack([np.bincount(row, weights=c[col], minlength=len(p)) / den for c in p.T], 1)
        p += (mean - p) * blend[:, None] * 0.52
    # The neutral cage pinches closed behind each eye. Smooth its inner
    # return only. The eyelids and visible part of the cornea stay fixed.
    socket = (
        ease(114, 108, -y)
        * ease(94, 104, -y)
        * ease(13, 5, abs(a - 32))
        * ease(12, 5, abs(h - 1534.5))
    )
    for _ in range(36):
        mean = np.stack([np.bincount(row, weights=c[col], minlength=len(p)) / den for c in p.T], 1)
        p += (mean - p) * socket[:, None] * 0.77
    obj = part("Visage • head and neck", p, f, "Carnation", flesh(v))
    closed, bow = blink(p, v)
    expression(obj, "Blink", closed)
    expression(obj, "LidArc", bow)
    smile(obj, p, v)
    for sign in [-1, 1]:
        eyes(sign)
    sphere, fs = globe((0, -123.5, 1466.4), (25.7, 5.3, 4.7), 48, 28)
    lips = fit_face(sphere)
    inner = part("Lèvres • inner shadow", lips, fs, "Carnation", [109, 61, 29])
    smile(inner, lips, sphere)
    return obj, (p, f), pigments_mm


def hair(head):
    from mathutils.bvhtree import BVHTree

    # The hair follows the real scalp. The front
    # opens at the hairline. The reverse continues uninterrupted to the nape.
    # Columns are height, centre, both radii and depth.
    profile = [
        [154, 474, 3, 4, 52],
        [156, 474, 22, 26, 53],
        [162, 476, 50, 57, 53],
        [179, 478, 85, 99, 56],
        [206, 480, 114, 139, 58],
        [225, 478, 128, 155, 59],
        [244, 478, 139, 169, 60],
        [275, 474, 150, 177, 57],
        [311, 473, 160, 183, 52],
        [344, 475, 166, 187, 51],
        [377, 473, 170, 187, 46],
        [416, 476, 176, 190, 40],
        [457, 481, 180, 189, 34],
        [492, 486, 182, 177, 26],
        [533, 490, 172, 168, 20],
        [574, 495, 172, 177, 12],
        [615, 500, 179, 189, 6],
        [659, 503, 197, 201, 3],
        [700, 505, 211, 209, -3],
        [750, 504, 209, 217, -14],
    ]
    # Follow each meridian from crown to hairline and then return
    # underneath the hair. A round, closed rim replaces the old side join.
    # Adapt the meridians at the temples where a tiny change in angle
    # can move the rim from the brow all the way past the ear.
    rim = [
        [-np.pi, 732],
        [-2.7, 716],
        [-2.1, 712],
        [-1.64, 709],
        [-1.4, 671],
        [-1.04, 645],
        [-1.01, 516],
        [-1.005, 420],
        [-1.001, 334],
        [-0.918, 271],
        [-0.837, 248],
        [-0.677, 236],
        [-0.42, 229],
        [-0.254, 229],
        [0.06, 239],
        [0.164, 249],
        [0.284, 258],
        [0.390, 288],
        [0.417, 350],
        [0.452, 404],
        [0.513, 493],
        [0.608, 638],
        [0.74, 705],
        [1.06, 682],
        [1.28, 664],
        [1.58, 663],
        [1.91, 669],
        [2.3, 686],
        [2.69, 709],
        [np.pi, 732],
    ]
    meridians = []
    for (a0, y0), (a1, y1) in pairwise(rim):
        count = int(np.ceil(max((a1 - a0) / 0.038, abs(y1 - y0) / 15)))
        meridians.extend(np.linspace(a0, a1, count, endpoint=False))
    rows, cols = 56, len(meridians)
    a = np.array(meridians)[None, :]
    limit = curve(rim, a)[:, :, 0]
    limit += (1.14 * np.sin(14 * a) + 0.56 * np.cos(33 * a)) * ease(344, 231, limit)
    limit += ease(545, 675, limit) * (15 * np.sin(8 * a + 0.7) + 9 * np.sin(15 * a))
    # Use the same spacing over the skull and finer sampling around the rim.
    f = np.linspace(0.004, 1, rows)[:, None]
    yy = 154 + (limit - 154) * f**1.62
    cx, rx, rz, cz = curve(profile, yy).transpose(2, 0, 1)
    # One continuous front arc, including the part which extends past
    # the skull at the temples. A forehead ray can miss the head here.
    brow = curve(
        [
            [154, 4],
            [162, 54],
            [179, 84],
            [195, 99],
            [215, 115],
            [238, 129],
            [267, 145],
            [295, 164],
            [336, 183],
            [377, 187],
        ],
        yy,
    )[..., 0]
    rz += (brow - rz) * ease(-0.42, 0.47, np.cos(a)) * ease(377, 306, yy)
    flow = ease(237, 580, yy)
    theta = a + 0.056 * flow * np.sin(yy * 0.039 + 3 * a) + 0.018 * np.sin(a * 5 + yy * 0.016)
    rib = 1.05 * np.cos(19 * theta) + 0.46 * np.sin(32 * theta) + 0.26 * np.cos(43 * theta)
    ridge = (1.7 + flow * 4.1) * ease(164, 355, yy) * rib
    dx = (rx + ridge) * np.sin(a) + flow * 5 * np.sin(yy * 0.046 + a * 3)
    dx -= ease(66, 174, dx) * ease(247, 434, yy) * 15.5
    dz = (rz + ridge) * np.cos(a) + flow * 6 * np.sin(a * 6 + yy * 0.034)
    dz -= ease(579, 719, yy) * ease(-0.02, -0.75, np.cos(a)) * 24
    dz -= ease(400, 577, yy) * ease(-0.49, -1.22, np.sin(a)) * ease(0, 100, dz) * 55
    dz += ease(398, 610, yy) * ease(0.3, 0.76, np.sin(a)) * ease(0, 90, dz) * 34
    # Widen the part above the temples and turn the veil inward at the jaw.
    opening = ease(175, 277, yy) * ease(432, 353, yy) * ease(64, 146, cz + dz)
    dx += opening * (17 * ease(0, 62, dx) - 7 * ease(-30, -97, dx))
    dx += 4 * ease(371, 471, yy) * ease(696, 533, yy) * ease(-40, -103, dx)
    dx -= 6.9 * ease(379, 494, yy) * ease(666, 516, yy) * ease(14, 67, dx) * ease(148, 227, cz + dz)
    dx += (
        12.2
        * ease(-19, -125, dx)
        * ease(369, 532, yy)
        * ease(768, 604, yy)
        * ease(41, 119, dz + cz)
    )
    # The left bunch is tucked back beside the far eye.
    dx += 5.9 * ease(-92, -166, dx) * np.exp(-(((yy - 333.0) / 62.0) ** 2))
    dx += 7.3 * ease(12, 68, dx) * np.exp(-(((yy - 564) / 69) ** 2)) * ease(52, 141, cz + dz)
    # Tailor the lower waves over the outer shoulder.
    dx += np.sign(dx) * ease(532, 667, yy) * ease(90, 145, abs(dx)) * 21
    # The crown slopes into the veil on the near side. The far
    # temple tucks inward to reveal the shaded corner of the eye.
    dx += ease(90, 148, dx) * (
        9.7 * np.exp(-(((yy - 422.0) / 119.0) ** 2)) + 5.3 * np.exp(-(((yy - 257.0) / 66.0) ** 2))
    )
    dx += ease(-92, -143, dx) * (
        8.2 * np.exp(-(((yy - 375.0) / 37.0) ** 2)) + 4.6 * np.exp(-(((yy - 235.0) / 26.0) ** 2))
    )
    dx += 11.7 * ease(4, 61, dx) * ease(395, 555, yy) * ease(784, 689, yy) * ease(39, 132, cz + dz)
    # A narrow silk edge falls with the far cheek, then turns
    # towards the neck. Open the inner edge around the near temple.
    dx += 5.5 * np.exp(-(((yy - 366) / 62) ** 2)) * ease(-52, -118, dx) * ease(72, 125, cz + dz)
    dx += 2.1 * np.exp(-(((yy - 362) / 81) ** 2)) * ease(21, 84, dx) * ease(63, 133, cz + dz)
    dx += 3.5 * ease(-81, -158, dx) * ease(342, 477, yy) * ease(632, 543, yy)
    dx -= ease(-87, -144, dx) * (
        -4.8 * np.exp(-(((yy - 268) / 26) ** 2)) + 5.6 * np.exp(-(((yy - 570) / 64) ** 2))
    )
    dx -= 3.2 * ease(100, 152, dx) * np.exp(-(((yy - 327) / 91) ** 2))
    dx += ease(-78, -125, dx) * (
        2.8 * np.exp(-(((yy - 249) / 25) ** 2)) - 6.1 * np.exp(-(((yy - 317) / 24) ** 2))
    )
    dx -= 7.9 * ease(-92, -161, dx) * np.exp(-(((yy - 545) / 54) ** 2))
    # Soften the wave above the near temple.
    dx -= 4.75 * ease(72, 154, dx) * np.exp(-(((yy - 350) / 30) ** 2))
    # Cover the bend from the nape to the farther shoulder. The torso
    # turns under this side of the veil while the head remains upright.
    back = ease(-0.28, -0.57, np.cos(a)) * ease(-0.86, -0.61, np.cos(a))
    dz -= 26.8 * back * ease(-51, -127, dx) * ease(504, 639, yy)
    # Clear the high point of the far shoulder, under the silk.
    shoulder = np.exp(-(((yy - 614) / 46) ** 2) - ((a + 2.16) / 0.39) ** 2)
    dx -= 7.5 * shoulder
    dz -= 7.1 * shoulder
    # Seat the hairline on the actual brow and temples. Solve against the
    # sculpt rather than letting the rounded lip hang above the forehead.
    skull = BVHTree.FromPolygons(head[0].tolist(), head[1])
    fit = ease(316, 265, yy) * ease(117, 158, cz + dz) * ease(174, 230, yy)
    for j, i in zip(*np.where(fit > 0.001), strict=True):
        hit = skull.ray_cast(
            (float(cx[j, i] + dx[j, i]), float(yy[j, i]), 310.0), (0.0, 0.0, -1.0)
        )[0]
        if hit is not None:
            cushion = min(10, 1.1 + 0.15 * (limit[0, i] - yy[j, i]))
            diff = hit.z + cushion - (cz[j, i] + dz[j, i])
            dz[j, i] += fit[j, i] * ease(28, 9, -diff) * np.clip(diff, -11.0, 14.0)
    # Smooth the ridges left by the changing slope between the forehead
    # and the temples without pulling back the hairline.
    for _ in range(4):
        smoothed = np.zeros_like(dz)
        for i in range(cols):
            for j in [(i - 1) % cols, (i + 1) % cols]:
                smoothed[:, i] += np.interp(yy[:, i], yy[:, j], dz[:, j]) * 0.5
        dz += (smoothed - dz) * ease(337, 248, yy) * ease(73, 127, cz + dz) * 0.61
    # An inner layer and three bevels turn the edge into the scalp.
    skin_width = 18 + ease(232, 437, yy) * 19 + flow * 18
    normal = unit(np.stack((np.sin(a) * rx, -ease(320, 165, yy) * 108, np.cos(a) * rz), -1))
    outer = np.stack((cx + dx, yy, cz + dz), axis=-1)
    # Fade the inner offset close to the pole to avoid crossing meridians.
    inner = outer - normal * (skin_width * ease(154, 185, yy))[..., None]
    inner[:, :, 1] += ease(191, 154, yy) * 11
    outer[-1, :, 1] -= 2
    inner[-1, :, 1] -= 2
    rolls = []
    for t in (0.14, 0.47, 0.82):
        r = outer[-1] * (1 - t) + inner[-1] * t
        r[:, 1] += (4 + ease(260, 595, limit.ravel()) * 11) * np.sin(np.pi * t)
        rolls.append(r[None])
    # The inside is hidden. Keep its silhouette but use fewer rings.
    pts = np.concatenate([outer, *rolls, inner[-1:28:-2], inner[27:0:-3], inner[:1]], axis=0)
    p, faces = rings(pts)

    def finish(p, n):
        x, y, z = p.T
        a = np.arctan2(x - 482, 50 - z)
        tone = 0.9 + 0.11 * np.cos(a * 21 + y * 0.05) + 0.09 * ease(677, 344, y)
        tone *= 0.80 + 0.20 * ease(-1, 1, -n[:, 1])
        # Warm reflected light where fine roots meet the forehead.
        roots = ease(307, 237, y) * ease(104, 164, z)
        brow = np.flatnonzero(roots > 0)
        depth = np.array([skull.find_nearest(p[i])[3] for i in brow])
        roots[brow] *= ease(10.5, 0, depth)
        return mix(tint([53, 26, 23], tone), [162, 96, 37], 0.74 * roots)

    veil(outer, a)
    ringlets(outer, a.ravel(), skull)
    return part("Coiffure • crown and mantle", p, faces, "Chevelure", finish)


def veil(outer, angles):
    # A single sheer silk layer, cut low across the temples. Its hem
    # hangs free below the hair at the nape. No portrait data or image.
    a = angles
    t = np.linspace(0, 1, len(outer))[:, None]
    y = outer[:, :, 1]
    lin = np.sin(a)
    depth = np.cos(a)
    fall = ease(267, 622, y)
    outward = unit(np.stack(np.broadcast_arrays(lin, -1.5 * ease(311, 169, y), depth), -1))
    trough = np.sin(17 * a + 0.52 * np.cos(7 * a) + 0.006 * y)
    hem = ease(0.65, 1.0, t) * ease(373, 619, y)
    relief = 2.4 + fall * (10 + 4.5 * trough) + hem * 8.3
    gauze = outer + relief[..., None] * outward
    gauze[:, :, 1] += hem * (66.0 + 17 * np.sin(6 * a + 0.3))
    gauze[:, :, 2] += hem * ease(-0.41, 0.34, depth) * 16
    # Gather the sheer edge into the near curls as it drops to the shoulder.
    near = ease(0.3, 0.64, lin) * ease(0.06, 0.59, depth)
    gauze[:, :, 2] -= near * (12 * ease(362, 492, y) + 14 * hem)
    gauze[:, :, 1] += ease(0.91, 1, t) * ease(287, 212, y) * 4.0
    p, f = rings(np.concatenate((gauze[::2], gauze[-1:])), False)
    part("Voile • transparent silk", p, f, "Voile", [54, 28, 21])


def meridian(angles, a):
    phi = (a + np.pi) % (2 * np.pi) - np.pi
    return np.interp(phi, np.r_[angles, np.pi], np.arange(len(angles) + 1))


def comb(surface, angles, lock, skull):
    """Comb fine, tapered locks from a part over the crown to the temples."""
    rng = np.random.default_rng(1483)
    ncols = surface.shape[1]

    # Locate a sample on the meridians of the actual sculpted scalp.
    def on_scalp(a, y):
        x = meridian(angles, a)
        low = int(np.floor(x))
        off = x - low
        pos = np.zeros(3)
        for col, w in ((low, 1 - off), (low + 1, off)):
            profile = surface[:, col % ncols]
            bottom = profile[-1, 1]
            hy = min(y, bottom - 0.38)
            pos += np.array([np.interp(hy, profile[:, 1], profile[:, j]) for j in range(3)]) * w
        return pos

    up = np.array([0.0, -1.0, 0.0])
    gaze = np.array([-0.291, 0.0, 0.957])
    for sign in [-1, 1]:
        for i in range(55):
            # The middle part runs over the crown. Forward strands comb
            # outward from the hairline, then turn down alongside the ear.
            u = (i + rng.uniform(-0.41, 0.41)) / 54
            b = 1.011 - 2.513 * u
            root = up * np.cos(b) + gaze * np.sin(b)
            a = (-0.775 if sign < 0 else 0.378) + sign * (2.438 * u + 0.09 * np.sin(4 * u))
            down = 0.38 + 0.55 * u + 0.31 * rng.random()
            last = unit(np.array([np.sin(a), down, np.cos(a)]))
            t = np.linspace(0, 1, 30)
            scale = np.sin(t * np.pi)
            d = unit(
                (1.0 - t[:, None]) * root
                + t[:, None] * last
                + scale[:, None] * (0.18 + 0.29 * u) * up
            )
            phi = np.arctan2(d[:, 0], d[:, 2])
            phi += 0.063 * np.sin(t * 8.0 + 2 * b) * scale + 0.018 * np.sin(16 * t + 2 * i)
            y = 334 + 180 * d[:, 1]
            path = np.array([on_scalp(a1, h) for a1, h in zip(phi, y, strict=True)])
            n = unit(path - [475, 334, 49])
            # Smooth the trajectories on each patch of hair. Let the
            # strands descend into the larger waves near their ends.
            for _ in range(3):
                path[1:-1] = 0.24 * (path[2:] + path[:-2]) + 0.52 * path[1:-1]
            r = 1.49 + 2.88 * rng.random()
            off = (0.29 + 0.35 * rng.random()) * np.sin(np.pi * t) ** 0.37 * r
            off -= 2 * ease(0.703, 1, t) + 1.27 * ease(0.1, 0, t)
            path += off[:, None] * n
            bright = 0.81 + 0.48 * rng.random() if i % 2 else 0.72 + 0.43 * rng.random()
            lock(path, r, n, i * 0.33, bright, 0.34, True)
        # A row of tiny, feathered hairs grows from the forehead itself.
        # Trace the roots against the head, following the hairline near
        # the part. Then let the strands disappear into the crown.
        for i in range(83):
            t = np.linspace(0, 1, 9)
            a = -0.25 + sign * (0.008 + 0.594 * (i + rng.uniform(-0.43, 0.43)) / 82)
            phi = a + sign * (0.054 + 0.184 * rng.random()) * t
            u = meridian(angles, a)
            start = np.interp(u, np.arange(ncols), surface[-1, :, 1])
            wisps = rng.uniform(4.1, 10.1) + 1.9 * np.cos(i * 0.211)
            h = (
                start
                + wisps
                - t * (wisps + 12.4 + rng.random() * 14)
                + 0.7 * np.sin(10 * t + 3 * a)
            )
            path = np.array([on_scalp(an, v) for an, v in zip(phi, h, strict=True)])
            path[:, 1] = h
            for j, p in enumerate(path):
                q = skull.ray_cast((p[0], p[1], 317.0), (0.0, 0.0, -1.0))[0]
                if q is not None:
                    p[2] = max(p[2] if h[j] < start else q.z, q.z + 0.38)
            path[:, 2] += -0.68 + 1.42 * ease(0, 0.19, t) - 3.6 * ease(0.55, 1, t)
            for _ in range(2):
                path[1:-1] = 0.27 * (path[2:] + path[:-2]) + 0.46 * path[1:-1]
            lock(
                path,
                0.134 + 0.216 * rng.random(),
                [0, 0, 1],
                i,
                1.28 + 0.67 * rng.random(),
                0.42,
                True,
            )


def ringlets(surface, angles, skull):
    # Grow curved locks out of the scalp. Vary both the radius and the
    # transverse waves. Round profiles catch the terrace light from either side.
    vertices = []
    faces = []
    tones = []
    fibre = []

    def lock(path, width, reference, seed, highlight, flat=0.6, comb=False):
        # Keep each centreline intact. Thin flyaways need a smaller
        # cross section than the curls framing the face.
        sides = 4 if comb or width < 2.7 else 7
        a = np.linspace(0, 2 * np.pi, sides, endpoint=False)[None, :]
        t = np.linspace(0, 1, len(path))[:, None]
        tang = unit(np.gradient(path, axis=0))
        side = unit(np.cross(tang, reference))
        normal = unit(np.cross(side, tang))
        r = (
            width
            * (0.035 + 0.965 * ease(0, 0.113 if comb else 0.33, t))
            * (1 - 0.971 * ease(0.65 if not comb else 0.71, 1, t))
        )
        wave = a + 0.46 * np.sin(8 * t + seed) + 0.52 * t
        r = r * (0.93 + 0.09 * np.cos(wave * 3) + 0.04 * np.sin(seed + 33 * t))
        out = (
            path[:, None]
            + side[:, None] * (np.cos(a) * r)[..., None]
            + normal[:, None] * (np.sin(a) * r * flat)[..., None]
        )
        p, f = rings(out)
        start = sum(len(v) for v in vertices)
        vertices.append(p)
        # Distance across the bundle in brush-width units. This is a
        # scalar carried by the geometry, with no sampled image.
        fibre.append(
            (
                (np.cos(a) * width + 0.163 * np.sin(3 * a + seed) + 0.35 * np.sin(t * 12 + seed))
                * (0.88 + 0.12 * ease(0.6, 0.2, t))
                + 4 * seed
            ).ravel()
        )
        faces.extend([[start + v for v in poly] for poly in f])
        power = 0.49 + 0.121 * np.sin(a) + 0.056 * np.cos(wave * 3) + 0.068 * np.sin(15 * t + seed)
        power *= highlight * (0.8 + 0.20 * ease(0, 0.28, t))
        tones.append(tint([91, 46, 26], (power + 0.08).ravel()))

    comb(surface, angles, lock, skull)
    for i in range(47):
        a = 0.72 + i * (2 * np.pi - 1.79) / 46
        col = round(meridian(angles, a)) % surface.shape[1]
        vtx = surface[:, col]
        start = 213 + 36 * np.cos(i * 3.12)
        theta = np.array([np.sin(a), 0, np.cos(a)])
        across = np.array([np.cos(a), 0, -np.sin(a)])
        back = ease(-0.15, -0.81, theta[2])
        stop = vtx[-1, 1] + 28 + back * 42 + 29 * np.sin(i * 1.78)
        samples = np.linspace(start, stop, 44)
        path = curve(vtx[:, [1, 0, 1, 2]], samples)
        path[:, 1] = samples
        wave = np.sin((samples - 395) * (0.043 + 0.006 * np.sin(i)) + i * 1.23)
        curl = ease(260, 583, samples)
        off = -3 + (0.52 + 0.48 * np.sin(i * 3.609)) * 6 + curl * 2.5
        off += np.cos(samples * 0.06 + i * 1.67) * curl * 4.3
        off -= 8 * (1 - ease(218, 379, samples))
        # The nape follows the tilt of the shoulder instead of fanning out.
        off -= ease(547, 771, samples) * back * 4.7
        path += theta[None, :] * off[:, None]
        path += across[None, :] * (wave * (2 + curl * 7) + 5 * np.sin(i + samples * 0.02))[:, None]
        width = 8.5 + 3.25 * np.sin(i * 3.6) + back * 1.14
        lock(path, width, theta, i, 0.94 + 0.31 * np.sin(1.431 * i), 0.48)
        # Finer strands break up the edge of the larger waves.
        if i % 3 != 1:
            lock(path[3:] + theta[None] * 4.1 + across[None] * 4.2, 2.0, theta, i + 0.31, 1.22)
        if i % 2 == 0:
            offset = 7 * np.sin(samples * 0.088 + 0.29 * i) + 3.3 * np.sin(samples * 0.13 + i)
            accent = path + theta[None] * 3.85 + across[None] * offset[:, None]
            lock(accent[4:], 1.28 + 0.4 * np.cos(i), theta, i + 0.11, 1.33, 0.59, True)
    # Front tendrils lie over the garment. Vary the length of the two sides
    # to keep the three-quarter pose of the original panel.
    for sign in [-1, 1]:
        guides = (
            [
                [226, 382, 147],
                [285, 348, 154],
                [339, 338, 158],
                [421, 334, 152],
                [482, 348, 143],
                [526, 351, 132],
                [568, 371, 132],
                [612, 361, 122],
                [651, 343, 115],
                [695, 331, 107],
                [756, 311, 119],
            ]
            if sign < 0
            else [
                [227, 495, 164],
                [272, 536, 186],
                [321, 545, 192],
                [408, 554, 189],
                [489, 544, 181],
                [576, 560, 183],
                [636, 574, 171],
                [714, 560, 189],
                [758, 638, 182],
            ]
        )
        for i in range(9):
            stop = (744 if sign < 0 else 716) + 30 * np.cos(i * 2.7) - i * 4
            y = np.linspace(233 + i * 7, stop, 52)
            x, z = curve(guides, y, False).T
            c = ease(317, 547, y)
            # Curl further from the part. The two sides vary in depth,
            # taper and phase so there is no repeating scalloped outline.
            wave = 0.054 * y + 0.73 * i + sign * 0.66 * np.sin(0.033 * y + i)
            x += sign * (i * 4.67 + np.sin(wave) * (3.84 + 8.7 * c))
            x += 1.9 * np.cos(wave * 2.3) * ease(316, 418, y)
            z += -2 - i * 1.2 + np.sin(y * 0.051 + 1.3 * i) * c * 11
            x += (sign * 10.9 if sign > 0 else 2.1) * ease(270, 346, y) * ease(443, 355, y)
            if sign < 0:
                x += (1.5 + 0.88 * i) * np.exp(-(((y - 345.0) / 43.0) ** 2))
            if sign > 0:
                x += (13 + 3 * np.cos(i)) * ease(390, 558, y) * ease(775, 680, y)
                x += (19.4 + 1.07 * i) * ease(517, 624, y) * ease(748, 679, y)
                # The far curl passes behind the jaw even at the widest turn.
                z -= 12.6 * ease(2, 0, i) * ease(431, 512, y) * ease(631, 559, y)
            x += (6.1 if sign < 0 else 3.4) * np.exp(-(((y - 373.0) / 78.0) ** 2))
            if sign < 0:
                x += (21.7 - 1.16 * i) * ease(468, 538, y) * ease(665, 565, y)
                x += (20.3 - 0.66 * i) * ease(582, 658, y) * ease(761, 716, y)
                # Draw the ends in against the sloping collar. Only the
                # tips reach the binding, with the curls above hanging free.
                z += (0.29 * (x - 335) + 3.0 * np.cos(wave)) * ease(525, 696, y)
                # Anchor the roots at the temple.
                x += ease(370, 274, y) * i * 1.76 + 7.6 * ease(224, 274, y) * ease(319, 280, y)
                z -= ease(376, 253, y) * i * 1.7
                x += 4.9 * ease(293, 414, y) * ease(666, 489, y)
                z += 7.6 * ease(290, 376, y) * ease(537, 441, y)
                z -= (11.2 + 0.91 * i) * ease(295, 351, y) * ease(539, 445, y)
                x += (4.5 - 0.62 * i) * ease(364, 440, y) * ease(551, 476, y)
                # The wisp curves back to the collar instead of hanging
                # straight down in front of it when seen in profile.
                end = ease(595, stop, y)
                x += end * (4.3 * np.sin(0.096 * y + i) + 2.4 * np.cos(0.17 * y))
                z += end * (-14 + 0.19 * (y - 701) + 2 * np.sin(wave))
            lock(
                np.column_stack((x, y, z)),
                [2.4, 7, 10, 4, 5.4, 12, 4, 8, 2][i],
                [0, 0, 1],
                i + 0.34,
                (1.27 if sign < 0 else 0.96) + 0.28 * np.cos(i * 2.75),
            )
            # Keep the inner flyaways inside the fall at the jaw. A curl
            # crossing this silhouette looks attached to the chin in profile.
            tuck = ease(369, 482, y) * ease(692, 590, y)
            if i % 2 == 0:
                small = (
                    x
                    + sign * (8 * np.sin(y * 0.029 + i * 0.5) - 5 + 10 * tuck)
                    + 4 * np.sin(y * (0.074 - 0.003 * i))
                )
                accent = z + 12 + 9 * np.sin(y * 0.06 + i) - 22 * tuck
                lock(np.column_stack((small, y, accent)), 0.62, [0, 0, 1], i + 0.16, 1.43)
            if i % 3 != 2:
                fine_x = x + sign * (8 * tuck - 6) + np.sin(y * 0.15 + i) * 1.6
                fine_z = z + 6.7 + 4.1 * np.sin(0.09 * y + 2 * i) - 13 * tuck
                lock(np.column_stack((fine_x, y, fine_z)), 0.81, [0, 0, 1], i + 0.8, 1.47)
    # A separate fall of hair lies behind the turn of the jaw and settles
    # over the left shoulder. It is rooted above the ear and follows the
    # curved neckline instead of tracing the outer contour of the dress.
    nape = [
        [310, 351, 81],
        [380, 354, 93],
        [441, 376, 104],
        [487, 403, 108],
        [518, 414, 102],
        [550, 426, 97],
        [572, 432, 90],
        [598, 419, 94],
        [639, 392, 91],
        [688, 362, 95],
        [721, 347, 99],
    ]
    for i in range(10):
        y = np.linspace(310 + 4 * i, 695 - 29 * np.cos(3.4 * i), 48)
        x, z = curve(nape, y).T
        flow = ease(342, 504, y)
        sway = np.sin(0.041 * y + 1.52 * i)
        x += (
            4.1 * sway * flow
            - 4.65 * i
            - 21 * ease(555, 632, y) * ease(714, 636, y)
            + 2.8 * np.sin(0.072 * y + i)
        )
        z += 1.6 * i + sway * 4.2 + 2.0 * np.cos(0.09 * y + i)
        lock(
            np.column_stack((x, y, z)),
            6.1 + 1.3 * np.cos(i),
            [0, 0, 1],
            i + 0.47,
            0.76 + 0.13 * np.cos(4 * i),
            0.66,
        )
        lock(
            np.column_stack((x + 3.7 + np.sin(0.09 * y + 2 * i) * 2, y, z + 6.7)),
            0.98,
            [0, 0, 1],
            i + 0.21,
            1.34,
            0.52,
            True,
        )
    # A short lock folds behind the cheek. It runs back from the
    # temple to the hollow below the ear, then rests on the shoulder.
    for i in range(7):
        y = np.linspace(361 + 5.7 * i, 683 + 16 * np.cos(2.43 * i), 43)
        wave = np.cos(0.052 * y + 0.82 * i)
        x, z = curve(
            [[354, 344, 109], [439, 340, 113], [517, 351, 112], [599, 356, 100], [684, 321, 72]], y
        ).T
        x += 5.1 * wave - i * 3.7
        z += (8.6 - 1.53 * i) * np.sin(0.043 * y + 1.17 * i) + 1.4 * i
        lock(
            np.column_stack((x, y, z)),
            8.1 + 1.32 * np.sin(i * 1.72),
            [0, 0, 1],
            i + 0.12,
            0.81 + 0.17 * np.sin(i),
            0.68,
        )
    # Loose curls close the hollow just below the far ear. They start
    # behind the tendrils and turn back towards the nape at the collar.
    for i in range(8):
        t = np.linspace(0, 1, 49)
        y = 353.0 + i * 4.1 + (292.0 + 17.0 * np.cos(i * 2.2)) * t
        curl = 5.1 * np.sin(0.038 * y + 1.6 * i) + 2 * np.cos(0.101 * y + 0.45 * i)
        x = 329.0 + 5.2 * i + curl + 14.4 * ease(396, 481, y) - 25 * ease(541, 621, y)
        z = 124.0 + 6 * np.cos(0.06 * y + 0.61 * i) - i * 3.9 + 19 * t
        z -= (i * 5.5 + 15.5) * ease(434, 540, y)
        x -= 3.2 * i * ease(459, 576, y)
        # Turn the outer tips back into the fall as they reach the collar.
        turn = ease(502, 633, y) * ease(4, 0, i)
        x += 10 * turn
        z -= 18 * turn
        path = np.column_stack((x, y, z))
        lock(path, 9.6 + 1.27 * np.cos(i), [0, 0, 1], i + 0.23, 0.86 + 0.11 * np.sin(i), 0.68)
    # Turn the underside of the lock back under the fall. Its centre
    # stays behind the tapered strands as the shoulder rises and falls.
    for i in range(4):
        y = np.linspace(458 + 5 * i, 685 + 12 * np.cos(2 * i), 31)
        x = 349 + i * 6.4 + 11 * np.sin(0.034 * y + 0.42 * i) - 24 * ease(573, 683, y)
        z = 93 + i * 3.6 + 5.1 * np.sin(0.05 * y + i) - 7 * ease(611, 681, y)
        lock(np.column_stack((x, y, z)), 9.4, [0, 0, 1], i + 0.36, 0.81, 0.84)
    # Light catches small wisps where the veil falls over the clavicle.
    for side in (-1, 1):
        for i in range(16):
            t = np.linspace(0.0, 1.0, 40)
            drift = ease(0.12, 0.95, t)
            y = 435 + i * 3.2 + (268.0 + 26 * np.cos(i * 3.31)) * t
            curl = (
                np.sin((0.061 + 0.008 * np.sin(i)) * y + 0.783 * i)
                + 0.57 * np.cos(0.039 * y + 1.93 * i)
                + 0.19 * np.sin(0.134 * y + i)
            )
            if side < 0:
                x = 347.0 - i * 1.83 + 33.0 * np.sin(t * 2.43) + 3.6 * curl - 44 * drift
                z = 120.0 - 2.64 * i + 4 * curl + drift * 2.1 * i
            else:
                x = 578.0 + 3.46 * i + (4.2 + 4.4 * t) * curl - 20.4 * t
                z = 178.0 + 1.14 * i + 4.8 * curl + 7 * drift - 24 * ease(716, 762, y)
                x += 6 * ease(684, 546, y)
                z -= (14 + i * 0.43) * ease(691, 590, y)
            lock(
                np.column_stack((x, y, z)),
                0.84 + 0.4 * np.sin(i * 0.78),
                [0, 0, 1],
                i + 0.67,
                1.31 + 0.26 * np.cos(i),
                0.56,
                True,
            )
    # Vary the fall over the near collarbone. Taper the locks on the
    # surface of the chest before the raised border of the shawl.
    for i, stop in enumerate([719, 682, 733, 705, 691, 726, 701, 711, 673, 694, 683]):
        y = np.linspace(451 + 6 * i, stop, 49)
        wave = np.cos(y * 0.043 + 0.79 * i) + 0.44 * np.cos(y * 0.107 + 1.26 * i)
        flow = ease(492, 694, y)
        end = ease(590, stop, y)
        phase = 0.092 * (y - stop) + i * 2.08
        x = (
            569
            + i * 6.22
            + 10 * np.sin(y * 0.023 + i * 0.23)
            + wave * (3 + 3.4 * flow)
            + end * (4.2 * np.cos(phase) - 6)
        )
        z = 151 + flow * (38 + 1.4 * i) + wave * 4.48
        z += end * (181 + 0.38 * (y - 703) - 0.17 * (x - 563) + 3.9 * np.sin(phase) - z)
        lock(
            np.column_stack((x, y, z)),
            6.2 + 1.8 * np.cos(0.93 * i),
            [0, 0, 1],
            i + 0.29,
            1.07 + 0.24 * np.sin(i),
            0.53,
            True,
        )
        if i % 2 == 0:
            fine = x - 4.4 + 3 * np.cos(phase + 0.26)
            lock(
                np.column_stack((fine, y, z + 4.2 + 2 * np.sin(phase * 0.7))),
                1.05,
                [0, 0, 1],
                i + 0.85,
                1.34,
                0.53,
                True,
            )
    # Give the thin veil a broken edge where the hair curls over the
    # far temple. The first and last points turn into the larger locks.
    for i in range(8):
        t = np.linspace(0, 1, 30)
        v = 201 + i * 2.24 + (167 + 15 * np.sin(i * 0.84)) * t
        u, d = curve(
            [
                [183, 371, 104],
                [218, 352, 94],
                [250, 334, 89],
                [268, 320, 80],
                [292, 310, 78],
                [313, 309, 70],
                [336, 312, 65],
                [355, 302, 70],
                [399, 301, 81],
            ],
            v,
        ).T
        sway = np.sin(np.pi * t)
        u += (
            0.77 * i
            - 2.3 * sway
            + (2.2 * np.cos(9 * t + 1.63 * i) + 1.4 * np.sin(20 * t + 0.79 * i)) * sway
        )
        d += 10.1 * np.sin(0.72 * i + 3 * t) * sway
        lock(
            lift(u, v, d),
            0.32 + 0.14 * np.cos(i * 0.78),
            [0, 0, 1],
            i + 0.8,
            1.21 + 0.23 * np.sin(i),
            0.68,
            True,
        )
    locks = part(
        "Boucles • layered locks",
        np.concatenate(vertices),
        faces,
        "Chevelure",
        np.concatenate(tones),
    )
    flow = locks.data.attributes.new("_fibre", "FLOAT", "POINT")
    flow.data.foreach_set("value", np.concatenate(fibre).astype("f"))
    locks.data.update()


def left_fingers(flat, x, y, reach, rest):
    # Follow the knuckles over the far edge of the armrest. Using a moving
    # cross-section keeps each pad round even as it turns under the rail.
    guides = [
        [
            [0, 354, 1245, 484],
            [0.32, 337, 1247, 500],
            [0.58, 316, 1264, 512],
            [0.83, 302, 1282, 511],
            [1, 302, 1301, 504],
        ],
        [
            [0, 342, 1228, 494],
            [0.26, 309, 1240, 523],
            [0.49, 289, 1257, 532],
            [0.78, 274, 1288, 527],
            [1, 278, 1321, 504],
        ],
        [
            [0, 332, 1204, 495],
            [0.30, 296, 1211, 508],
            [0.53, 267, 1231, 516],
            [0.79, 247, 1258, 511],
            [1, 253, 1296, 502],
        ],
        [
            [0, 315, 1180, 476],
            [0.28, 280, 1193, 487],
            [0.56, 246, 1210, 489],
            [0.77, 233, 1234, 487],
            [1, 235, 1265, 476],
        ],
    ]
    digit = np.argmin(abs(x[:, None] - rest), axis=1)
    for i, keys in enumerate(guides):
        active = (digit == i) & (reach > 111)
        r = reach[active]
        t = (r - 111) / (r.max() - 111)
        axis = curve(keys, t)
        tang = unit(curve(keys, t + 0.006) - curve(keys, t - 0.006))
        across = unit(np.cross([0, 0, 1], tang))
        normal = unit(np.cross(across, tang))
        centre = curve(
            [
                [111, 8, 0, -3, -3],
                [129, 11, 0, -3, -2],
                [150, 17, 4, -2, 1],
                [165, 21, 9, 1, 6],
                [182, 23, 18, 8, 12],
                [205, 23, 22, 14, 15],
            ],
            r,
        )[:, i]
        local_x = x[active] - rest[active, i]
        local_y = y[active] - centre
        full = 0.87 + 0.18 * ease(0.36, 0.87, t)
        posed = (
            axis
            + across * (1.76 * local_x * full)[:, None]
            + normal * (1.57 * local_y * full)[:, None]
        )
        w = ease(113, 144, r)[:, None]
        flat[active] += w * (posed - flat[active])
    return flat.T


def settle_fingers(p, u, v, d, x, reach, thumb, rest, top):
    # Hold each phalanx close to its neighbour, turning the pads over
    # the wrist and chair. Weights widen at the root to include the web.
    # Each row gives the length along a digit, then offsets along X, Y, Z.
    upper = [
        [[75, 0, 0, 0], [98, 0, -7, -5], [122, 7, -12, 4], [144, 9, -3, 2], [166, 11, 8, -2]],
        [
            [74, 0, 0, 0],
            [103, 0, 1, 1],
            [122, 1, 4, 6],
            [145, -4.5, 10.5, 6],
            [182, -3, -3.4, -1],
            [192, 1, -2, -13],
        ],
        [
            [72, 0, 0, 0],
            [110, -2, 4, 4],
            [134, -2, 11, 4],
            [165, -4, 10, -4],
            [194, -3, 5, -12],
            [206, 1, 11, -10],
        ],
        [
            [69, 0, 0, 0],
            [94, 2, -1, 1],
            [117, -2, 8, -3],
            [142, -4, 7, -7],
            [172, -1, 9, -15],
            [188, -1, -1, -15],
        ],
    ]
    lower = [
        [
            [87, 0, 0, 0],
            [108, -1, 0, 0],
            [122, -5.7, -3.8, 2],
            [137, -8, -7, 3],
            [157, -7, 8, 2],
            [165, -5, 6, 8],
        ],
        [
            [78, 0, 0, 0],
            [105, 0, 0, 0],
            [126, 7, 2.7, 14.1],
            [142, 10, 0, 12],
            [158, 13, 5, 7],
            [174, 6, 3, -3],
            [191, 1, -2, -5],
        ],
        [
            [79, 0, 0, 0],
            [109, -1, -1, 1],
            [129, 3.5, 4, 4],
            [152, 10, 16, 9],
            [180, 4, 11, 8],
            [204, 5, 4, 1],
        ],
        [
            [88, 0, 0, 0],
            [110, -3, 2, 0],
            [134, 0, 7, -7],
            [153, 12, 13, 2],
            [175, 11, 14, 9],
            [187, -1, 6, 10],
        ],
    ]
    dx = x[:, None] - rest
    width = 2.7 + ease(140, 104, reach) * 12.5
    weights = np.exp(-0.5 * (dx / width[:, None]) ** 2)
    weights /= np.maximum(weights.sum(axis=1, keepdims=True), 1e-18)
    delta = np.zeros_like(p)
    for i, table in enumerate(upper if top else lower):
        delta += curve(table, reach) * weights[:, i : i + 1]
    delta *= 1 - thumb[:, None]
    if top:
        delta += thumb[:, None] * ease(40, 90, reach)[:, None] * [-3, 0, -11]
        delta[:, 2] -= 13.35 * ease(7, 53, reach) + 5.4 * ease(106, 182, reach)
    else:
        # Follow the crease between the last two fingers into the knuckle.
        rim = ease(1255, 1233, v) * ease(1192, 1224, v) * ease(480, 526, d)
        delta[:, 1] += 2.9 * rim * ease(359, 315, u) * ease(273, 312, u)
        delta += thumb[:, None] * ease(52, 114, reach)[:, None] * [22, 4, -1]
        delta[:, 1] += (
            2.65
            * ease(340, 284, u)
            * ease(186, 247, u)
            * ease(1176, 1204, v)
            * ease(1263, 1220, v)
            * ease(536, 497, d)
        )
        delta[:, 1] += 3.06 * ease(1241, 1260, v) * ease(295, 340, u) * ease(420, 376, u)
    if top:
        delta[:, 1] += thumb * (
            13 * ease(39, 79, reach) * ease(113, 80, reach) - 10 * ease(82, 113, reach)
        )
        delta[:, 2] += 2 * ease(61, 87, reach) * thumb
        # The finger pads taper just beyond the last knuckle.
        last = np.sum(weights * [155, 175, 188, 171], axis=1)
        fold = ease(last - 8, last + 16, reach) * (1 - thumb)
        delta[:, 1] += (
            0.16 * fold * (np.sum(weights * [1255, 1253, 1245, 1207], axis=1) - v - delta[:, 1])
        )

    else:
        # The outside knuckle casts a continuous shadow across the index finger.
        crease = ease(316, 275, u) * ease(1163, 1195, v) * ease(1251, 1212, v)
        delta[:, 0] -= 3.8 * crease
        delta[:, 1] -= 4.7 * crease
        pitch = ease(1237, 1285, v) * ease(312, 275, u)
        delta[:, 0] += 4.2 * pitch * ease(1323, 1290, v)
        delta[:, 1] -= 4.0 * pitch
        delta[:, 2] += 1.9 * pitch
    du, dv, dd = delta.T
    p += lift(u + du, v + dv, d + dd) - lift(u, v, d)
    return p


def hands():
    # In the neutral pose the fingers fan out. Translate the centre of
    # each phalanx, retaining its width and rounded cross-section.
    neutral, faces = template("hand", 2)
    pairs = np.array([[poly[i], poly[i - 1]] for poly in faces for i in range(len(poly))])
    row, col = pairs.T
    degree = np.maximum(1, np.bincount(row, minlength=len(neutral)))
    x, y, z = neutral.T
    reach = np.where(z > 0, -0.45 * z, -z)
    border = 18 + 0.21 * reach
    thumb = ease(border, border + 40, x) * ease(6, 61, reach) * ease(140, 112, reach)
    # Swing the thumb in towards the index finger at the basal joint.
    turn = 0.487 * thumb
    across = 33 + (x - 33) * np.cos(turn) - (reach - 37) * np.sin(turn)
    length = 37 + (x - 33) * np.sin(turn) + (reach - 37) * np.cos(turn)
    rest = curve(
        [
            [94, -31, -10, 10, 33],
            [106, -35, -11.9, 10, 35],
            [117, -39.5, -12, 11, 38],
            [128, -43.5, -12.6, 12.1, 41.2],
            [140, -47.1, -13.4, 13.2, 44.8],
            [153, -49.4, -13.7, 14.6, 48.2],
            [165, -50.7, -13.2, 15.8, 50.9],
            [182, -50.7, -12, 17.7, 53.3],
            [192, -51, -11.6, 18.4, 53.3],
            [204, -51, -11, 18.9, 53.4],
        ],
        reach,
    )
    little = ease(-22, -29, x)
    middle = ease(-3, 2, x)
    index = ease(24, 29, x)
    # The gaps between the metacarpals open at different heights.
    align = little * (rest[:, 0] + 29.6)
    align += (1 - little) * (1 - middle) * (rest[:, 1] + 10.3)
    align += middle * (1 - index) * (rest[:, 2] - 10.3)
    align += index * (rest[:, 3] - 31.35)
    # Flex the joints while holding each digit as a solid section.
    digit = (
        rest[:, 0] * little
        + rest[:, 1] * (1 - little) * (1 - middle)
        + middle * ((1 - index) * rest[:, 2] + index * rest[:, 3])
    )
    phalanx = ease(107, 142, reach) * (1 - thumb)
    across -= (align + 0.06 * (digit - align) - 0.045 * (x - digit)) * phalanx
    y = y * (1.0 + 0.053 * phalanx)
    length += 15 * thumb
    tip = ease(120, 193, reach) * (1 - thumb)
    # Shallow, warm knuckles, slightly cooler nails and finger pads.
    pad = ease(116, 185, reach)
    pigment = mix([226, 164, 88], [197, 104, 53], 0.73 * pad)
    pigment = mix(pigment, [207, 116, 68], 0.34 * np.exp(-(((reach - 103) / 15) ** 2)))
    last = 165.0 * little + (1.0 - little) * (
        (1.0 - middle) * 192.0 + middle * ((1 - index) * 203.0 + index * 188.0)
    )
    # The nail plate begins just past the last joint, follows the
    # curvature of the fingertip and has a slightly raised free edge.
    along = reach - last + 9.3
    bed = little * 12 + (1 - little) * (
        (1 - middle) * 10.6 + middle * ((1 - index) * 4.6 + index * 4.2)
    )
    across_nail = (x - digit) / ((5.5 - 0.88 * little) + 0.45 * index)
    shape = across_nail**2 + (along / (7.3 - little)) ** 4
    dorsal = ease(7.1, 2.4, y - bed - 0.45 * along) * phalanx
    nail = ease(1.36, 0.39, shape) * dorsal
    cuticle = np.exp(-(((shape - 1.13) / 0.39) ** 2)) * dorsal
    y += 0.55 * cuticle - (0.54 + 0.52 * ease(1, 8, along)) * nail
    pigment = mix(pigment, [183, 103, 57], 0.26 * ease(80, 177, reach))
    pigment = mix(pigment, [246, 186, 118], 0.45 * ease(114, 168, reach) * ease(10, 0, y))
    pigment = mix(pigment, [127, 64, 32], 0.28 * cuticle)
    pigment = mix(pigment, [204, 123, 60], 0.54 * nail)
    pigment = mix(pigment, [229, 153, 85], 0.46 * nail * ease(3.6, 6.8, along))
    pigment = mix(pigment, [123, 63, 31], 0.58 * ease(179, 195, reach) * (1.0 - nail))
    # Separate the knuckles and metacarpal tendons under the dorsal skin.
    ray = across * 0.306 + 0.19 * np.sin(reach * 0.053)
    knuckles = ease(29, 96, reach) * ease(132, 97, reach) * ease(13, -3, y) * (1 - thumb)
    ridge = np.cos(ray) + 0.52 * np.cos(0.58 * ray + 0.34)
    y -= 0.77 * ridge * knuckles
    pigment *= 1.0 + (0.012 * ridge * knuckles)[:, None]
    for top in (False, True):
        if top:
            # The right hand crosses the left wrist. Bring the last two
            # finger joints down along the opposite cuff.
            u, v, d, tilt = curve(
                [
                    [-36, 205, 1098, 475, 0.235],
                    [0, 265, 1103, 505, 0.352],
                    [42, 326, 1126, 518, 0.412],
                    [96, 397, 1156, 530, 0.513],
                    [122, 429, 1182, 545, 0.544],
                    [146, 458, 1201, 556, 0.568],
                    [169, 485, 1222, 553, 0.60],
                    [190, 507, 1241, 544, 0.602],
                    [204, 519, 1256, 535, 0.614],
                ],
                length,
            ).T
            u += 1.8 * across * np.sin(tilt) - 0.16 * y + 15 * index * tip + 4.5 * tip
            u += 19 * thumb + 11.2 * tip * little
            v += (
                -1.79 * across * np.cos(tilt)
                + 0.36 * y
                + (0.9 - 12 * little + 4 * index) * tip
                - 3 * thumb
            )
            v -= 15 * ease(18, -26, across) * ease(-17, 45, reach) * ease(149, 76, reach)
            d += -1.44 * y - 0.12 * across + 13 * tip - 42 * thumb
            # Curve the finger pads over the opposite wrist and the brocade,
            # allowing a little space in the hollow of the upper palm.
            curl = ease(113, 177, reach + 18 * little) * (1 - thumb)
            d -= curl * (36.1 - 1.7 * index + 11 * little + 5 * (1 - middle) * (1 - little))
            centre = ease(26, 80, reach) * ease(148, 104, reach) * ease(34, -9, across)
            d += 21 * centre + 8 * ease(10, 50, reach) * ease(107, 63, reach) * ease(
                18, -24, across
            )
            # The pad near the wrist flattens against the lower knuckle.
            pad = ease(-5, 18, y) * ease(15, -19, x) * ease(10, 41, reach) * ease(97, 63, reach)
            d += 13.5 * pad
            v -= 6 * centre
            v += 11.0 * thumb * ease(62, 96, reach)
            d -= 6.2 * thumb * ease(65, 95, reach)
            # The thumb lies against the index metacarpal. Narrow the
            # silhouette at the base so the fingers fall in one gesture.
            tuck = curve(
                [
                    [195, 2],
                    [280, 2],
                    [329, -0.2],
                    [363, 12],
                    [402, 27],
                    [432, 32],
                    [462, 25],
                    [498, 4],
                    [533, 0],
                ],
                u,
            )[:, 0]
            v += tuck * ease(1156, 1061, v)
            # A shallower tilt at the wrist, then a slow turn over the cuff.
            roll = ease(252, 314, u) * ease(410, 319, u)
            v -= 10.2 * roll * ease(1083, 1144, v)
            d += 8.5 * roll
            # The palm rolls onto the wrist below the thumb. A soft tilt
            # of the near knuckles makes the fingers overlap in projection.
            v += (
                10.1 * ease(338, 390, u) * ease(459, 423, u)
                + 6.5 * ease(272, 315, u) * ease(386, 335, u)
            ) * ease(1064, 1149, v)
            v -= 8.1 * ease(261, 298, u) * ease(382, 327, u) * ease(1095, 1066, v)
            v -= 3.7 * thumb * ease(112, 71, reach) * ease(24, 53, reach)
            d += 6.2 * ease(61, 103, reach) * (1.0 - thumb)
            d -= 5.2 * thumb
            u -= (
                6.6
                * (1.0 - thumb)
                * ease(30, -25, x)
                * ease(45, 102, reach)
                * ease(197, 153, reach)
            )
            v -= 6.8 * ease(118, 165, reach) * ease(35, -23, x)
            u += 5.7 * little * ease(140, 165, reach)
            v -= 3.2 * little * ease(133, 164, reach)
            u -= 3.3 * index * ease(143, 177, reach) * (1 - thumb)
            v += 2.6 * index * ease(145, 186, reach) * (1 - thumb)
            u -= 10.7 * ease(108, 170, reach) * ease(6, -31, x)
            u += 4 * tip * index
            v += 7 * ease(118, 182, reach) * ease(39, 6, x) * ease(-44, -20, x)
            d += 4.8 * ease(70, 119, reach) * ease(29, 0, x)
            d += 22.0 * thumb * ease(34, 65, reach)
            v -= 4.4 * thumb * ease(51, 96, reach)
            v += 7.8 * ease(38, 8, reach) * ease(1105, 1054, v)
            v -= 9 * ease(16, -2, reach) * ease(1096, 1148, v)
            u -= 6.6 * ease(65, 118, reach) * ease(189, 140, reach) * ease(59, 11, x)
            v += 6.3 * ease(133, 181, reach) * ease(16, 44, x) * (1 - thumb)
            v += (
                6.2 * ease(249, 221, u)
                + 6.4 * np.exp(-(((u - 338) / 20.0) ** 2))
                - 9.5 * np.exp(-(((u - 289) / 34.0) ** 2))
                + 11.3 * np.exp(-(((u - 454) / 37.0) ** 2))
            ) * ease(1137, 1055, v)
            # The heel of the palm and cuff share a curved contact.
            v -= 10.3 * ease(1110, 1156, v) * ease(322, 268, u)
            v += 5.2 * ease(339, 399, u) * ease(470, 421, u) * ease(1060, 1135, v)
            d += 4.2 * ease(378, 446, u) * ease(1217, 1125, v)
            v -= 5.4 * ease(496, 544, u) * ease(1237, 1185, v)
            v += 3.2 * ease(1052, 1082, v) * ease(1154, 1108, v) * ease(350, 434, u)
            v += 2.9 * ease(1153, 1102, v) * ease(359, 415, u) * ease(489, 431, u)
            v -= 2.6 * ease(342, 420, u) * ease(510, 457, u) * ease(1060, 1153, v)
            d += 3.4 * ease(365, 462, u) * ease(1213, 1161, v)
            u -= 4.3 * ease(282, 317, u) * ease(426, 361, u) * ease(1208, 1146, v)
            # The extended index curls just below the thumb.
            u -= (
                4.8
                * ease(1100, 1140, v)
                * ease(1210, 1162, v)
                * ease(373, 441, u)
                * ease(562, 509, u)
            )
            v += 3.4 * ease(1057, 1098, v) * ease(1178, 1139, v) * ease(392, 460, u)
            d += 4.2 * ease(344, 432, u) * ease(1211, 1156, v)
            label = "Main droite • upper hand"
        else:
            # The heel of the left hand rests on the polished wood. Curve
            # the phalanges over the rail, gradually rotating their section.
            u, v, d, tilt = curve(
                [
                    [-38, 553, 1203, 449, -0.02],
                    [0, 494, 1206, 469, 0.04],
                    [69, 394, 1207, 488, 0.10],
                    [101, 351, 1204, 497, 0.18],
                    [131, 319, 1228, 507, 0.42],
                    [154, 287, 1241, 532, 0.79],
                    [180, 266, 1281, 534, 1.28],
                    [204, 261, 1311, 511, 1.44],
                ],
                length,
            ).T
            cluster = across * (1.0 + 0.086 * phalanx) - 0.05 * (x - digit) * phalanx
            u += -1.56 * cluster * np.sin(tilt) + 0.10 * y + 4 * index * phalanx
            v += -1.62 * cluster * np.cos(tilt) + 0.32 * y + 6 * index * phalanx + 18 * thumb
            v -= 11.6 * ease(25, -29, cluster) * ease(0, 48, reach) * ease(149, 108, reach)
            d += -1.56 * y + 0.13 * across + 29 * tip - 40 * thumb - 17 * little * phalanx
            d -= 12 * ease(0, 38, across) * ease(20, 70, reach) * ease(146, 116, reach)
            v -= 5.4 * ease(99, 114, reach) * ease(135, 122, reach) * little
            v -= 4 * ease(24, -11, cluster) * ease(5, 84, reach) * ease(164, 115, reach)
            u, v, d = left_fingers(np.column_stack((u, v, d)), x, y, reach, rest)
            # Extend the pads over the polished rail while keeping one
            # row of knuckles. The little finger recedes beneath the ring.
            pillar = ease(95, 162, reach) * (1 - thumb)
            u -= (
                11 * little + 5.5 * (1 - middle) * (1 - little) + 2.5 * middle * (1 - index)
            ) * pillar
            d += pillar * (
                5.8 * middle * (1 - index) + 9.2 * (1 - middle) * (1 - little) - 6.4 * little
            )
            v -= (10.5 * little + 3.7 * (1 - middle) * (1 - little)) * pillar
            u -= 7 * np.exp(-(((v - 1225.0) / 27) ** 2)) * ease(343, 242, u)
            v -= 6.0 * ease(1243, 1279, v) * ease(332, 300, u)
            # On the lower hand the first pair of digits turn down,
            # while the third and fourth turn towards the far edge.
            u -= 7.1 * pillar * little
            u += (2.8 * index - 1.2 * middle * (1 - index)) * pillar
            d += 1.6 * pillar * (1.0 - index) * middle
            v -= 5.1 * pillar * index

            v += 1.1 * pillar * (1.0 - middle)
            d -= 53 * ease(357, 487, u) * ease(111, 48, reach)
            v -= 4.2 * ease(333, 264, u) * ease(1231, 1187, v)
            d += 3.7 * ease(334, 280, u) * ease(1244, 1200, v)
            # Ease the bend of the first and second knuckles into the palm.
            u -= 4.4 * ease(311, 254, u) * ease(1240, 1207, v)
            v += 3.1 * ease(305, 254, u) * ease(1224, 1268, v)
            d += 1.9 * ease(340, 300, u) * ease(1243, 1215, v)
            # The fingers spread a little as they turn over the rail.
            u -= 5.7 * ease(310, 266, u) * ease(1243, 1201, v)
            v += 2.4 * ease(308, 262, u) * ease(1252, 1274, v)
            label = "Main gauche • lower hand"
        p = lift(u, v, d)
        w = ease(44, 96, reach) * ease(196, 160, reach)
        # Relax high-curvature joints. Each finger has its own connectivity.
        for _ in range(7):
            avg = np.stack(
                [np.bincount(row, weights=c[col], minlength=len(p)) / degree for c in p.T], 1
            )
            p += 0.46 * w[:, None] * (avg - p)
        p = settle_fingers(p, u, v, d, x, reach, thumb, rest, top)
        if not top:
            # Fair the knuckles where the lower fingers turn down into the shade.
            weights = ease(95, 118, reach) * ease(196, 167, reach) * (1 - thumb)
            for _ in range(9):
                avg = np.stack(
                    [np.bincount(row, weights=c[col], minlength=len(p)) / degree for c in p.T], 1
                )
                p += 0.37 * weights[:, None] * (avg - p)
        # Delicate creases across the finger joints.
        joint = np.exp(-(((reach - (last - 24)) / 2.6) ** 2)) + np.exp(
            -(((reach - (last - 54)) / 3.6) ** 2)
        )
        pigment_local = mix(pigment, [143, 73, 26], 0.24 * joint * ease(34, 6, y))
        if top:
            margin = 0.35 * ease(22, -32, across) * ease(25, 75, reach) * ease(184, 136, reach)
            pigment_local = mix(pigment_local, [133, 66, 31], margin)
            pigment_local = mix(pigment_local, [115, 57, 27], 0.3 * ease(25, 2, reach))
        else:
            pigment_local *= 1.012
            pigment_local = mix(pigment_local, [248, 189, 99], 0.39 * ease(106, 142, reach))
            pigment_local = mix(pigment_local, [114, 62, 29], 0.44 * ease(127, 183, reach))
            pigment_local = mix(pigment_local, [96, 49, 21], 0.71 * little * phalanx)
            pigment_local = mix(pigment_local, [85, 44, 21], 0.68 * ease(373, 434, u))
            pigment_local = mix(
                pigment_local, [82, 44, 24], 0.8 * ease(1237, 1288, v) * ease(274, 337, u)
            )
            pigment_local = mix(
                pigment_local,
                [244, 182, 87],
                0.28 * ease(1203, 1247, v) * ease(1267, 1231, v) * ease(405, 354, u),
            )
        part(label, p, faces, "Carnation", pigment_local)
