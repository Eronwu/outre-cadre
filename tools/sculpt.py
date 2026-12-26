# SPDX-License-Identifier: GPL-3.0-or-later
#
# This OutreCadre Blender script is free software. You can redistribute
# and/or modify it under version 3 of the GNU General Public License as
# published by the Free Software Foundation, or any later version.
# It is distributed without any warranty, including implied warranties
# of merchantability and fitness for a particular purpose.
# See ../docs/licenses/GPL-3.0.txt or https://www.gnu.org/licenses/.

"""Anatomical fitting for the static, seated Joconde.
The small neutral head, neck and hand cages in anatomy.npz are from Dan
Ulrich's CC0 meshes in Blender Studio's Human Base Meshes 1.4.1. The final
character, her facial measurements, expression, pose and costume are local.
"""

from itertools import pairwise

import numpy as np
from studio import (
    ROOT,
    D,
    curve,
    ease,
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
    half_gap = 1.01 * np.maximum(0, 1.0 - (a / 22.3) ** 2)
    h = h - half_gap * np.tanh((h - centre) * 2.23) * lips
    h = h + lips * (0.55 * ease(0, 23, abs(x)) - 0.15)
    z -= 4.74 * lips * ease(23, 6, abs(x))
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
    z -= 5.65 * nose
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
    return p


def flesh(v):
    """Local colour washes on the head in millimetres on the neutral mesh."""
    x, y, h = v.T
    a = abs(x)
    z = -y

    def patch(cx, ch, wx, wh):
        return np.exp(-(((a - cx) / wx) ** 2) - ((h - ch) / wh) ** 2)

    front = ease(84, 122, z)
    # Thin layers of ochre, blush, and the mauve of the eye socket.
    rgb = mix([205, 148, 95], [248, 207, 135], front)
    rgb = mix(rgb, [210, 149, 83], 0.28 * ease(1426, 1395, h))
    temple = ease(27, 60, a) * ease(1421, 1484, h)
    rgb = mix(rgb, [104, 55, 32], 0.81 * temple)
    rgb = mix(rgb, [132, 74, 39], ease(13, 63, x) * ease(1420, 1450, h) * 0.48)
    rgb = mix(rgb, [102, 52, 25], 0.68 * ease(1583, 1618, h) * front)
    rgb = mix(rgb, [108, 55, 30], 0.42 * ease(1554, 1587, h) * ease(12, 52, x) * front)
    rgb = mix(rgb, [165, 112, 56], 0.42 * patch(32, 1445, 32, 23) * front)
    rgb = mix(rgb, [135, 76, 42], 0.52 * patch(28, 1408, 84, 24))
    rgb = mix(rgb, [226, 175, 103], 0.55 * patch(20, 1312, 135, 47))
    rgb = mix(rgb, [208, 122, 82], 0.39 * patch(39, 1501, 23, 20) * front)
    rgb = mix(rgb, [209, 128, 77], 0.46 * patch(3, 1500, 15, 11) * front)
    rgb = mix(rgb, [127, 79, 44], 0.56 * patch(32, 1539, 28, 14) * front)
    rgb = mix(rgb, [159, 94, 52], 0.43 * patch(24, 1466, 7, 6) * front)
    rgb = mix(rgb, [116, 69, 39], 0.34 * patch(32, 1548, 27, 5.8) * front)
    rgb = mix(rgb, [81, 48, 30], 0.69 * patch(47, 1539, 13, 7.4) * front)
    rgb = mix(rgb, [133, 83, 45], 0.32 * patch(30, 1521, 18, 4.8) * front)
    rgb = mix(rgb, [92, 54, 29], 0.60 * patch(17, 1539, 8, 10) * front)
    rgb = mix(rgb, [130, 73, 42], 0.36 * patch(17, 1502, 4, 10) * front)
    rgb = mix(rgb, [138, 72, 41], 0.43 * patch(10, 1494, 14, 5) * front)
    rgb = mix(rgb, [152, 87, 48], 0.24 * patch(3, 1454, 15, 4.2) * front)
    rgb = mix(rgb, [123, 75, 35], 0.39 * patch(22, 1469, 8, 5.1) * front)
    rgb = mix(rgb, [228, 170, 97], 0.36 * patch(16, 1501, 18, 7.1) * front)
    rgb = mix(rgb, [255, 224, 153], 0.51 * patch(27, 1510, 19, 9.4) * front)
    rgb = mix(rgb, [251, 213, 139], 0.56 * patch(6, 1521, 4, 20) * front)
    # Keep the mouth within the sculpted vermilion border.
    w = ease(27.3, 19.5, a)
    centre = 1467.03 - 0.0011 * a * a - 0.0000038 * a**4
    upper = centre + 0.6 + (4 + 1.6 * np.exp(-(((a - 5.1) / 4) ** 2))) * w
    lower = centre - 0.4 - 6.7 * w
    boundary = ease(lower - 3.6, lower + 3.2, h) * ease(upper + 3.1, upper - 3.4, h)
    lip = boundary * ease(27.5, 22.6, a) * ease(118, 138, z)
    rgb = mix(rgb, [182, 103, 55], lip * 0.60)
    rgb = mix(rgb, [138, 73, 43], lip * 0.38 * ease(1466, 1471, h))
    rgb = mix(rgb, [110, 53, 31], 0.53 * lip * np.exp(-(((h - centre) / 1.25) ** 2)))
    # Inner nostrils and the line of the upper lids.
    rgb = mix(rgb, [89, 48, 30], 0.69 * patch(8.3, 1496, 6, 3.4) * ease(140, 150, z))
    upper_lid = 1539.1 - 0.031 * (a - 33) ** 2 + 0.049 * (a - 33)
    line = np.exp(-(((h - upper_lid) / 1.63) ** 2)) * ease(14, 22, a) * ease(49, 42, a)
    rgb = mix(rgb, [67, 35, 19], line * 0.94 * front)
    fold = 1539.6 - 0.038 * (a - 33.3) ** 2 + 0.13 * (a - 33.3)
    lid = ease(13, 24, a) * ease(53, 41, a) * front
    rgb = mix(rgb, [232, 178, 109], np.exp(-(((h - fold - 3.1) / 2.7) ** 2)) * 0.80 * lid)
    rgb = mix(rgb, [87, 44, 23], np.exp(-(((h - fold - 6.65) / 2.14) ** 2)) * 0.76 * lid)
    rgb = mix(rgb, [246, 194, 126], np.exp(-(((h - 1527 + 0.068 * (a - 32)) / 2.6) ** 2)) * 0.30 * lid)
    rgb = mix(rgb, [126, 75, 39], 0.49 * patch(35, 1533, 25, 5.7) * front)
    rgb = mix(rgb, [69, 35, 19], np.exp(-(((h - fold) / 1.56) ** 2)) * 0.75 * lid)
    rgb = mix(rgb, [105, 57, 30], 0.54 * patch(21, 1468, 7, 4.1) * front)
    rgb = mix(rgb, [104, 57, 30], 0.38 * patch(10, 1492, 10, 5) * front)
    # A warm half-tone below the eyes and a shadow where the light
    # grazes the cheek. These washes remain attached to the anatomy.
    rgb = mix(rgb, [153, 96, 49], 0.22 * patch(30, 1522, 18, 5.2) * front)
    rgb = mix(rgb, [245, 195, 105], 0.39 * patch(21, 1529, 7, 4) * front)
    rgb = mix(rgb, [79, 43, 27], 0.48 * patch(49, 1541, 15, 5) * front)
    rgb = mix(rgb, [94, 50, 25], 0.47 * patch(36, 1547, 17, 4.3) * front)
    rgb = mix(rgb, [139, 85, 41], 0.39 * patch(5, 1476, 26, 11) * front)
    rgb = mix(rgb, [109, 57, 29], 0.37 * patch(7, 1493, 13, 5.3) * front)
    rgb = mix(rgb, [132, 79, 38], 0.44 * patch(8, 1451, 12, 5.4) * front)
    rgb = mix(rgb, [211, 153, 78], 0.42 * patch(1, 1460, 13, 3.1) * front)
    rgb = mix(rgb, [105, 52, 25], 0.46 * patch(23, 1469, 4.6, 3.4) * front)
    rgb = mix(rgb, [97, 50, 26], 0.35 * patch(48, 1484, 14, 43) * front)
    rgb = mix(rgb, [88, 47, 27], 0.53 * patch(42, 1553, 16, 48) * ease(24, 52, x) * front)
    rgb = mix(rgb, [244, 189, 95], 0.32 * patch(32, 1502, 13, 11) * front)
    rgb = mix(rgb, [232, 161, 85], 0.43 * patch(2, 1433, 9, 7) * front)
    # Mottling around the cheeks, philtrum and the delicate skin of the
    # lower lid breaks the uniform highlights of a polished surface.
    rgb = mix(rgb, [209, 121, 80], 0.39 * patch(37, 1498, 21, 15) * front)
    rgb = mix(rgb, [174, 82, 60], 0.19 * patch(4, 1468, 18, 7.3) * front)
    rgb = mix(rgb, [169, 104, 57], 0.22 * patch(4, 1482, 4, 5.3) * front)
    rgb = mix(rgb, [166, 95, 51], 0.32 * patch(24, 1526, 11, 5.6) * front)
    rgb = mix(rgb, [111, 60, 37], 0.35 * patch(45, 1537, 13, 6.8) * front)
    rgb = mix(rgb, [243, 193, 116], 0.31 * patch(10, 1548, 8, 10) * front)
    rgb = mix(rgb, [224, 164, 86], 0.26 * patch(2, 1507, 7, 6.5) * front)
    rgb = mix(rgb, [157, 102, 49], 0.39 * patch(0, 1490, 16, 9.8) * front)
    rgb = mix(rgb, [110, 61, 26], 0.34 * patch(43, 1536, 20, 5.8) * front)
    rgb = mix(rgb, [235, 187, 113], 0.25 * patch(22, 1466, 5, 4) * front)
    rgb = mix(rgb, [108, 64, 32], 0.52 * patch(9, 1493, 10, 4.8) * front)
    rgb = mix(rgb, [236, 180, 109], 0.31 * patch(31, 1528, 16, 3.8) * front)
    rgb = mix(rgb, [79, 45, 24], 0.3 * patch(29, 1543, 24, 6.9) * front)
    rgb = mix(rgb, [130, 74, 35], 0.12 * patch(32, 1523, 16, 3.4) * front)
    rgb = mix(rgb, [177, 120, 58], 0.24 * patch(3, 1477, 19, 8.6) * front)
    # The shadow of the hair falls across the brow. Its edge breaks up
    # into soft fine roots, following the three-quarter turn of the face.
    line = 1609.0 - 0.007 * a * a - 0.102 * x + 0.78 * np.sin(0.54 * x)
    edge = ease(-29, 8, h - line) * ease(100, 137, z)
    rgb = mix(rgb, [63, 33, 21], edge * 0.82)
    rgb = mix(rgb, [253, 205, 124], 0.57 * patch(6, 1310, 79, 49))
    rgb = mix(rgb, [110, 58, 28], 0.39 * patch(4, 1418, 86, 20) * ease(107, 54, z))
    rgb = mix(rgb, [207, 142, 87], 0.26 * patch(7, 1348, 16, 7))
    # Glaze the soft-lit cheek, cheekbone and the outer corners of the lids.
    rgb = mix(rgb, [125, 74, 39], 0.29 * patch(40, 1524, 14, 4.3) * front)
    rgb = mix(rgb, [95, 54, 29], 0.62 * patch(48, 1540, 14, 7.6) * front)
    rgb = mix(rgb, [250, 208, 130], 0.53 * patch(31, 1540.7, 10, 2.25) * front)
    rgb = mix(rgb, [92, 52, 24], 0.47 * patch(30, 1545, 15, 1.7) * front)
    rgb = mix(rgb, [130, 79, 40], 0.29 * patch(25, 1521, 16, 3) * front)
    crease = ease(13, 24, a) * ease(50, 37, a) * front
    rgb = mix(
        rgb,
        [251, 212, 129],
        0.45 * crease * np.exp(-(((h - 1526.7 - 0.008 * (a - 32) ** 2) / 4.25) ** 2)),
    )
    rgb = mix(rgb, [255, 213, 127], 0.51 * crease * np.exp(-(((h - fold - 3.85) / 2.02) ** 2)))
    rgb = mix(rgb, [107, 51, 23], 0.87 * crease * np.exp(-(((h - fold - 0.32) / 1.52) ** 2)))
    rgb = mix(rgb, [109, 58, 25], 0.56 * crease * np.exp(-(((h - fold - 7.11) / 2.11) ** 2)))
    rgb = mix(rgb, [182, 120, 64], 0.55 * crease * np.exp(-(((h - 1529.9) / 1.6) ** 2)))
    rgb = mix(rgb, [98, 51, 28], 0.78 * patch(46, 1536, 12.6, 5.3) * front)
    rgb = mix(rgb, [97, 51, 23], 0.39 * patch(16, 1530, 5, 7) * front)
    rgb = mix(rgb, [156, 89, 44], 0.25 * patch(29, 1521, 13, 3.6) * front)
    rgb = mix(rgb, [198, 138, 80], 0.65 * patch(14, 1549, 9, 9) * front)
    rgb = mix(rgb, [219, 164, 90], 0.56 * patch(4, 1516, 5, 21) * front)
    rgb = mix(rgb, [134, 78, 35], 0.61 * patch(14, 1502, 6, 17) * ease(-1, 9, x) * front)
    rgb = mix(rgb, [221, 163, 80], 0.31 * patch(7, 1495, 7, 4) * front)
    rgb = mix(rgb, [95, 46, 23], 0.68 * patch(3, 1492, 12, 6.2) * front)
    rgb = mix(rgb, [111, 62, 29], 0.47 * patch(9, 1496, 8, 7) * ease(-4, 8, x) * front)
    rgb = mix(rgb, [235, 181, 94], 0.41 * patch(35, 1496, 29, 21) * front)
    rgb = mix(rgb, [148, 89, 42], 0.61 * patch(21, 1468, 9, 6) * front)
    rgb = mix(rgb, [123, 67, 26], 0.39 * patch(22, 1471, 7, 4.4) * front)
    rgb = mix(rgb, [139, 81, 36], 0.51 * patch(6, 1473, 25, 8) * front)
    rgb = mix(rgb, [154, 93, 43], 0.47 * patch(10, 1468, 22, 3) * front)
    rgb = mix(rgb, [231, 167, 82], 0.33 * patch(7, 1461.2, 9, 2.7) * front)
    rgb = mix(rgb, [119, 64, 30], 0.48 * patch(10, 1451, 9, 5) * front)
    rgb = mix(rgb, [119, 67, 32], 0.64 * patch(24, 1443, 18, 26) * ease(0, 44, x) * front)
    rgb = mix(rgb, [252, 188, 90], 0.4 * patch(9, 1433, 10, 9) * ease(5, -10, x) * front)
    rgb = mix(rgb, [95, 49, 27], 0.48 * ease(27, 53, a) * ease(1560, 1610, h) * ease(82, 120, z))
    rgb = mix(
        rgb, [120, 67, 32], 0.58 * ease(27, 56, x) * ease(1410, 1474, h) * ease(1570, 1525, h) * front
    )
    rgb = mix(rgb, [123, 67, 31], 0.39 * patch(23, 1431, 16, 15) * ease(-2, 28, x) * front)
    rgb = mix(rgb, [255, 210, 123], 0.29 * patch(26, 1505, 16, 16) * front)
    rgb = mix(rgb, [230, 176, 91], 0.42 * patch(5, 1516, 4.7, 16) * front)
    rgb = mix(rgb, [106, 57, 32], 0.49 * patch(37, 1464, 27, 41) * ease(0, 45, x) * front)
    # A broken half-tone under each eyelid and at the turning edge of the cheek.
    lower_fold = 1522.9 + 0.018 * (a - 29.5) ** 2
    rgb = mix(rgb, [137, 83, 38], 0.39 * patch(31, lower_fold, 13.3, 2.1) * front)
    rgb = mix(rgb, [235, 185, 107], 0.29 * patch(27, 1527, 14, 2.93) * front)
    rgb = mix(rgb, [96, 51, 29], 0.65 * patch(43, 1536, 11, 4.4) * front)
    rgb = mix(rgb, [112, 65, 30], 0.61 * patch(26, 1427, 47, 18) * ease(-12, 29, x) * front)
    rgb = mix(rgb, [91, 49, 25], 0.38 * patch(8, 1493, 6, 6) * ease(-5, 11, x) * front)
    rgb = mix(rgb, [204, 145, 78], 0.33 * patch(13, 1498, 9, 7) * ease(4, -8, x) * front)
    rgb = mix(rgb, [162, 94, 43], 0.37 * patch(21, 1467, 6.7, 5.7) * front)
    rgb = mix(rgb, [147, 87, 48], 0.54 * patch(7, 1466, 19, 2.6) * front)
    rgb = mix(rgb, [106, 56, 26], 0.54 * patch(8, 1495, 8, 6) * ease(-6, 4, x) * front)
    rgb = mix(rgb, [252, 193, 118], 0.33 * patch(2, 1502, 4, 4) * front)
    rgb = mix(rgb, [146, 79, 41], 0.34 * patch(21, 1471, 7, 4) * front)
    # Half-tones at the corners of the eyes and around the smile.
    rgb = mix(rgb, [66, 35, 20], 0.89 * patch(45, 1537, 12, 6.5) * front)
    rgb = mix(rgb, [109, 62, 29], 0.41 * patch(31, lower_fold, 12, 2.65) * front)
    rgb = mix(rgb, [246, 199, 106], 0.32 * patch(29, 1527, 11, 2.2) * front)
    rgb = mix(rgb, [105, 54, 30], 0.52 * patch(8, 1495, 13, 4.7) * front)
    rgb = mix(rgb, [249, 196, 119], 0.35 * patch(30, 1473, 17, 16) * ease(5, 28, x) * front)
    rgb = mix(rgb, [99, 53, 26], 0.74 * patch(20, 1469, 6.2, 3.2) * front)
    rgb = mix(rgb, [135, 74, 33], 0.65 * patch(6, 1467, 17, 2.8) * front)
    rgb = mix(rgb, [224, 173, 88], 0.32 * patch(12, 1435, 22, 13) * front)
    rgb = mix(rgb, [82, 41, 21], 0.77 * patch(31, 1546, 14, 2.2) * front)
    rgb = mix(rgb, [89, 40, 20], 0.65 * patch(9, 1496, 8.5, 6.1) * ease(-6, 7, x) * front)
    rgb = mix(rgb, [249, 205, 108], 0.28 * patch(6, 1499, 6.7, 4.5) * ease(3, -4, x) * front)
    rgb = mix(rgb, [76, 43, 23], 0.64 * patch(43, 1534, 7.8, 4.6) * front)
    rgb = mix(rgb, [211, 159, 80], 0.36 * patch(6, 1440, 27, 14) * front)
    return rgb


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
        (1.78 + 2.5 * ease(21, 36, x)) * (1.0 - 0.54 * ease(40, 46, x)) * rng.uniform(0.76, 1.13, count)
    )
    t = np.linspace(0, 1, 6)[None, :]
    q = (0.053 + 0.87 * ease(31, 48, x) + rng.uniform(-0.15, 0.15, count))[:, None]
    reach = length[:, None] * t
    direction = np.stack([q * sign * reach, -reach + 0.22 * t * reach, (-0.16 + 0.58 * t) * reach], -1)
    profile = root[:, None] + direction
    a = np.arange(4)[None, None, :] * np.pi / 2
    r = (0.132 + 0.021 * np.sin(x[:, None])) * (1.0 - 0.93 * t)
    sx = np.cos(a) * r[:, :, None]
    sy = np.sin(a) * r[:, :, None]
    bundle = profile[:, :, None] + np.stack([sx, sx * q[:, :, None] * sign, sy], -1)
    p = fit_face(bundle.reshape(-1, 3))
    p[:, 1] += 0.18
    p[:, 1] -= 1.68 * ease(27, 46, bundle.reshape(-1, 3)[:, 0])
    fs = rings(bundle[0])[1]
    faces = [[i * 24 + j for j in poly] for i in range(count) for poly in fs]
    part("Cils" + label, p, faces, "Cils", [78, 39, 22])


