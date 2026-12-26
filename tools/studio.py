# SPDX-License-Identifier: GPL-3.0-or-later
#
# This OutreCadre Blender script is free software. You can redistribute
# and/or modify it under version 3 of the GNU General Public License as
# published by the Free Software Foundation, or any later version.
# It is distributed without any warranty, including implied warranties
# of merchantability and fitness for a particular purpose.
# See ../docs/licenses/GPL-3.0.txt or https://www.gnu.org/licenses/.

"""Shared Blender studio and carved seat. Geometry uses metres, Z up."""

import json
import math
import os
import struct
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
WORLD = ROOT / "public/world"
RELEASE = ROOT / "release"
RELEASE.mkdir(exist_ok=True)
PI = math.pi
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "OutreCadre • Studio"
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1
scene.render.engine = "CYCLES"
scene.cycles.samples = 32
scene.cycles.use_denoising = True
scene.view_settings.view_transform = "Standard"


def material(name, color):
    m = bpy.data.materials.new(name=name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    nt = m.node_tree
    base = nt.nodes.get("Principled BSDF")
    base.inputs["Base Color"].default_value = (*color, 1)
    return m


WOOD = material("Walnut", (0.12, 0.041, 0.016))
GOLD = material("Brass", (0.56, 0.29, 0.073))
GOLD.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.47


def seat():
    parts = []

    def object_at(kind, x, y, z, width, depth, height, mat):
        loc = (x, y, z)
        if kind == "box":
            bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
        elif kind == "post":
            bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.5, depth=1, location=loc)
        else:
            bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.5, location=loc)
        o = bpy.context.object
        o.scale = (width, depth, height)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        if kind == "box":
            bevel = o.modifiers.new(name="Hand rubbed edges", type="BEVEL")
            bevel.width = min(0.004, 0.32 * min(width, depth, height))
            bevel.segments = 2
            bpy.ops.object.modifier_apply(modifier=bevel.name)
        o.data.materials.append(mat)
        parts.append(o)

    object_at("box", 0, 0.02, 0.478, 0.545, 0.444, 0.041, WOOD)
    object_at("box", 0, 0.024, 0.45, 0.51, 0.4, 0.02, WOOD)
    for s in [-1, 1]:
        for d in [-0.134, 0.193]:
            x = 0.216 * s
            object_at("post", x, d, 0.227, 0.039, 0.039, 0.446, WOOD)
            for h, r, mat in [
                (0.026, 0.049, WOOD),
                (0.122, 0.046, WOOD),
                (0.38, 0.05, WOOD),
                (0.394, 0.049, GOLD),
            ]:
                object_at("post", x, d, h, r, r, 0.013, mat)
        object_at("post", s * 0.217, 0.197, 0.658, 0.034, 0.034, 0.346, WOOD)
        object_at("post", s * 0.217, 0.197, 0.822, 0.043, 0.043, 0.012, GOLD)
        object_at("knob", s * 0.217, 0.197, 0.85, 0.049, 0.049, 0.057, WOOD)
        object_at("box", s * 0.216, 0.03, 0.13, 0.025, 0.337, 0.028, WOOD)
    for h in [0.58, 0.744]:
        object_at("box", 0, 0.198, h, 0.45, 0.034, 0.054, WOOD)
        object_at("box", 0, 0.217, h, 0.423, 0.003, 0.004, GOLD)
    object_at("box", 0, 0.193, 0.153, 0.444, 0.029, 0.035, WOOD)
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    bpy.context.object.name = "Carved walnut chair"
    # Solid wood and brass use no maps. Removing the generated bevel UVs
    # also avoids sub-ULP chart differences across Blender worker threads.
    mesh = bpy.context.object.data
    mesh.name = "Chaise • walnut and brass"
    while mesh.uv_layers:
        mesh.uv_layers.remove(mesh.uv_layers[0])


