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
    return tint(
        [43, 34, 30], 0.88 + 0.10 * np.sin(a * 34 - y * 0.011) + 0.17 * np.cos(a * 67 + y * 0.018)
    )


def bodice():
    a = np.arange(176)[None, :] * TAU / 176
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
    yy = y + neckline * ease(0.34, 0, h)
    fold = h * 4.2 + 0.96 * np.sin(a * 7 + h * 8) + a * 34
    ripple = 4.6 * np.sin(fold) + 1.9 * np.sin(1.97 * fold) + 4 * np.cos(a * 8.0 - h * 6)
    rr = ripple * ease(0.015, 0.13, h)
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
        guide += normal * 1.73
        thread = swept(guide, np.arange(5)[None, :] * TAU / 5, radius, radius, normal)
        part(name, *rings(thread), "Galon", tone)

    u = np.linspace(0, TAU, 113)
    for m, j in enumerate((0.28, 1.8, 3.6)):
        stitch("Liseré • piping " + str(m + 1), u, u * 0 + j, [1.38, 1.1, 1.64][m], [147, 97, 44])
    u = np.linspace(-1.46, 1.24, 635)
    stitch(
        "Lacs • braid", u + 0.016 * np.sin(102 * u), 1.03 + 0.58 * np.cos(102 * u), 0.93, [156, 105, 54]
    )
    lace = np.linspace(-1.51, 1.33, 516)
    stitch(
        "Entrelacs • needlework",
        lace + 0.029 * np.sin(57 * lace),
        2.64 + 0.723 * np.cos(57 * lace),
        0.93,
        [137, 91, 41],
    )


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
            floor[i, j] = np.clip(offset + 16.2, -49, 99)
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
    return points + axis[:, None, :] * offset[..., None], axis[:, None, :]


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
        [0.35, 623, 634, -35, 775, 714, 39],
        [0.39, 635, 634, 67, 772, 721, 133],
        [0.43, 623, 656, 155, 771, 756, 213],
        [0.49, 572, 704, 211, 715, 787, 251],
        [0.55, 519, 761, 249, 657, 837, 255],
        [0.61, 461, 841, 303, 606, 929, 291],
        [0.70, 393, 936, 338, 530, 1024, 321],
        [0.79, 323, 999, 316, 453, 1111, 326],
        [0.87, 251, 1001, 255, 355, 1190, 285],
        [0.95, 217, 1022, 146, 289, 1163, 198],
        [1.0, 232, 1030, 58, 274, 1086, 115],
    ]
    t = np.linspace(0, 1, 112)[:, None]
    section = curve(guides, t[:, 0], False)
    edge1 = section[:, :3]
    edge2 = section[:, 3:]
    a = np.arange(96)[None, :] * TAU / 96
    q = 0.5 - 0.5 * np.cos(a)
    centre = edge1[:, None, :] + (edge2 - edge1)[:, None, :] * q[..., None]
    centre, normal = settle(centre, t, panels)
    wave = q * TAU * 5.9 + 1.85 * np.sin(q * 4 + t * 10) + 0.42 * np.sin(t * 39) + 0.46 * np.sin(q * 34)
    pleats = 3.35 * np.sin(wave) + 1.6 * np.sin(wave * 2.17) + 1.4 * np.sin(q * 61 + 3 * np.cos(11 * t))
    inset = 2.2 * np.cos(a * 4 + 2 * t) + 2.5 * np.sin(t * 21 + q * 8)
    dist = 6.2 * np.sin(a) + pleats + inset
    cloth = centre + normal * dist[..., None]
    border = (0.23 + 0.77 * ease(0.26, 0.44, t) * ease(0.74, 0.48, t)) * ease(0.48, 0.055, q)
    colour = mix([36, 29, 27], [132, 89, 38], border)
    colour *= 1.0 + 0.041 * pleats[..., None] + 0.085 * np.cos(82 * q + t * 14)[..., None]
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
    rim = swept(pts, phi, rx, ry, (0, 1, 0))
    grain = np.sin(6 * phi + 2 * np.sin(7 * t) + np.cos(16 * t) * 0.3)
    colour = tint([66, 36, 21], (0.88 + 0.09 * grain + 0.11 * np.cos(18 * phi)).ravel())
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
            [[0, 22], [0.63, 37], [1.18, 25], [1.67, 20], [2.02, 27], [2.65, 17], [3.58, 19], [4, 31]],
            np.linspace(0, 4, 24),
        )
        post = swept(center, phi, r, r)
        part("Console • walnut support", *rings(post), "Noyer", [76, 39, 23])