def eyes(sign):
    centre = np.array([sign * 32.85, -120.9 - 0.7 * sign, 1534.44])
    label = " • " + ("left" if sign > 0 else "right")
    r = 12.22
    sphere, fs = globe(centre, r, 36, 24)
    side = ease(3, 12, abs(sphere[:, 0] - centre[0]))
    rgb = mix([168, 124, 69], [97, 54, 28], 0.88 * side)
    rgb = mix(rgb, [109, 58, 33], ease(1532, 1538, sphere[:, 2]) * 0.74)
    rgb = mix(rgb, [233, 183, 93], ease(1537, 1528, sphere[:, 2]) * 0.77)
    rgb = mix(rgb, [100, 58, 31], 0.65 * ease(31, 42, sphere[:, 0] * sign))
    rgb = mix(
        rgb, [230, 179, 102], 0.69 * ease(1534, 1530, sphere[:, 2]) * ease(42, 30, sphere[:, 0] * sign)
    )
    rgb = mix(rgb, [104, 55, 29], 0.56 * ease(1534, 1537, sphere[:, 2]))
    rgb = mix(rgb, [124, 70, 34], 0.61 * ease(1533, 1536, sphere[:, 2]))
    rgb = mix(rgb, [237, 182, 98], 0.61 * ease(1533, 1530, sphere[:, 2]))
    rgb = mix(rgb, [101, 54, 30], 0.41 * ease(35, 42, sphere[:, 0] * sign))
    part("Sclère" + label, fit_face(sphere), fs, "Sclera", rgb)
    # A curved iris and pupil over the globe, directed at the painter.
    # The gaze is fixed. No billboards or viewer-facing discs.
    normal = unit(np.array([0.088 - sign * 0.057, -1.0, 0.036]))
    right = unit(np.cross([0.0, 0.0, 1.0], normal))
    up = unit(np.cross(normal, right))
    a = np.arange(68)[None, :] * 2 * np.pi / 68
    radius = np.array([0.07, 1.5, 2.5, 2.8, 3, 3.4, 4.1, 4.7, 5.45, 5.88, 6.13, 6.34, 6.41])[:, None]
    rr = radius * 0.942
    depth = np.sqrt(r * r - rr**2) + 0.083 + 0.19 * (1 - radius / 6.42) ** 2
    cap = (
        centre
        + normal * depth[..., None]
        + rr[..., None] * (np.cos(a)[..., None] * right + np.sin(a)[..., None] * up)
    )
    pigment = 0.68 + 0.09 * np.cos(18 * a + radius * 0.6) + 0.09 * np.sin(31 * a) + 0.09 * np.cos(7 * a)
    iris = tint([115, 61, 28], pigment * (1 - 0.20 * np.sin(a)))
    inner = ease(2.69, 3.1, radius) * ease(6.4, 5.84, radius)
    iris = mix([50, 27, 13], iris, inner)
    iris = mix(iris, [19, 11, 9], ease(2.98, 2.51, radius))
    iris = mix(iris, [135, 77, 30], 0.71 * ease(1538, 1529, cap[..., 2]))
    iris = mix(iris, [72, 39, 23], 0.27 * ease(1536, 1539, cap[..., 2]))
    iris = mix(iris, [58, 26, 10], 0.56 * ease(3.1, 2.47, radius))
    iris = mix(iris, [184, 119, 62], 0.59 * ease(1532, 1528, cap[..., 2]))
    # Return to a point just inside the globe, sealing the cap.
    cap[-1] -= normal * 0.2
    pts, fs = rings(cap)
    part("Iris" + label, fit_face(pts), fs, "Iris", iris.reshape(-1, 3))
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
        (0.41 + 0.33 * ease(11, 25, a)) * ease(1517, 1504, h) * ease(1400, 1425, h) * ease(54, 110, -y)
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
    p[:, 1] -= 1.37 * mouth * np.exp(-(((x - 22.3) / 7.8) ** 2))
    p[:, 2] += 0.47 * mouth * np.exp(-(((h - 1471.5) / 3.8) ** 2)) * ease(17, 4, a)
    obj = part("Visage • head and neck", p, f, "Carnation", flesh(v))
    for sign in [-1, 1]:
        eyes(sign)
    sphere, fs = globe((0, -138.5, 1466), (25, 10, 5))
    part("Lèvres • inner shadow", fit_face(sphere), fs, "Carnation", [146, 77, 43])
    return obj, (p, f)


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
        [275, 475, 150, 177, 57],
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
        [-2.7, 704],
        [-2.1, 686],
        [-1.64, 682],
        [-1.4, 664],
        [-1.04, 645],
        [-1.01, 516],
        [-0.989, 420],
        [-0.964, 339],
        [-0.902, 275],
        [-0.817, 258],
        [-0.644, 243],
        [-0.401, 234],
        [-0.22, 232],
        [0.06, 237],
        [0.164, 246],
        [0.284, 258],
        [0.394, 288],
        [0.429, 350],
        [0.461, 404],
        [0.513, 493],
        [0.649, 599],
        [0.86, 695],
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
    limit += ease(545, 675, limit) * (15 * np.sin(8 * a + 0.7) + 9 * np.sin(15 * a))
    # Use the same spacing over the skull and finer sampling around the rim.
    f = np.linspace(0.004, 1, rows)[:, None]
    yy = 154 + (limit - 154) * f**1.62
    cx, rx, rz, cz = curve(profile, yy).transpose(2, 0, 1)
    rz -= ease(174, 214, yy) * ease(330, 216, yy) * 29 * ease(0.32, 0.95, np.cos(a))
    flow = ease(237, 580, yy)
    theta = a + 0.056 * flow * np.sin(yy * 0.039 + 3 * a) + 0.018 * np.sin(a * 5 + yy * 0.016)
    rib = 1.05 * np.cos(19 * theta) + 0.46 * np.sin(32 * theta) + 0.26 * np.cos(43 * theta)
    ridge = (1.7 + flow * 4.1) * ease(164, 355, yy) * rib
    dx = (rx + ridge) * np.sin(a) + flow * 5 * np.sin(yy * 0.046 + a * 3)
    dx -= ease(66, 174, dx) * ease(247, 434, yy) * 15.5
    dz = (rz + ridge) * np.cos(a) + flow * 6 * np.sin(a * 6 + yy * 0.034)
    dz -= ease(560, 735, yy) * ease(-0.02, -0.75, np.cos(a)) * 36
    dz -= ease(400, 577, yy) * ease(-0.49, -1.22, np.sin(a)) * ease(0, 100, dz) * 55
    dz += ease(398, 610, yy) * ease(0.3, 0.76, np.sin(a)) * ease(0, 90, dz) * 34
    # Tailor the lower waves over the outer shoulder.
    dx += np.sign(dx) * ease(532, 667, yy) * ease(90, 145, abs(dx)) * 21
    # Seat the hairline on the actual brow and temples. Solve against the
    # sculpt rather than letting the rounded lip hang above the forehead.
    skull = BVHTree.FromPolygons(head[0].tolist(), head[1])
    fit = ease(316, 265, yy) * ease(108, 155, cz + dz) * ease(174, 233, yy)
    for j, i in zip(*np.where(fit > 0.001), strict=True):
        hit = skull.ray_cast((float(cx[j, i] + dx[j, i]), float(yy[j, i]), 310.0), (0.0, 0.0, -1.0))[0]
        if hit is not None:
            diff = hit.z + 1.15 + 0.15 * (limit[0, i] - yy[j, i]) - (cz[j, i] + dz[j, i])
            dz[j, i] += fit[j, i] * np.clip(diff, -40.0, 6.0)
    # Smooth the ridges left by the changing slope between the forehead
    # and the temples without pulling back the hairline.
    for _ in range(2):
        smoothed = np.zeros_like(dz)
        for i in range(cols):
            for j in [(i - 1) % cols, (i + 1) % cols]:
                smoothed[:, i] += np.interp(yy[:, i], yy[:, j], dz[:, j]) * 0.5
        dz += (smoothed - dz) * ease(310, 228, yy) * ease(90, 143, cz + dz) * 0.52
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
    pts = np.concatenate([outer, *rolls, inner[-1::-2], inner[:1]], axis=0)
    p, faces = rings(pts)

    def finish(p, n):
        x, y, z = p.T
        a = np.arctan2(x - 482, 50 - z)
        tone = 0.9 + 0.11 * np.cos(a * 21 + y * 0.05) + 0.09 * ease(677, 344, y)
        tone *= 0.80 + 0.20 * ease(-1, 1, -n[:, 1])
        return tint([53, 26, 23], tone)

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
            u = (i + rng.uniform(-0.24, 0.24)) / 54
            b = 1.011 - 2.513 * u
            root = up * np.cos(b) + gaze * np.sin(b)
            a = (-0.775 if sign < 0 else 0.378) + sign * (2.438 * u + 0.09 * np.sin(4 * u))
            down = 0.38 + 0.53 * u + 0.31 * rng.random()
            last = unit(np.array([np.sin(a), down, np.cos(a)]))
            t = np.linspace(0, 1, 40)
            scale = np.sin(t * np.pi)
            d = unit(
                (1.0 - t[:, None]) * root + t[:, None] * last + scale[:, None] * (0.18 + 0.29 * u) * up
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
            r = 1.56 + 2.76 * rng.random()
            off = (0.27 + 0.39 * rng.random()) * np.sin(np.pi * t) ** 0.37 * r
            off -= 2 * ease(0.703, 1, t) + 1.27 * ease(0.1, 0, t)
            path += off[:, None] * n
            bright = 0.81 + 0.48 * rng.random() if i % 2 else 0.72 + 0.43 * rng.random()
            lock(path, r, n, i * 0.33, bright, 0.34, True)
        # A row of tiny, feathered hairs grows from the forehead itself.
        # Trace the roots against the head, following the hairline near
        # the part. Then let the strands disappear into the crown.
        for i in range(83):
            t = np.linspace(0, 1, 13)
            a = -0.25 + sign * (0.008 + 0.594 * (i + rng.uniform(-0.43, 0.43)) / 82)
            phi = a + sign * (0.054 + 0.184 * rng.random()) * t
            u = meridian(angles, a)
            start = np.interp(u, np.arange(ncols), surface[-1, :, 1])
            wisps = rng.uniform(3.6, 12.3) + 2.3 * np.cos(i * 0.211)
            h = start + wisps - t * (wisps + 12.4 + rng.random() * 14) + 0.7 * np.sin(10 * t + 3 * a)
            path = np.array([on_scalp(an, v) for an, v in zip(phi, h, strict=True)])
            path[:, 1] = h
            for j, p in enumerate(path):
                q = skull.ray_cast((p[0], p[1], 317.0), (0.0, 0.0, -1.0))[0]
                if q is not None:
                    p[2] = max(p[2] if h[j] < start else q.z, q.z + 0.38)
            path[:, 2] += -0.68 + 1.42 * ease(0, 0.19, t) - 3.6 * ease(0.55, 1, t)
            for _ in range(2):
                path[1:-1] = 0.27 * (path[2:] + path[:-2]) + 0.46 * path[1:-1]
            lock(path, 0.14 + 0.28 * rng.random(), [0, 0, 1], i, 1.06 + 0.67 * rng.random(), 0.42, True)


def ringlets(surface, angles, skull):
    # Grow curved locks out of the scalp. Vary both the radius and the
    # transverse waves. Round profiles catch the terrace light from either side.
    vertices = []
    faces = []
    tones = []
    fibre = []

    def lock(path, width, reference, seed, highlight, flat=0.6, comb=False):
        a = np.linspace(0, 2 * np.pi, 6 if comb else 9, endpoint=False)[None, :]
        t = np.linspace(0, 1, len(path))[:, None]
        tang = unit(np.gradient(path, axis=0))
        side = unit(np.cross(tang, reference))
        normal = unit(np.cross(side, tang))
        r = (
            width
            * (0.035 + 0.965 * ease(0, 0.113 if comb else 0.33, t))
            * (1 - 0.96 * ease(0.73, 1, t))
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
        stop = vtx[-1, 1] + 26 + back * 41 + 36 * np.sin(i * 1.78)
        samples = np.linspace(start, stop, 44)
        path = curve(vtx[:, [1, 0, 1, 2]], samples)
        path[:, 1] = samples
        wave = np.sin((samples - 395) * (0.043 + 0.006 * np.sin(i)) + i * 1.23)
        curl = ease(260, 583, samples)
        off = -3 + (0.52 + 0.48 * np.sin(i * 3.609)) * 6 + curl * 2.5
        off += np.cos(samples * 0.06 + i * 1.67) * curl * 4.3
        off -= 8 * (1 - ease(218, 379, samples))
        off += ease(523, 751, samples) * back * 16.5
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
                [229, 382, 147],
                [285, 349, 154],
                [339, 338, 158],
                [421, 334, 152],
                [482, 348, 143],
                [526, 351, 132],
                [568, 364, 136],
                [608, 353, 145],
                [651, 341, 157],
                [695, 329, 182],
                [756, 298, 192],
            ]
            if sign < 0
            else [
                [227, 495, 164],
                [272, 536, 186],
                [321, 545, 192],
                [408, 554, 189],
                [489, 544, 181],
                [576, 569, 158],
                [636, 587, 177],
                [714, 589, 201],
                [758, 636, 207],
            ]
        )
        for i in range(9):
            stop = (747 if sign < 0 else 725) + 24 * np.cos(i * 2.7) - i * 5
            y = np.linspace(233 + i * 7, stop, 52)
            x, z = curve(guides, y, False).T
            c = ease(317, 547, y)
            # Curl further from the part. The two sides vary in depth,
            # taper and phase so there is no repeating scalloped outline.
            wave = 0.054 * y + 0.73 * i + sign * 0.66 * np.sin(0.033 * y + i)
            x += sign * (i * 4.67 + np.sin(wave) * (3.84 + 8.7 * c))
            x += 1.9 * np.cos(wave * 2.3) * ease(316, 418, y)
            z += -2 + i * (-1.2) + np.sin(y * 0.051 + 1.3 * i) * c * 11
            # Anchor the tendrils at the temples so the roots meet the main mass.
            if sign < 0:
                x += ease(370, 274, y) * i * 2.45
                z -= ease(376, 253, y) * i * 1.7
                x += 4.4 * ease(293, 414, y) * ease(666, 489, y)
                z += 7.6 * ease(290, 376, y) * ease(537, 441, y)
            lock(
                np.column_stack((x, y, z)),
                [2.4, 7, 10, 4, 5.4, 12, 4, 8, 2][i],
                [0, 0, 1],
                i + 0.34,
                (1.27 if sign < 0 else 0.96) + 0.28 * np.cos(i * 2.75),
            )
            if i % 2 == 0:
                small = (
                    x
                    + sign * (8 * np.sin(y * 0.029 + i * 0.5) - 5)
                    + 4 * np.sin(y * (0.074 - 0.003 * i))
                )
                accent = z + 12 + 9 * np.sin(y * 0.06 + i)
                lock(np.column_stack((small, y, accent)), 0.62, [0, 0, 1], i + 0.16, 1.43)
            if i % 3 != 2:
                fine_x = x - 6 * sign + np.sin(y * 0.15 + i) * 1.6
                fine_z = z + 6.7 + 4.1 * np.sin(0.09 * y + 2 * i)
                lock(np.column_stack((fine_x, y, fine_z)), 0.81, [0, 0, 1], i + 0.8, 1.47)
    locks = part(
        "Boucles • layered locks", np.concatenate(vertices), faces, "Chevelure", np.concatenate(tones)
    )
    flow = locks.data.attributes.new("_fibre", "FLOAT", "POINT")
    flow.data.foreach_set("value", np.concatenate(fibre).astype("f"))
    locks.data.update()