def studio():
    bpy.ops.object.camera_add(location=(0, -1.63, 1.045), rotation=(PI / 2, 0, 0))
    cam = bpy.context.object
    cam.name = "Easel • 0.943 m field"
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 24.0
    cam.data.lens = 24.0 * 1.63 / 0.943
    scene.camera = cam
    scene.render.resolution_x = 960
    scene.render.resolution_y = 1431
    scene.render.resolution_percentage = 100
    bpy.ops.object.light_add(type="AREA", location=(-1.4, -2.2, 3.3), rotation=(0.72, 0, -0.42))
    light = bpy.context.object
    light.name = "Terrace light"
    light.data.energy = 104.0
    light.data.shape = "DISK"
    light.data.size = 3.65
    light.data.color = (1.0, 0.951, 0.851)
    # Diffuse light reflected from the stone on the shaded side of the face.
    bpy.ops.object.light_add(type="AREA", location=(1.1, -1.53, 1.17))
    bounce = bpy.context.object
    bounce.name = "Loggia fill"
    bounce.rotation_euler = (Vector((0, 0, 1.2)) - bounce.location).to_track_quat("-Z", "Y").to_euler()
    bounce.data.energy = 27.0
    bounce.data.shape = "DISK"
    bounce.data.size = 2.91
    bounce.data.color = (1.0, 0.941, 0.783)
    bpy.ops.object.light_add(type="AREA", location=(1.5, 1.69, 2.34))
    rim = bpy.context.object
    rim.name = "Reflected sky"
    rim.rotation_euler = (Vector((0.0, 0.0, 1.13)) - rim.location).to_track_quat("-Z", "Y").to_euler()
    rim.data.energy = 31.0
    rim.data.color = (0.73, 0.84, 1.0)
    rim.data.size = 2.4
    scene.world = bpy.data.worlds.new("Umbra")
    scene.world.color = (0.122, 0.102, 0.069)
    scene.cursor.location = (0, 0, 0.87)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                v = area.spaces.active
                v.region_3d.view_location = (0, -0.055, 1.024)
                v.region_3d.view_distance = 2.53
                v.region_3d.view_rotation = (math.cos(PI / 4), math.sin(PI / 4), 0, 0)
                v.shading.color_type = "VERTEX"
                v.shading.light = "STUDIO"
                v.shading.show_cavity = True
                v.shading.cavity_type = "WORLD"
                v.shading.show_specular_highlight = False
                v.overlay.show_overlays = False


