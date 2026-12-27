# SPDX-License-Identifier: GPL-3.0-or-later
#
# This OutreCadre Blender script is free software. You can redistribute
# and/or modify it under version 3 of the GNU General Public License as
# published by the Free Software Foundation, or any later version.
# It is distributed without any warranty, including implied warranties
# of merchantability and fitness for a particular purpose.
# See ../docs/licenses/GPL-3.0.txt or https://www.gnu.org/licenses/.

"""Clothed seated study. All surfaces are built and exported by Blender."""

import numpy as np
from sculpt import face, hair, hands
from studio import (
    curve,
    ease,
    export,
    mix,
    part,
    rings,
    save,
    seat,
    shade_study,
    tint,
    unit,
    verify_fit,
)

TAU = 2 * np.pi


def swept(path, a, radius, thickness, reference=(0, 0, 1), follow=False, span=None):
    direction = unit(np.gradient(path, axis=0))
    if span:
        # The sleeve cannot follow every bend of a forearm of smaller
        # radius. Average the tangent over one band of cloth, using arc
        # length so a dense cuff cannot bias the angle at the elbow.
        arc = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
        weights = np.exp(-0.5 * ((arc[:, None] - arc[None, :]) / span) ** 2)
        direction = unit(weights @ np.gradient(path, axis=0))
    one = unit(np.cross(direction, reference))
    if follow:
        # Parallel transport the axes past the elbow to the wrist. An
        # almost horizontal forearm otherwise flips the entire cuff.
        for i in range(1, len(path)):
            one[i] = unit(one[i - 1] - np.dot(one[i - 1], direction[i]) * direction[i])
    two = unit(np.cross(one, direction))
    return (
        path[:, None, :]
        + one[:, None, :] * (np.cos(a) * radius)[..., None]
        + two[:, None, :] * (np.sin(a) * thickness)[..., None]
    )


def velvet(p, n):
    x, y, z = p.T
    a = np.arctan2(x - 479, 25 - z)
    gather = 0.91 + 0.14 * np.sin(48 * a - y * 0.016) + 0.088 * np.sin(79 * a + y * 0.024)
    opening = ease(961, 735, y) * ease(93, 179, z) * ease(603, 418, x)
    brocade = mix(
        [27, 20, 31],
        [126, 88, 38],
        opening * (0.63 + 0.16 * np.cos(a * 34 + y * 0.012) + 0.36 * np.sin(a * 83 - y * 0.026)),
    )
    gold = ease(1010, 827, y) * ease(119, 196, z) * ease(506, 371, x)
    lower = mix(brocade, [121, 95, 43], 0.34 * gold)
    collar = ease(819, 767, y) * ease(85, 176, z)
    return tint(mix(lower, [105, 80, 38], collar * 0.62), gather)


def bodice():
    a = np.arange(252)[None, :] * TAU / 252
    h = np.linspace(0, 1, 58)[:, None]
    # Layered neck binding, shoulder slope, bust, waist and hips.
    y, rx, depth, back, turn, shift = curve(
        [
            [0, 668, 219, 205, 193, 0.22, 493],
            [0.023, 675, 231, 218, 206, 0.22, 493],
            [0.052, 692, 236, 217, 212, 0.22, 491],
            [0.117, 723, 251, 239, 221, 0.21, 485],
            [0.235, 803, 250, 292, 232, 0.19, 472],
            [0.31, 852, 249, 316, 226, 0.16, 463],
            [0.402, 916, 243, 312, 213, 0.14, 454],
            [0.54, 998, 226, 268, 193, 0.12, 455],
            [0.67, 1085, 231, 267, 192, 0.112, 467],
            [0.8, 1175, 262, 284, 209, 0.091, 478],
            [1, 1360, 288, 298, 222, 0.07, 480],
        ],
        h,
    ).transpose(2, 0, 1)
    neckline = 38 + 56 * np.cos(a) - 36 * np.sin(a) - 40 * np.sin(a) ** 2
    neckline += 34 * ease(-0.34, -1, np.cos(a))
    neckline += 11 * np.cos(a * 2 + 0.5)
    neckline += (-6.7 + 8.8 * np.sin(a)) * ease(0.2, 0.81, np.cos(a))
    yy = y + neckline * ease(0.34, 0, h)
    fold = h * 4.2 + 0.96 * np.sin(a * 7 + h * 8) + a * 34
    ripple = 4.6 * np.sin(fold) + 1.9 * np.sin(1.97 * fold) + 4 * np.cos(a * 8.0 - h * 6)
    rr = ripple * ease(0.015, 0.13, h)
    rr += (
        4.6
        * np.sin(69 * a - 5 * h + np.sin(9 * a + 2 * h))
        * ease(0, 0.072, h)
        * ease(0.51, 0.19, h)
    )
    x = shift + (rx + rr) * np.sin(a)
    z = (np.where(np.cos(a) > 0, depth, back) + rr) * np.cos(a) + turn * (x - shift)
    z += 7 * np.cos(4 * a) * ease(0.65, 0.21, h) * ease(0.055, 0.222, h) * np.cos(a)
    pts = np.stack((x, yy, z), -1)
    core = pts[0].copy()
    core[:, 0] = 482 + (core[:, 0] - 482) * 0.69
    core[:, 1] = 835
    core[:, 2] *= 0.71
    p, f = rings(np.concatenate((core[None], pts)))
    part("Robe • fitted bodice", p, f, "Velours", velvet)
    binding(pts)
    return p, f