def left_fingers(flat, x, y, reach, rest):
    # Follow the knuckles over the far edge of the armrest. Using a moving
    # cross-section keeps each pad round even as it turns under the rail.
    guides = [
        [
            [0, 354, 1245, 483],
            [0.33, 336, 1249, 502],
            [0.59, 314, 1268, 514],
            [0.8, 302, 1286, 513],
            [1, 302, 1308, 508],
        ],
        [
            [0, 342, 1228, 494],
            [0.29, 306, 1237, 520],
            [0.52, 284, 1250, 530],
            [0.74, 271, 1280, 524],
            [1, 278, 1323, 504],
        ],
        [
            [0, 332, 1204, 495],
            [0.30, 295, 1212, 508],
            [0.53, 267, 1229, 516],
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
            axis + across * (1.76 * local_x * full)[:, None] + normal * (1.57 * local_y * full)[:, None]
        )
        w = ease(113, 144, r)[:, None]
        flat[active] += w * (posed - flat[active])
    return flat.T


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
    pigment = mix(pigment, [246, 186, 118], 0.26 * ease(114, 168, reach) * ease(10, 0, y))
    pigment = mix(pigment, [127, 64, 32], 0.46 * cuticle)
    pigment = mix(pigment, [229, 151, 108], 0.62 * nail)
    pigment = mix(pigment, [249, 184, 132], 0.62 * nail * ease(3.6, 6.8, along))
    pigment = mix(pigment, [123, 63, 31], 0.58 * ease(179, 195, reach) * (1.0 - nail))
    # Separate the knuckles and metacarpal tendons under the dorsal skin.
    ray = across * 0.306 + 0.19 * np.sin(reach * 0.053)
    knuckles = ease(29, 96, reach) * ease(132, 97, reach) * ease(13, -3, y) * (1 - thumb)
    ridge = np.cos(ray) + 0.52 * np.cos(0.58 * ray + 0.34)
    y -= 1.01 * ridge * knuckles
    pigment *= 1.0 + (0.073 * ridge * knuckles)[:, None]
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
            d += 21 * centre + 8 * ease(10, 50, reach) * ease(107, 63, reach) * ease(18, -24, across)
            # The pad near the wrist flattens against the lower knuckle.
            pad = ease(-5, 18, y) * ease(15, -19, x) * ease(10, 41, reach) * ease(97, 63, reach)
            d += 13.5 * pad
            v -= 6 * centre
            v += 11.0 * thumb * ease(62, 96, reach)
            d -= 6.2 * thumb * ease(65, 95, reach)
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
            label = "Main gauche • lower hand"
        p = lift(u, v, d)
        w = ease(44, 96, reach) * ease(196, 160, reach)
        # Relax high-curvature joints. Each finger has its own connectivity.
        for _ in range(7):
            avg = np.stack(
                [np.bincount(row, weights=c[col], minlength=len(p)) / degree for c in p.T], 1
            )
            p += 0.46 * w[:, None] * (avg - p)
        # Delicate creases across the finger joints.
        joint = np.exp(-(((reach - (last - 24)) / 2.6) ** 2)) + np.exp(
            -(((reach - (last - 54)) / 3.6) ** 2)
        )
        pigment_local = mix(pigment, [143, 73, 26], 0.38 * joint * ease(34, 6, y))
        if top:
            margin = 0.52 * ease(22, -32, across) * ease(25, 75, reach) * ease(184, 136, reach)
            pigment_local = mix(pigment_local, [133, 66, 31], margin)
            pigment_local = mix(pigment_local, [115, 57, 27], 0.3 * ease(25, 2, reach))
        if not top:
            pigment_local *= 0.89
            pigment_local = mix(pigment_local, [114, 62, 29], 0.58 * ease(118, 179, reach))
            pigment_local = mix(pigment_local, [96, 49, 21], 0.52 * little * phalanx)
        part(label, p, faces, "Carnation", pigment_local)
