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
    verify_hands,
)

TAU = 2 * np.pi


def swept(path, a, radius, thickness, reference=(0, 0, 1), follow=False):
    direction = unit(np.gradient(path, axis=0))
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
        [1.0, 232, 1030, 58, 274, 1086, 115],
    ]
    t = np.linspace(0, 1, 112)[:, None]
    section = curve(guides, t[:, 0], False)
    edge1 = section[:, :3]
    edge2 = section[:, 3:]
    a = np.arange(127)[None, :] * TAU / 127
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
    inset = 2.2 * np.cos(a * 4 + 2 * t) + 2.5 * np.sin(t * 21 + q * 8)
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
    part("Étole • folded mantle", *rings(cloth), "Damas", colour.reshape(-1, 3))


def skirt():
    a = np.arange(136)[None, :] * TAU / 136
    t = np.linspace(0, 1, 65)[:, None]
    yy, rx, near, far, amp = curve(
        [
            [0, 1080, 192, 236, -164, 2],
            [0.038, 1092, 288, 298, -195, 4],
            [0.076, 1123, 335, 338, -216, 6],
            [0.13, 1173, 373, 389, -237, 9],
            [0.185, 1211, 397, 405, -241, 11],
            [0.231, 1248, 409, 516, -242, 14],
            [0.27, 1300, 423, 711, -241, 17],
            [0.322, 1388, 423, 795, -229, 20],
            [0.39, 1475, 411, 807, -207, 24],
            [0.436, 1542, 402, 818, -142, 26],
            [0.538, 1654, 391, 834, 125, 27],
            [0.74, 1957, 387, 869, 127, 32],
            [0.92, 2203, 431, 902, 92, 46],
            [1, 2280, 456, 918, 81, 51],
        ],
        t,
    ).transpose(2, 0, 1)
    # Broader knees, then deep alternating knife pleats at the hem.
    flow = 18 * a + 0.76 * np.sin(a * 4 + 2.4 * t) + 0.95 * np.cos(t * 4.4 + a * 2)
    flutes = (
        0.77 * np.sin(flow)
        + 0.29 * np.sin(2 * flow + 0.64)
        + 0.21 * np.cos(a * 8)
        - 0.14 * np.cos(4 * flow)
    )
    flare = amp * flutes
    x = 478 + (rx + flare) * np.sin(a) - 23 * ease(0.04, 0.29, t) * ease(0.41, 0.29, t)
    d = 0.5 * (near - far)
    z = 0.5 * (near + far) + (d + flare) * np.cos(a)
    z += 31 * ease(0.023, 0.25, t) * np.cos(5 * a + 1) * ease(0, 0.95, np.cos(a))
    y = yy + ease(0.06, 0.24, t) * ease(0.72, 0.28, t) * (49 * np.sin(a) ** 2 + 13 * np.cos(a * 5))
    y += ease(0.80, 1, t) * 8 * np.cos(7 * a)
    colour = tint([38, 30, 29], (0.87 + 0.24 * flutes).ravel())
    part("Jupe • gathered silk", *rings(np.stack((x, y, z), -1)), "Velours", colour)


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
            [0.605, 795, 1214, 415],
            [0.688, 829, 1223, 317],
            [0.82, 847, 1216, 104],
            [0.93, 825, 1195, -104],
            [1, 808, 1178, -272],
        ],
        t[:, 0],
        False,
    )
    rx = (41 + 2 * np.cos(4 * phi)) * (0.38 + 0.62 * ease(0, 0.047, t))
    ry = (21 + 2 * np.cos(4 * phi)) * (0.50 + 0.5 * ease(0, 0.038, t))
    pts[:, 1] -= 1.73
    rim = swept(pts, phi, rx, ry, (0, 1, 0))
    grain = np.sin(6 * phi + 2 * np.sin(7 * t) + np.cos(16 * t) * 0.3)
    colour = tint([81, 43, 23], (0.88 + 0.09 * grain + 0.11 * np.cos(18 * phi)).ravel())
    part("Accoudoir • walnut armrest", *rings(rim), "Noyer", colour)
    for base in (pts[34], pts[45]):
        core = np.array(
            [
                base,
                base + [4, 15, 0],
                base + [12, 61, -8],
                base + [12, 216, -81],
                [801, 1563, base[2] - 138],
            ]
        )
        center = curve(np.column_stack((np.arange(len(core)), core)), np.linspace(0, 4, 24))
        r = curve(
            [
                [0, 22],
                [0.63, 37],
                [1.18, 25],
                [1.67, 20],
                [2.02, 27],
                [2.65, 17],
                [3.58, 19],
                [4, 31],
            ],
            np.linspace(0, 4, 24),
        )
        post = swept(center, phi, r, r)
        part("Console • walnut support", *rings(post), "Noyer", [76, 39, 23])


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
            line, a, section[:, 3:4] + variation, section[:, 4:] + variation, (1, 0, 0), follow=True
        )
        if not side:
            # A slight compression at the far cuff leaves space for the knuckles.
            x, y, _ = points.transpose(2, 0, 1)
            points[..., 0] += 9.5 * ease(0.834, 0.967, t)
            points[..., 1] -= 4.8 * ease(1031, 1081, y) * ease(235, 285, x)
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
    model, head = face()
    hair(head)
    dress = bodice()
    skirt()
    arm = sleeves()
    shawl([head, dress, arm])
    hands()
    seat()
    rail()
    verify_hands()
    shade_study()
    export("joconde-3d")
    save(
        "La-Joconde",
        model,
        "Mona Lisa after Leonardo da Vinci. Three-dimensional interpretation. "
        "Inspect the relief with solid lighting, or use the easel camera for the painted study.",
    )


if __name__ == "__main__":
    assemble()