def binding(pts):
    # The gold cord doubles back on itself in repeating trefoils. Evaluate
    # the thread directly on the curved neckline and carry it over the back.
    vertices, faces, colours = [], [], []

    def stitch(name, theta, k, radius, tone):
        c = theta / TAU * pts.shape[1]
        a = np.floor(c).astype(int) % pts.shape[1]
        b = (a + 1) % pts.shape[1]
        f = (c - np.floor(c))[:, None]
        row0 = np.floor(k).astype(int)
        g = (k - row0)[:, None]
        guide = (1 - g) * ((1 - f) * pts[row0, a] + f * pts[row0, b]) + g * (
            (1 - f) * pts[row0 + 1, a] + f * pts[row0 + 1, b]
        )
        normal = np.column_stack((np.sin(theta), np.zeros_like(theta), np.cos(theta)))
        guide += normal * 1.28
        thread = swept(guide, np.arange(5)[None, :] * TAU / 5, radius, radius, normal)
        p, f = rings(thread)
        if name:
            part(name, p, f, "Galon", tone)
            return
        offset = sum(len(v) for v in vertices)
        vertices.append(p)
        faces.extend([[offset + j for j in loop] for loop in f])
        colours.append(np.broadcast_to(tone, p.shape))

    u = np.linspace(0, TAU, 113)
    for m, j in enumerate((0.28, 1.8, 3.6)):
        stitch("Liseré • piping " + str(m + 1), u, u * 0 + j, [1.38, 1.1, 1.64][m], [137, 94, 45])
    u = np.linspace(-1.46, 1.24, 900)
    stitch(
        "Lacs • braid",
        u + 0.016 * np.sin(102 * u),
        1.11 + 0.783 * np.cos(102 * u),
        0.78,
        [156, 105, 54],
    )
    lace = np.linspace(-1.51, 1.33, 846)
    stitch(
        None,
        lace + 0.024 * np.sin(74 * lace),
        2.83 + 0.92 * np.cos(74 * lace),
        0.86,
        [129, 88, 41],
    )

    # Embroidered loops fall onto the first pleats.
    loop = np.linspace(-0.961, 0.314, 736)
    scallop = 77 * loop
    stitch(
        None,
        loop + 0.027 * np.sin(scallop),
        5.32 + 1.52 * np.cos(scallop) + 0.19 * np.sin(5 * loop),
        0.78,
        [165, 119, 59],
    )
    # Fine gathered piping follows the folds below the binding.
    for i, start in enumerate(np.linspace(-0.89, 0.24, 25)):
        t = np.linspace(0, 1, 19)
        row = 3.4 + (12.0 + 3.1 * np.cos(3.15 * i)) * t
        theta = start + 0.024 * t + 0.019 * np.sin(0.3 + 4.0 * t + start * 5.0)
        stitch(None, theta, row, 0.598, [138, 100, 46])
    part("Entrelacs • needlework", np.vstack(vertices), faces, "Galon", np.vstack(colours))