def sleeves():
    # Three-quarter turn of the torso. The elbow of the far sleeve is
    # foreshortened. Both forearms come forward to the crossed wrists.
    far = [
        [0, 371, 653, -24, 22, 28],
        [0.041, 344, 686, -37, 87, 91],
        [0.114, 297, 756, -33, 114, 115],
        [0.246, 265, 833, -20, 104, 105],
        [0.38, 216, 960, 26, 108, 113],
        [0.48, 175, 1040, 111, 115, 117],
        [0.546, 165, 1066, 167, 109, 118],
        [0.654, 181, 1063, 279, 108, 103],
        [0.765, 213, 1045, 379, 91, 94],
        [0.864, 259, 1027, 455, 79, 76],
        [0.938, 287, 1019, 493, 61, 54],
        [1, 311, 1021, 504, 53, 43],
    ]
    near = [
        [0, 599, 656, 48, 18, 29],
        [0.055, 637, 689, 72, 79, 89],
        [0.124, 682, 753, 95, 109, 103],
        [0.274, 719, 842, 111, 117, 119],
        [0.407, 759, 991, 122, 113, 136],
        [0.50, 768, 1076, 165, 118, 115],
        [0.573, 745, 1116, 242, 108, 107],
        [0.674, 679, 1113, 343, 111, 96],
        [0.78, 615, 1109, 392, 99, 88],
        [0.865, 561, 1106, 421, 88, 81],
        [0.95, 526, 1099, 443, 65, 56],
        [1, 505, 1097, 456, 54, 48],
    ]
    for side, path in enumerate((far, near)):
        t = np.linspace(0, 1, 186)[:, None]
        a = np.arange(76)[None, :] * TAU / 76
        section = curve(path, t[:, 0], False)
        line = section[:, :3]
        # Tighter, uneven pleats of brocade collect near the cuffs.
        turns = (
            2.8 * np.sin(3 * a + 11 * t)
            + 1.62 * np.cos(a * 2 - 11 * t)
            + t * 161
            + 3.6 * np.sin(6 * t + a)
        )
        turns += (
            0.87 * np.sin(t * 47 + a * 2)
            + 0.52 * np.cos(t * 66 - 4 * a)
            + 0.22 * np.sin(8 * a + 23 * t)
        )
        turns += side * (0.53 * np.sin(6 * a - 17 * t) + 0.81 * np.cos(t * 33))
        velvet_fold = (np.sin(11 * a + 6 * t) + 0.60 * np.cos(17 * a + 3 * t)) * ease(0.62, 0.18, t)
        gather = ease(0.49, 0.76, t) * ease(0.99, 0.945, t)
        secondary = 1.58 * turns - 3.2 * np.cos(6 * a + 31 * t)
        ripples = (
            gather * (np.sin(turns) + 0.64 * np.cos(turns * 1.43) + 0.13 * np.sin(secondary))
            + 0.86 * velvet_fold
        )
        band = ease(0.96, 0.982, t) - ease(0.983, 1, t)
        variation = (ripples * 3.27 + 2.4 * np.sin(6 * a + 12 * t) + band * 3.2) * ease(0, 0.12, t)
        points = swept(
            line, a, section[:, 3:4] + variation, section[:, 4:] + variation, (1, 0, 0), follow=True
        )
        shiny = (
            0.61 + 0.29 * np.sin(turns) + 0.15 * np.cos(2 * turns - 1.3) + 0.15 * np.cos(a * 14 + 4 * t)
        )
        shiny += 0.075 * np.sin(secondary) + 0.063 * np.cos(a * 15 - 34 * t)
        pigment = mix([35, 26, 25], [83, 40, 18], ease(0.61, 0.85, t))
        pigment = mix(pigment, [167, 101, 33], ease(0.76, 1.11, shiny) * gather * ease(0.642, 0.836, t))
        pigment *= 1.0 + (0.124 * ripples + 0.053 * np.cos(2 * turns) * gather)[..., None]
        # A vertical opening in the upper sleeve shows the lining.
        braid = 0.22 + 0.033 * np.sin(a + side)
        inset = ease(0.056, 0.032, abs(t - braid)) * ease(0.08, 0.75, np.cos(a - 0.96))
        pigment = mix(pigment, [109, 65, 28], inset * 0.83)
        pigment = mix(pigment, [133, 88, 35], band * 0.9)
        part(
            "Manche • " + ("left" if side else "right"),
            *rings(points),
            "Brocart",
            pigment.reshape(-1, 3),
        )
        for j in [-2, -5, -9]:
            path = points[j] + unit(points[j] - line[j]) * 1.2
            path = np.concatenate((path, path[:1]))
            ring = swept(path, np.arange(6)[None, :] * TAU / 6, 2.27, 2.27, unit(line[j] - line[j - 1]))
            part("Poignet • soutache", *rings(ring), "Galon", [141, 89, 33])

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
        "Mona Lisa after Leonardo da Vinci. Sculptural interpretation in the round.",
    )


if __name__ == "__main__":
    assemble()