def order_chair_triangles(path):
    # Blender's parallel bevel operation assigns the same triangles in a
    # variable order. Sort opaque seat primitives without changing winding.
    data = bytearray(path.read_bytes())
    end = 20 + struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:end])
    for mesh in doc["meshes"]:
        for primitive in mesh["primitives"]:
            name = doc["materials"][primitive["material"]]["name"]
            if name not in ("Walnut", "Brass"):
                continue
            a = doc["accessors"][primitive["indices"]]
            view = doc["bufferViews"][a["bufferView"]]
            assert primitive.get("mode", 4) == 4 and a["count"] % 3 == 0
            fmt = {5123: "<HHH", 5125: "<III"}[a["componentType"]]
            start = end + 8 + view.get("byteOffset", 0) + a.get("byteOffset", 0)
            stop = start + (a["count"] // 3) * struct.calcsize(fmt)
            faces = sorted(struct.iter_unpack(fmt, data[start:stop]))
            data[start:stop] = b"".join(struct.pack(fmt, *face) for face in faces)
    path.write_bytes(data)


def export(stem):
    bpy.ops.export_scene.gltf(
        filepath=str(WORLD / (stem + ".glb")),
        export_format="GLB",
        export_animations=False,
        export_skins=False,
        export_morph=False,
        export_morph_normal=False,
        export_materials="EXPORT",
        export_image_format="NONE",
        export_normals=True,
        export_texcoords=False,
        export_yup=True,
        export_attributes=True,
        export_vertex_color="ACTIVE",
        export_all_vertex_colors=False,
    )
    order_chair_triangles(WORLD / (stem + ".glb"))


def studio_finish():
    """Recreate the viewer's fine three-dimensional grain for Cycles."""
    for mat in PALETTE.values():
        if mat.name in {"Iris", "Sclera", "Cils", "Voile"}:
            continue
        tree = mat.node_tree
        skin = mat.name == "Carnation"
        hair = mat.name == "Chevelure"
        nodes, link = tree.nodes, tree.links.new
        base = nodes["Principled BSDF"]
        source = next(n for n in nodes if n.type == "VERTEX_COLOR")
        source.location = (-830, 250)
        coords = nodes.new("ShaderNodeTexCoord")
        coords.location = (-1110, -10)
        grain = nodes.new("ShaderNodeTexNoise")
        grain.location = (-840, -35)
        grain.inputs["Scale"].default_value = 1025 if skin else 655
        grain.inputs["Detail"].default_value = 2.6
        grain.inputs["Roughness"].default_value = 0.51
        link(coords.outputs["Object"], grain.inputs["Vector"])
        flecks = nodes.new("ShaderNodeMath")
        flecks.operation = "MULTIPLY_ADD"
        flecks.location = (-570, -14)
        contrast = 0.56 if skin else 1.26
        flecks.inputs[1].default_value = contrast
        flecks.inputs[2].default_value = 1.0 - 0.5 * contrast
        link(grain.outputs["Fac"], flecks.inputs[0])
        variation = nodes.new("ShaderNodeMixRGB")
        variation.blend_type = "MULTIPLY"
        variation.inputs[0].default_value = 1.0
        variation.location = (-322, 230)
        link(source.outputs["Color"], variation.inputs[1])
        link(flecks.outputs[0], variation.inputs[2])
        link(variation.outputs[0], base.inputs["Base Color"])
        link(variation.outputs[0], base.inputs["Emission Color"])
        bump = nodes.new("ShaderNodeBump")
        bump.location = (-331, -121)
        bump.inputs["Strength"].default_value = 0.15 if skin else 0.35
        bump.inputs["Distance"].default_value = 0.00015 if skin else 0.00029
        link(grain.outputs["Fac"], bump.inputs["Height"])
        link(bump.outputs["Normal"], base.inputs["Normal"])
        if hair:
            # Fine reflections travel along each lock using its cross-section.
            attr = nodes.new("ShaderNodeAttribute")
            attr.attribute_name = "_fibre"
            attr.location = (-1110, -530)
            wave = nodes.new("ShaderNodeMath")
            wave.operation = "MULTIPLY"
            wave.inputs[1].default_value = 2.28
            wave.location = (-836, -525)
            link(attr.outputs["Fac"], wave.inputs[0])
            sine = nodes.new("ShaderNodeMath")
            sine.operation = "SINE"
            sine.location = (-613, -509)
            link(wave.outputs[0], sine.inputs[0])
            flow = nodes.new("ShaderNodeMath")
            flow.operation = "MULTIPLY_ADD"
            flow.inputs[1].default_value = 0.46
            flow.location = (-376, -524)
            link(sine.outputs[0], flow.inputs[0])
            link(flecks.outputs[0], flow.inputs[2])
            link(flow.outputs[0], variation.inputs[2])


def save(label, model, description):
    studio()
    studio_finish()
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = model
    scene.name = "OutreCadre • " + label
    scene["Description"] = description
    bpy.context.preferences.filepaths.save_version = 0
    # The solid vertex-colour viewport cannot show transparency.
    # Leave the thin veil visible in Cycles and in the exported scene.
    for obj in scene.objects:
        if obj.name.startswith("Voile"):
            obj.hide_set(True)
    if bpy.data.images:
        raise ValueError("The sculpture must be independent of image files")
    bpy.ops.wm.save_as_mainfile(filepath=str(RELEASE / (label + ".blend")), compress=True)
    print(
        label,
        sum(len(obj.data.vertices) for obj in scene.objects if obj.type == "MESH"),
        "mesh vertices",
    )


# Sculpt in a metric coordinate frame parallel to the panel. One unit is
# one pixel in the study at the centre of the chair. +Z faces the
# painter, +Y runs down the panel, +X is to the painter's right.

K = 0.943 / 1431
D = 1.63 / K
O = np.array([480.0, 715.5])
PALETTE = {}


def ease(start, stop, values):
    t = np.clip((np.asarray(values) - start) / (stop - start), 0, 1)
    return t * t * (3 - 2 * t)


def curve(table, x, monotone=True):
    # Piecewise cubic Hermite interpolation with slope limiting for profiles.
    data = np.array(table, dtype=float)
    knots, values = data[:, 0], data[:, 1:]
    width = np.diff(knots)[:, None]
    grad = np.diff(values, axis=0) / width
    slopes = np.vstack([grad[0], (grad[:-1] + grad[1:]) * 0.5, grad[-1]])
    if monotone:
        a, b = grad[:-1], grad[1:]
        slopes[1:-1] = np.where(a * b > 0, 2 * a * b / np.where(a + b == 0, 1, a + b), 0)
    v = np.clip(x, knots[0], knots[-1])
    i = np.clip(np.searchsorted(knots, v, side="right") - 1, 0, len(knots) - 2)
    t = (v - knots[i])[..., None] / width[i]
    f = t * t * (3 - 2 * t)
    return (
        (1 - f) * values[i]
        + f * values[i + 1]
        + width[i] * t * (1 - t) * ((1 - t) * slopes[i] - t * slopes[i + 1])
    )


def project(p):
    return O + (p[..., :2] - O) / (1 - p[..., 2:] / D)


def lift(u, v, d):
    k = 1 - np.asarray(d) / D
    return np.stack(np.broadcast_arrays(480 + (u - 480) * k, 715.5 + (v - 715.5) * k, d), -1)


def blender_xyz(p):
    return np.stack(((p[..., 0] - 480) * K, -p[..., 2] * K, 1.045 - (p[..., 1] - 715.5) * K), -1)


def unit(v):
    return v / np.maximum(1e-9, np.linalg.norm(v, axis=-1, keepdims=True))


def tint(rgb, power):
    return np.asarray(rgb) * np.asarray(power)[..., None]


def linear(rgb):
    c = np.clip(np.asarray(rgb, dtype=float) / 255.0, 0, 1)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def paint(name):
    """A vertex-pigment material. No UVs, image maps or projection shaders."""
    if name in PALETTE:
        return PALETTE[name]
    m = bpy.data.materials.new(name=name)
    PALETTE[name] = m
    m.use_nodes = True
    tree = m.node_tree
    base = tree.nodes.get("Principled BSDF")
    col = tree.nodes.new("ShaderNodeVertexColor")
    col.layer_name = "Pigment"
    col.location = (-510, 240)
    tree.links.new(col.outputs["Color"], base.inputs["Base Color"])
    tree.links.new(col.outputs["Color"], base.inputs["Emission Color"])
    base.inputs["Emission Strength"].default_value = 0.14
    eye = name in ("Iris", "Sclera")
    base.inputs["Roughness"].default_value = 0.265 if eye else 0.71
    base.inputs["Specular IOR Level"].default_value = 0.08 if eye else 0.054
    if name == "Voile":
        base.inputs["Alpha"].default_value = 0.245
        m.surface_render_method = "DITHERED"
    if name == "Carnation":
        base.inputs["Subsurface Weight"].default_value = 0.16
        base.inputs["Subsurface Scale"].default_value = 0.0018
    return m


def mix(c, shade, amount):
    f = np.clip(amount, 0, 1)[..., None]
    return (1 - f) * np.asarray(c) + f * np.asarray(shade)


def rings(points, cap=True):
    n, k = points.shape[:2]
    ids = np.arange(n * k).reshape(n, k)
    shift = np.roll(ids, -1, axis=1)
    fs = np.stack([ids[:-1], ids[1:], shift[1:], shift[:-1]], axis=-1).reshape(-1, 4).tolist()
    if cap:
        fs += [ids[0].tolist(), ids[-1, ::-1].tolist()]
    return points.reshape(-1, 3), fs


def refine(points, faces, levels):
    # Use Blender's Catmull-Clark subdivision on the neutral cage first.
    # Fit the anatomical landmarks on the resulting limit surface.
    m = bpy.data.meshes.new("Cage")
    m.from_pydata(points.tolist(), [], faces)
    temp = bpy.data.objects.new("Cage", m)
    scene.collection.objects.link(temp)
    sub = temp.modifiers.new("Limit surface", "SUBSURF")
    sub.levels = levels
    graph = bpy.context.evaluated_depsgraph_get()
    eval_obj = temp.evaluated_get(graph)
    res = eval_obj.data
    p = np.array([v.co[:] for v in res.vertices])
    f = [poly.vertices[:] for poly in res.polygons]
    bpy.data.objects.remove(temp, do_unlink=True)
    bpy.data.meshes.remove(m)
    return p, f


def part(name, points, faces, material_name, finish):
    # bpy registers bmesh when it initialises the Blender runtime.
    import bmesh

    p = np.asarray(points, dtype=float).reshape(-1, 3)
    if not np.isfinite(p).all():
        raise ValueError("Invalid coordinates on " + name)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(blender_xyz(p).tolist(), [], faces)
    mesh.update()
    if mesh.validate():
        raise ValueError("Invalid mesh " + name)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    pc = np.array([v.co[:] for v in mesh.vertices])
    if np.max(np.abs(pc - blender_xyz(p))) > 1e-6:
        raise ValueError("Vertex order changed")
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    mesh.materials.append(paint(material_name))
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), bool))
    normals = np.array([v.normal[:] for v in mesh.vertices])[:, [0, 2, 1]] * np.array([1, -1, -1])
    pigments = finish(p, normals) if callable(finish) else finish
    tones = np.broadcast_to(linear(pigments), (len(p), 3)).copy()
    if not np.isfinite(tones).all():
        raise ValueError("Bad pigment on " + name)
    colours = mesh.color_attributes.new(name="Pigment", type="FLOAT_COLOR", domain="POINT")
    colours.data.foreach_set("color", np.column_stack((tones, np.ones(len(p)))).astype("f").ravel())
    mesh.color_attributes.active_color = colours
    mesh.update()
    return obj