def settle(points, t, panels):
    """Lay both thicknesses of the mantle over the shoulder and bodice."""
    from mathutils.bvhtree import BVHTree

    trees = [BVHTree.FromPolygons(p.tolist(), f) for p, f in panels]
    # Sweep a probe from the back, over the shoulder, down the front and
    # finally inside the crook of the elbow. The drape bridges small gaps.
    axis = unit(
        curve(
            [
                [0, 0, 0, -1],
                [0.20, 0.16, -0.11, -1],
                [0.28, 0.22, -0.65, -0.63],
                [0.343, 0.13, -1, 0],
                [0.41, 0.21, -0.59, 0.8],
                [0.51, 0.22, -0.16, 1],
                [0.69, 0, 0, 1],
                [0.81, -0.33, 0, 1],
                [0.94, -0.82, 0.02, 0.53],
                [1, -1, 0, 0.26],
            ],
            t[:, 0],
        )
    )
    floor = np.empty(points.shape[:2])
    for i in range(len(axis)):
        for j, pt in enumerate(points[i]):
            d = axis[i]
            offset = -1e3
            for tree in trees:
                hit = tree.ray_cast(pt + 202 * d, -d, 332)[0]
                if hit is not None:
                    offset = max(offset, np.dot(np.asarray(hit) - pt, d))
            floor[i, j] = np.clip(offset + 12.4, -49, 99)
    amount = ease(0.015, 0.108, t) * ease(0.99, 0.835, t)
    # Fair the offset under a contact constraint. A plain average
    # would cut straight across the high spots of the pleated bodice.
    ray = floor.copy()
    for _ in range(44):
        ray[1:-1] = 0.46 * ray[1:-1] + 0.27 * (ray[:-2] + ray[2:])
        ray = 0.46 * ray + 0.27 * (np.roll(ray, 1, 1) + np.roll(ray, -1, 1))
        ray = np.maximum(ray, floor)
    # The hem crosses a sharp change in surface normal at the shoulder.
    offset = ray * amount
    for _ in range(4):
        offset[1:-1] = 0.52 * offset[1:-1] + 0.24 * (offset[:-2] + offset[2:])
    position = points + axis[:, None, :] * offset[..., None]
    return position, axis[:, None, :]