def verify_hands():
    """Test the triangulated surfaces, including the webs between fingers."""

    def surface(prefix):
        mesh = next(o.data for o in scene.objects if o.name.startswith(prefix))
        mesh.calc_loop_triangles()
        faces = [tuple(t.vertices) for t in mesh.loop_triangles]
        tree = BVHTree.FromPolygons([v.co for v in mesh.vertices], faces, all_triangles=True)
        if prefix.startswith("Main"):
            for i, j in tree.overlap(tree):
                if i < j and set(faces[i]).isdisjoint(faces[j]):
                    raise ValueError(f"{prefix}: intersecting faces {i} and {j}")
        return tree

    lower, upper, armrest = map(surface, ["Main gauche", "Main droite", "Accoudoir"])
    if lower.overlap(upper) or lower.overlap(armrest) or upper.overlap(armrest):
        raise ValueError("Interference between hands and armrest")


def shade_study():
    """Bake short-range occlusion into the pigments with Blender's BVH."""
    if os.getenv("OUTRE_PREVIEW"):
        return
    scene.view_layers[0].update()
    verts = []
    polys = []
    objects = []
    total = 0
    for ob in list(scene.objects):
        if ob.type != "MESH" or ob.name.startswith("Voile"):
            continue
        mesh = ob.data
        points = np.array([tuple(ob.matrix_world @ v.co) for v in mesh.vertices])
        verts.append(points)
        mesh.calc_loop_triangles()
        tri = np.empty(len(mesh.loop_triangles) * 3, np.int32)
        mesh.loop_triangles.foreach_get("vertices", tri)
        polys.append(total + tri.reshape(-1, 3))
        total += len(points)
        if "Pigment" in mesh.color_attributes:
            objects.append((mesh, points))
    tree = BVHTree.FromPolygons(
        np.vstack(verts).tolist(), np.vstack(polys).tolist(), all_triangles=True
    )
    # A golden-angle distribution over the sphere and a second disc of
    # samples on the broad window to the sitter's right.
    key = unit(np.array([-0.67, -0.70, 0.64]))
    axis = unit(np.cross(key, [0, 0, 1]))
    up = np.cross(axis, key)

    def samples(direct):
        count = 14 if direct else 38
        for i in range(count):
            a = 2.39996323 * i
            u = (i + 0.5) / count
            if direct:
                vec = key + np.sqrt(u) * 0.69 * (np.cos(a) * axis + np.sin(a) * up)
            else:
                vec = np.array(
                    [
                        np.cos(a) * np.sqrt(4 * u * (1 - u)),
                        np.sin(a) * np.sqrt(4 * u * (1 - u)),
                        2 * u - 1,
                    ]
                )
            yield tuple(unit(vec))

    # The fine fringe casts a soft, irregular contact shadow on the brow.
    crown = next(obj.data for obj in scene.objects if obj.name.startswith("Coiffure"))
    hair = BVHTree.FromPolygons([v.co for v in crown.vertices], [p.vertices[:] for p in crown.polygons])
    for mesh, points in objects:
        nv = len(points)
        normals = np.empty(nv * 3, np.float32)
        mesh.vertices.foreach_get("normal", normals)
        normals = normals.reshape(-1, 3)
        starts = (points + 0.00026 * normals).tolist()
        # Filter visibility along the surface, never across empty space
        # between neighbouring fingers or the gap between the lips.
        edges = np.empty(len(mesh.edges) * 2, np.int32)
        mesh.edges.foreach_get("vertices", edges)
        ii = edges
        jj = edges.reshape(-1, 2)[:, ::-1].ravel()
        degree = np.maximum(np.bincount(ii, minlength=nv), 1)
        factors = np.ones((nv, 3))
        for direct in (False, True):
            block = np.zeros(nv)
            weight = np.zeros(nv)
            for d in samples(direct):
                cos = np.maximum(0, np.sum(normals * d, 1))
                use = np.flatnonzero(cos > 0.04)
                limit = 0.36 if direct else 0.095
                hits = np.fromiter(
                    (tree.ray_cast(starts[i], d, limit)[3] or limit for i in use), float, len(use)
                )
                block[use] += cos[use] * (1.0 - hits / limit) ** (0.65 if direct else 1.3)
                weight += cos
            v = block / np.maximum(0.22, weight)
            for _ in range(4):
                v = 0.43 * v + 0.57 * np.bincount(ii, weights=v[jj], minlength=nv) / degree
            absorption = [0.73, 0.81, 0.87] if direct else [0.88, 0.93, 0.95]
            # Scatter light through warm skin at the lips and the eyelids.
            if mesh.name.startswith("Visage"):
                local = points[:, 2]
                patch = ease(1.167, 1.21, local) * ease(1.253, 1.221, local)
                v *= 1.0 - 0.77 * patch
                lids = ease(1.241, 1.279, local) * ease(1.333, 1.30, local)
                v *= 1.0 - 0.61 * lids
            if mesh.name.startswith(("Iris", "Sclère")):
                v *= 0.42
            if mesh.name.startswith("Lèvres"):
                v *= 0.24
            factors *= 1.0 - v[:, None] * absorption
        colors = mesh.color_attributes["Pigment"].data
        rgba = np.empty(nv * 4, np.float32)
        colors.foreach_get("color", rgba)
        rgba.reshape(-1, 4)[:, :3] *= factors
        if mesh.name.startswith("Visage"):
            forehead = ease(1.253, 1.333, points[:, 2]) * ease(-0.046, -0.095, points[:, 1])
            brow = np.flatnonzero(forehead > 0)
            contact = np.array([hair.find_nearest(points[k])[3] for k in brow])
            soft_shadow = forehead[brow] * ease(0.019, 0.0, contact)
            rgba.reshape(-1, 4)[brow, :3] *= 1.0 - soft_shadow[:, None] * [0.58, 0.68, 0.72]
            # The broad window fills small creases. Soften the shading
            # normals along the facial surface while preserving silhouettes.
            smooth = normals.copy()
            for _ in range(20):
                avg = np.stack(
                    [np.bincount(ii, weights=c[jj], minlength=nv) / degree for c in smooth.T], 1
                )
                smooth = unit(0.32 * smooth + 0.68 * avg)
            detail = 0.092 + 0.187 * ease(1.236, 1.274, local) * ease(1.33, 1.285, local)
            # Retain a finer sculpted edge at the eye than at the chin.
            normal_field = unit(mix(smooth, normals, detail))
            mesh.normals_split_custom_set_from_vertices(normal_field.tolist())
        colors.foreach_set("color", rgba)
        mesh.update()