def shawl(panels):
    # Draped silk passes behind the left shoulder, over the bodice and
    # under the opposite arm. Each rail runs the length of the garment.
    # The rounded weft closes both edges of every cross-section.
    guides = [
        [0.0, 375, 1090, -176, 517, 1198, -185],
        [0.08, 448, 987, -252, 625, 1119, -231],
        [0.19, 545, 812, -240, 735, 938, -218],
        [0.26, 593, 709, -199, 783, 805, -149],
        [0.31, 615, 656, -129, 801, 745, -55],
        [0.35, 657, 689, -35, 766, 721, 39],
        [0.39, 674, 699, 67, 781, 724, 133],
        [0.43, 629, 728, 156, 748, 749, 213],
        [0.49, 556, 758, 211, 677, 800, 251],
        [0.55, 489, 794, 249, 610, 842, 255],
        [0.61, 446, 850, 303, 559, 921, 291],
        [0.70, 382, 936, 338, 503, 1008, 321],
        [0.79, 323, 999, 316, 453, 1111, 326],
        [0.87, 251, 1001, 255, 355, 1190, 285],
        [0.95, 217, 1022, 146, 289, 1163, 198],
        [1.0, 232, 1030, 58, 278, 1151, 115],
    ]
    t = np.linspace(0, 1, 112)[:, None]
    section = curve(guides, t[:, 0], False)
    edge1 = section[:, :3]
    edge2 = section[:, 3:]
    a = np.arange(128)[None, :] * TAU / 128
    q = 0.5 - 0.5 * np.cos(a)
    centre = edge1[:, None, :] + (edge2 - edge1)[:, None, :] * q[..., None]
    centre, normal = settle(centre, t, panels)
    wave = (
        q * TAU * 8.21
        + 1.96 * np.sin(q * 4 + t * 10)
        + 0.32 * np.cos(q * 52 - t * 47)
        + 0.42 * np.sin(t * 39)
        + 0.46 * np.sin(q * 34)
    )
    pleats = (
        3.35 * np.sin(wave) + 1.6 * np.sin(wave * 2.17) + 1.4 * np.sin(q * 61 + 3 * np.cos(11 * t))
    )
    # Both faces follow the same pleat. Only their thickness changes sign
    # as the cross section wraps around each selvage.
    inset = 2.2 * np.cos(a * 4) * np.cos(2 * t) + 2.5 * np.sin(t * 21 + q * 8)
    dist = 3.2 * np.sin(a) + 0.38 * pleats + 0.65 * inset
    cloth = centre + normal * dist[..., None]
    cloth[..., 1] += 7.4 * ease(0.33, 0.415, t) * ease(0.53, 0.423, t) * ease(0.85, 0.26, q)
    cloth[..., 0] -= 12.0 * ease(0.421, 0.483, t) * ease(0.622, 0.523, t) * ease(0.76, 0.19, q)
    cloth[..., 1] -= 9.6 * ease(0.379, 0.453, t) * ease(0.532, 0.489, t)
    cloth[..., 0] -= 33.2 * ease(0.49, 0.562, t) * ease(0.74, 0.658, t)
    # The edge of the stole turns out as the silk settles on the shoulder.
    cloth[..., 0] += 10.2 * ease(0.351, 0.411, t) * ease(0.521, 0.433, t)
    cloth[..., 1] += 3.0 * ease(0.361, 0.403, t) * ease(0.481, 0.41, t)
    cloth[..., 1] -= 6.4 * ease(0.418, 0.468, t) * ease(0.552, 0.498, t)
    # Bring the loose ends of the stole nearer the shoulder and torso.
    tuck = 15.4 * ease(0.386, 0.462, t) * ease(0.55, 0.467, t) + 23.6 * ease(
        0.605, 0.663, t
    ) * ease(0.808, 0.708, t)
    cloth[..., 2] -= tuck * ease(0.709, 0.025, q)
    cloth[..., 2] += 19 * ease(0.01, 0.063, t) * ease(0.237, 0.105, t)
    cloth[..., 2] -= 22 * ease(0.597, 0.69, t) * ease(0.889, 0.799, t)
    # Round the return across the wrist before the two layers converge.
    tension = (0.72 * ease(0.688, 0.732, t) * ease(0.82, 0.766, t) * ease(0.71, 0.95, q))[..., None]
    for _ in range(6):
        cloth += tension * (0.5 * (np.roll(cloth, 1, 0) + np.roll(cloth, -1, 0)) - cloth)
    border = (0.046 + 0.98 * ease(0.38, 0.44, t) * ease(0.749, 0.458, t)) * ease(0.759, 0.232, q)
    ripple = (
        0.51
        + 0.156 * np.sin(wave - 0.23)
        + 0.064 * np.cos(31 * t + 3 * q)
        + 0.106 * np.cos(0.68 * wave + 0.8)
        + 0.29 * np.exp(-(((q - 0.28) / 0.149) ** 2))
    )
    colour = mix(
        [27, 21, 28], [173, 140, 65], border * (ripple + 0.11 * np.sin(80 * q + 13 * t) + 0.015)
    )
    colour *= 1.0 + 0.052 * pleats[..., None] + 0.245 * np.cos(136 * q + t * 14)[..., None]
    fine = np.sin(wave * 2.43 + 2.6 * np.cos(t * 19 + 4 * q))
    colour *= 1.0 + 0.175 * fine[..., None]
    # Diffuse light catches one side of the crease across the bust.
    cross = ease(0.425, 0.521, t) * ease(0.673, 0.547, t)
    colour *= 1.0 - 0.26 * cross[..., None]
    colour += (
        np.array([14, 14, 5])
        * (np.exp(-(((t - 0.63) / 0.111) ** 2)) * ease(0.48, 0.02, q))[..., None]
    )
    # Join matching points across the hem. A fan spanning the whole
    # undulating cut can cross the folds.
    vertices, faces = rings(cloth, cap=False)
    width = cloth.shape[1]
    for start in (0, len(vertices) - width):
        for i in range(width // 2):
            strip = [start + j % width for j in (i, i + 1, -i - 1, -i)]
            faces.append(list(dict.fromkeys(strip)))
    part("Étole • folded mantle", vertices, faces, "Damas", colour.reshape(-1, 3))


def skirt():
    a = np.arange(136)[None, :] * TAU / 136
    t = np.linspace(0, 1, 101)[:, None]
    yy, rx, near, far, amp = curve(
        [
            [0, 1080, 192, 236, -164, 2],
            [0.038, 1092, 288, 298, -195, 4],
            [0.076, 1123, 335, 338, -216, 6],
            [0.13, 1173, 373, 389, -237, 9],
            [0.185, 1211, 397, 405, -241, 11],
            [0.231, 1248, 409, 516, -242, 14],
            [0.27, 1300, 423, 711, -241, 17],
            [0.322, 1388, 414, 795, -238, 22],
            [0.355, 1467, 410, 806, -230, 24],
            [0.382, 1510, 407, 810, -212, 26],
            [0.40, 1536, 406, 813, -161, 27],
            [0.422, 1550, 405, 816, -76, 27],
            [0.438, 1551.7, 404, 818, 60, 28],
            [0.456, 1551.86, 403, 820, 211, 28],
            [0.478, 1552.1, 402, 823, 336, 28],
            [0.504, 1561, 401, 828, 362, 28],
            [0.54, 1614, 400, 837, 365, 28],
            [0.617, 1714, 400, 854, 327, 30],
            [0.74, 1957, 401, 869, 253, 32],
            [0.92, 2203, 430, 902, 201, 43],
            [1, 2301, 462, 918, 174, 51],
        ],
        t,
    ).transpose(2, 0, 1)
    # The folds spread over the knees, compress on the seat, then fall
    # vertically from the front moulding. Allow for the armrest at right.
    flow = 18 * a + 0.76 * np.sin(a * 4 + 2.4 * t) + 0.95 * np.cos(t * 4.4 + a * 2)
    flutes = (
        0.77 * np.sin(flow)
        + 0.29 * np.sin(2 * flow + 0.64)
        + 0.21 * np.cos(a * 8)
        - 0.14 * np.cos(4 * flow)
    )
    contact = ease(0.36, 0.43, t) * ease(0.603, 0.54, t) * ease(0.1, -0.6, np.cos(a))
    flare = amp * flutes * (1 - 0.79 * contact)
    centre = 0.5 * (near + far)
    sweep = curve(
        [
            [0, 0],
            [0.28, 242],
            [0.35, 310],
            [0.40, 368],
            [0.49, 476],
            [0.526, 502],
            [0.62, 522],
            [0.93, 588],
            [1, 616],
        ],
        t,
    )[:, :, 0]
    centre += (sweep - centre) * ease(0.255, 0.325, t)
    z = centre + (np.where(np.cos(a) > 0, near - centre, centre - far) + flare) * np.cos(a)
    z += 31 * ease(0.023, 0.25, t) * np.cos(5 * a + 1) * ease(0, 0.95, np.cos(a))
    x = 478 + (rx + flare) * np.sin(a) - 11 * ease(0.04, 0.23, t) * ease(0.41, 0.29, t)
    side = ease(190, 350, x - 478) * ease(392, 231, z) * ease(0.03, 0.20, t)
    x -= (65 + 20 * ease(248, 69, z)) * side
    x += (
        (94 + 14 * ease(240, 90, z))
        * ease(188, 342, 478 - x)
        * ease(448, 261, z)
        * ease(0.05, 0.216, t)
    )
    front = curve(
        [
            [0, 1080],
            [0.27, 1300],
            [0.322, 1388],
            [0.40, 1492],
            [0.48, 1571],
            [0.54, 1640],
            [0.62, 1732],
            [0.74, 1957],
            [1, 2301],
        ],
        t,
    )[:, :, 0]
    y = yy + (front - yy) * ease(289, 496, z) * ease(0.29, 0.36, t)
    y += ease(0.06, 0.24, t) * ease(0.355, 0.246, t) * (49 * np.sin(a) ** 2 + 13 * np.cos(a * 5))
    y += ease(0.8, 1, t) * 3 * (np.cos(7 * a) - 1)
    # Fair the folds around the front edge without moving the seat's contact patch.
    grid = np.stack((x, y, z), -1)
    right = ease(290, 375, abs(x - 478))
    edge = ease(0.328, 0.424, t) * ease(0.628, 0.509, t)
    factor = (right * edge * 0.71)[..., None]
    for _ in range(19):
        smooth = sum(np.roll(grid, j, axis=axis) for axis in [0, 1] for j in [-1, 1]) * 0.25
        grid += factor * (smooth - grid)
    # Rest on the seat, then turn down around its rounded front edge.
    _, h, depth = grid.transpose(2, 0, 1)
    seat = 1551.25 + 0.007 * np.maximum(depth - 333, 0) ** 2
    h -= ease(0.31, 0.377, t) * ease(0.62, 0.51, t) * np.logaddexp(0, (h - seat) * 2) / 2
    colour = tint([38, 30, 29], (0.94 + 0.26 * flutes).ravel())
    part("Jupe • gathered silk", *rings(grid), "Velours", colour)


def rail():
    # The curved walnut armrest under the hands runs toward the right
    # side of the seat. Turn its outside end back to meet the side post.
    phi = np.arange(36)[None, :] * TAU / 36
    t = np.linspace(0, 1, 61)[:, None]
    pts = curve(
        [
            [0, 272, 1175, 446],
            [0.032, 291, 1179, 452],
            [0.29, 505, 1191, 461],
            [0.545, 738, 1202, 445],
            [0.605, 811, 1214, 408],
            [0.688, 867, 1223, 318],
            [0.82, 881, 1216, 111],
            [0.93, 872, 1195, -102],
            [1, 861, 1178, -281],
        ],
        t[:, 0],
        False,
    )
    rx = (41 + 2 * np.cos(4 * phi)) * (0.38 + 0.62 * ease(0, 0.047, t))
    ry = (21 + 2 * np.cos(4 * phi)) * (0.50 + 0.5 * ease(0, 0.038, t))
    pts[:, 1] -= 3.55
    rim = swept(pts, phi, rx, ry, (0, 1, 0))
    grain = np.sin(6 * phi + 2 * np.sin(7 * t) + np.cos(16 * t) * 0.3)
    colour = tint([99, 54, 30], (0.9 + 0.09 * grain + 0.11 * np.cos(18 * phi)).ravel())
    part("Accoudoir • walnut armrest", *rings(rim), "Noyer", colour)
    # One console and a swept bracket share the load at the front.
    core = np.array(
        [pts[45], [884, 1255, 220], [885, 1341, 211], [884, 1488, 185], [875, 1556, 182]]
    )
    center = curve(np.column_stack((np.arange(len(core)), core)), np.linspace(0, 4, 30))
    r = curve(
        [
            [0, 20],
            [0.61, 35],
            [1, 31],
            [1.15, 33],
            [1.34, 22],
            [2.02, 18],
            [2.65, 24],
            [3, 31],
            [3.18, 31],
            [3.42, 22],
            [3.78, 33],
            [4, 33],
        ],
        np.linspace(0, 4, 30),
    )
    post = swept(center, phi, r, r)
    part("Console • walnut support", *rings(post), "Noyer", [107, 55, 30])
    arc = curve(
        [
            [0, 888, 1438, 192],
            [1, 882, 1350, 238],
            [2, 867, 1285, 315],
            [3, 826, 1241, 398],
            [4, 762, 1210, 434],
        ],
        np.linspace(0, 4, 31),
    )
    brace = swept(arc, phi, 14, 20, (1, 0, 0), True)
    part("Aisselier • knuckle", *rings(brace), "Noyer", [107, 55, 30])
    # The lower, open side curves beneath the far sleeve and into the
    # opposite stile. The hands remain free at the front of the rail.
    other = curve(
        [
            [0, 99, 1178, -281],
            [1, 72, 1182, -118],
            [2, 58, 1187, 90],
            [3, 61, 1189, 237],
            [4, 100, 1184, 355],
            [5, 190, 1177, 428],
            [6, 286, 1177, 447],
        ],
        np.linspace(0, 6, 65),
        False,
    )
    arm = swept(other, phi, 34 + 1.7 * np.cos(4 * phi), 19 + 1.7 * np.cos(4 * phi), (0, 1, 0))
    part("Traverse • left return", *rings(arm), "Noyer", [100, 55, 30])
    center[:, 0] = 960 - center[:, 0]
    center[:, 1] -= 38 * ease(1485, 1248, center[:, 1])
    part("Console • far side", *rings(swept(center, phi, r, r)), "Noyer", [107, 55, 30])
    arc[:, 0] = 960 - arc[:, 0]
    arc[:, 1] -= 30 * ease(1439, 1207, arc[:, 1])
    part(
        "Aisselier • far side",
        *rings(swept(arc, phi, 14, 20, (1, 0, 0), True)),
        "Noyer",
        [107, 55, 30],
    )


def sleeves():
    # Three-quarter turn of the torso. The elbow of the far sleeve is
    # foreshortened. Both forearms come forward to the crossed wrists.
    far = [
        [0, 371, 653, -24, 22, 28],
        [0.041, 338, 723, -45, 69, 68],
        [0.114, 277, 769, -46, 101, 88],
        [0.246, 268, 864, -29, 89, 101],
        [0.38, 234, 963, 27, 97, 109],
        [0.48, 194, 1030, 112, 108, 113],
        [0.546, 173, 1055, 168, 102, 110],
        [0.654, 183, 1051, 283, 98, 96],
        [0.765, 224, 1042, 379, 72, 77],
        [0.864, 251, 1034, 455, 64, 62],
        [0.938, 288, 1032, 499, 55, 55],
        [1, 302, 1028, 507, 47, 53],
    ]
    near = [
        [0, 599, 656, 48, 18, 29],
        [0.055, 661, 709, 69, 78, 87],
        [0.124, 703, 768, 109, 111, 105],
        [0.274, 733, 860, 127, 113, 119],
        [0.407, 769, 998, 131, 114, 134],
        [0.50, 786, 1083, 163, 126, 120],
        [0.573, 757, 1117, 239, 105, 109],
        [0.674, 655, 1133, 347, 88, 75],
        [0.78, 587, 1121, 392, 76, 64],
        [0.865, 513, 1120, 405, 69, 58],
        [0.95, 479, 1116, 414, 61, 56],
        [1, 436, 1110, 422, 57, 48],
    ]
    for side, path in enumerate((far, near)):
        # Dense rings follow the bright, closely packed folds near the wrist.
        # The broad upper arm needs fewer cross sections.
        t = np.r_[np.linspace(0, 0.603, 70, endpoint=False), np.linspace(0.603, 1, 202)][:, None]
        a = np.arange(88)[None, :] * TAU / 88
        section = curve(path, t[:, 0], False)
        line = section[:, :3]
        # Tighter, uneven pleats of brocade collect near the cuffs.
        turns = (
            2.8 * np.sin(3 * a + 11 * t)
            + 1.62 * np.cos(a * 2 - 11 * t)
            + t * (251 if side else 180)
            + 3.6 * np.sin(6 * t + a)
        )
        turns += (
            1.11 * np.sin(t * 42 + a * 2.0)
            + 0.52 * np.cos(t * 66 - 4 * a)
            + 0.43 * np.sin(8 * a + 23 * t)
        )
        turns += side * (0.53 * np.sin(6 * a - 17 * t) + 0.81 * np.cos(t * 33))
        turns += (3.16 + 2.15 * side) * np.sin(a * 2.0 - t * 4.6) - side * 21.1 * np.cos(a + 1.05)
        if not side:
            turns += 12.6 * np.sin(a - 2.53 + t * 4.5)
        turns += side * (0.7 * np.sin(5 * a + t * 18) + 0.39 * np.cos(9 * a - 24 * t))
        velvet_fold = (np.sin(11 * a + 6 * t) + 0.60 * np.cos(17 * a + 3 * t)) * ease(0.62, 0.18, t)
        gather = ease(0.54, 0.764, t) * ease(0.99, 0.945, t)
        secondary = 1.58 * turns - 3.2 * np.cos(6 * a + 31 * t)
        ripples = (
            gather * (np.sin(turns) + 0.34 * np.cos(turns * 1.43) + 0.13 * np.sin(secondary))
            + 0.86 * velvet_fold
        )
        band = ease(0.96, 0.982, t) - ease(0.983, 1, t)
        variation = (ripples * 2.33 + 2.58 * np.sin(6 * a + 12 * t) + band * 2.46) * ease(
            0, 0.12, t
        )
        points = swept(
            line,
            a,
            section[:, 3:4] + variation,
            section[:, 4:] + variation,
            (1, 0, 0),
            follow=True,
            span=60,
        )
        if not side:
            # A slight compression at the far cuff leaves space for the knuckles.
            x, y, _ = points.transpose(2, 0, 1)
            points[..., 0] += 9.5 * ease(0.834, 0.967, t)
            points[..., 1] -= 4.8 * ease(1031, 1081, y) * ease(235, 285, x)
        else:
            # The brocade compresses where the wrist meets the wooden rail.
            x, y, z = points.transpose(2, 0, 1)
            upper = 1161.6 + 0.043 * (x - 365)
            y -= ease(320, 424, z) * ease(769, 650, x) * np.logaddexp(0, (y - upper) / 5) * 5
        shiny = (
            0.61
            + 0.29 * np.sin(turns)
            + 0.15 * np.cos(2 * turns - 1.3)
            + 0.15 * np.cos(a * 14 + 4 * t)
        )
        shiny += 0.075 * np.sin(secondary) + 0.063 * np.cos(a * 15 - 34 * t)
        pigment = mix(
            [16, 11, 27], [94, 46, 15], ease(0.703 if side else 0.693, 0.821 if side else 0.887, t)
        )
        edge = np.maximum(0, np.sin(turns + 1.21))
        peak = 0.325 * ease(0.49, 1.25, shiny) + 0.87 * edge**6.5
        crest = (
            peak
            * (0.741 if side else 0.79)
            * gather
            * ease(0.613 if side else 0.64, 0.813 if side else 0.842, t)
        )
        pigment = mix(pigment, [231, 171, 73], crest)
        pigment *= 1.0 + (0.083 * ripples + 0.064 * np.cos(2 * turns) * gather)[..., None]
        # Velvet at the seam absorbs the light reflected from the cuff.
        if side:
            x, y, z = points.transpose(2, 0, 1)
            shade = 1.25 * ease(1056, 1165, y) * ease(78, 271, z)
            shade += ease(564, 474, x) * ease(192, 318, z)
            pigment *= 1.0 - 0.255 * shade[..., None]
        else:
            x, y, z = points.transpose(2, 0, 1)
            bandlight = ease(145, 331, z) * ease(475, 363, z)
            pigment *= (1.0 - 0.349 * ease(1026, 1098, y) - 0.175 * bandlight)[..., None]
        # Tiny alternate highlights in the exposed brocade.
        glint = np.maximum(0, np.cos(1.82 * turns - a * 3)) ** 9
        serge = ease(0.68, 0.83, t) * ease(0.991, 0.937, t)
        pigment *= 1.0 + (serge * (0.138 * glint - 0.052 * np.sin(7 * a + 26 * t)))[..., None]
        # A vertical opening in the upper sleeve shows the lining.
        braid = 0.22 + 0.033 * np.sin(a + side)
        inset = ease(0.056, 0.032, abs(t - braid)) * ease(0.08, 0.75, np.cos(a - 0.96))
        pigment = mix(pigment, [109, 65, 28], inset * 0.83)
        if not side:
            cuff = ease(0.919, 0.954, t) * (0.624 + 0.241 * np.sin(201 * t + 1.2 * np.cos(4 * a)))
            pigment = mix(pigment, [163, 106, 34], cuff)
        pigment = mix(pigment, [120, 79, 33], band * 0.975)
        if side:
            # The upper opening of the nearer sleeve exposes a sliver of the lining.
            x, y, z = points.transpose(2, 0, 1)
            opening = ease(41, 13, abs(y - 880 + 0.75 * (x - 682) + 6.5 * np.sin(x * 0.026)))
            opening *= ease(141, 54, abs(x - 674)) * ease(124, 193, z) * ease(0.49, 0.27, t)
            pigment = mix(
                pigment,
                [152, 99, 36],
                opening
                * (
                    0.498
                    + 0.124 * np.sin(9 * a + 31 * t)
                    + 0.137 * np.cos(23 * a + 17 * t)
                    + 0.093 * np.cos(45 * a + 143 * t)
                ),
            )
            centre = y - 880 + 0.75 * (x - 682) + 6.5 * np.sin(x * 0.026)
            thread = np.exp(-(((centre + 28) / 4.5) ** 2)) + 0.6 * np.exp(
                -(((centre - 24) / 4.1) ** 2)
            )
            pigment = mix(
                pigment,
                [143, 105, 51],
                0.76
                * thread
                * ease(135, 48, abs(x - 679))
                * ease(124, 195, z)
                * ease(0.49, 0.27, t),
            )
        part(
            "Manche • " + ("left" if side else "right"),
            *rings(points),
            "Brocart",
            pigment.reshape(-1, 3),
        )
        for j in [-2, -5, -9]:
            path = points[j] + unit(points[j] - line[j]) * 1.2
            path = np.concatenate((path, path[:1]))
            ring = swept(
                path, np.arange(6)[None, :] * TAU / 6, 1.56, 1.56, unit(line[j] - line[j - 1])
            )
            part("Poignet • soutache", *rings(ring), "Galon", [125, 73, 32])

    return rings(points)


def assemble():
    model, head, pigments_mm = face()
    hair(head)
    dress = bodice()
    skirt()
    arm = sleeves()
    shawl([head, dress, arm])
    hands()
    seat()
    rail()
    verify_fit()
    shade_study({model.data.name: pigments_mm})
    export("joconde-3d")
    save(
        "La-Joconde",
        model,
        "Mona Lisa after Leonardo da Vinci. Three-dimensional interpretation. "
        "Play the timeline for the seated movement. Frame 1 holds the painted pose. "
        "Inspect the relief in solid lighting or render the scene from the easel camera.",
    )


if __name__ == "__main__":
    assemble()
