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
            bpy.ops.mesh.primitive_uv_sphere_add(
                segments=16, ring_count=10, radius=0.5, location=loc
            )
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
    # The detail camera magnifies a crop with exactly the same centre
    # of projection. Blender's vertical sensor shift is in field heights.
    detail = cam.copy()
    detail.data = cam.data.copy()
    detail.name = "Study • eyes and smile"
    scene.collection.objects.link(detail)
    detail.data.lens = cam.data.lens * 0.943 / 0.453
    detail.data.shift_x = -0.018 / 0.453
    detail.data.shift_y = 0.203 / 0.453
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
    bounce.rotation_euler = (
        (Vector((0, 0, 1.2)) - bounce.location).to_track_quat("-Z", "Y").to_euler()
    )
    bounce.data.energy = 27.0
    bounce.data.shape = "DISK"
    bounce.data.size = 2.91
    bounce.data.color = (1.0, 0.941, 0.783)
    bpy.ops.object.light_add(type="AREA", location=(1.5, 1.69, 2.34))
    rim = bpy.context.object
    rim.name = "Reflected sky"
    rim.rotation_euler = (
        (Vector((0.0, 0.0, 1.13)) - rim.location).to_track_quat("-Z", "Y").to_euler()
    )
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
                v.camera = cam
                v.region_3d.view_perspective = "CAMERA"
                v.region_3d.view_camera_zoom = 12.0
                v.shading.light = "FLAT"
                v.shading.show_cavity = False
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
        grain.inputs["Scale"].default_value = 1270 if skin else 610
        grain.inputs["Detail"].default_value = 2.6
        grain.inputs["Roughness"].default_value = 0.51
        link(coords.outputs["Object"], grain.inputs["Vector"])
        flecks = nodes.new("ShaderNodeMath")
        flecks.name = "Glaze grain"
        flecks.operation = "MULTIPLY_ADD"
        flecks.location = (-570, -14)
        contrast = 0.804 if skin else 1.38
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


def studio_colour(ob):
    """Second, lit vertex channel for the Blender solid preview and soft bounce.

    It is made only after glTF export. Pigment remains the editable first
    channel. Sample the same broad window on the actual three-dimensional
    normal in the author's studio, including the gold along the part.
    """
    mesh = ob.data
    material = mesh.materials[0].name
    nv = len(mesh.vertices)
    p = np.empty(nv * 3, np.float32)
    mesh.vertices.foreach_get("co", p)
    pos = p.reshape(-1, 3)[:, [0, 2, 1]] * [1000, 1000, -1000]
    rgba = np.empty(nv * 4, np.float32)
    mesh.color_attributes["Pigment"].data.foreach_get("color", rgba)
    pigment = rgba.reshape(-1, 4)[:, :3].copy()
    values = np.empty(3 * len(mesh.loops), np.float32)
    index = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get("vertex_index", index)
    mesh.corner_normals.foreach_get("vector", values)
    normals = values.reshape(-1, 3)[:, [0, 2, 1]] * [1, 1, -1]
    n = unit(np.stack([np.bincount(index, weights=v, minlength=nv) for v in normals.T], 1))
    key = n @ unit(np.array([-0.69, 0.61, 0.75]))
    skylight = np.maximum(0.0, n @ unit(np.array([0.35, 0.67, -0.7])))
    fill = skylight[:, None]
    light = np.maximum(key[:, None], 0.0)
    x, h, _ = pos.T
    if material == "Carnation":
        window = n @ unit(np.array([-0.51, 0.51, 0.86]))
        glow = np.maximum(0.0, (window + 0.46) / 1.46)[:, None] ** 1.38
        high = pigment * ([0.48, 0.419, 0.353] + glow * [0.64, 0.653, 0.62] + fill * 0.19)
        fall = np.maximum(0.0, (key + 0.32) / 1.32)[:, None] ** 1.58
        low = pigment * ([0.284, 0.211, 0.079] + fall * [0.699, 0.798, 0.529] + fill * 0.16)
        chest = pigment * ([0.42, 0.36, 0.24] + fall * [0.81, 0.96, 0.87] + fill * 0.22)
        chest += np.maximum(0.08, n[:, 2:]) * [0.052, 0.054, 0.022]
        colour = mix(mix(low, chest, ease(848, 923, h)), high, ease(1026, 1114, h))
    elif material in {"Iris", "Sclera"}:
        colour = pigment * (0.77 + 0.385 * light)
    elif material == "Chevelure":
        edge = ease(-36, -93, x)
        chestnut = ease(0.02, 0.95, n @ unit(np.array([-0.96, 0.074, 0.27])))
        colour = pigment * (0.48 + 0.68 * light + 0.31 * fill) + [0.001, 0.0004, 0.0036]
        colour += chestnut[:, None] * [0.012, 0.003, 0.0014]
        colour *= [0.57, 0.51, 0.89] + edge[:, None] * [0.21, 0.17, 0.04]
        colour += 0.43 * edge[:, None] * [0.015, 0.002, 0.0039]
        for centre, width, amount in (
            ([-28, 1354, 111], [24, 21, 34], 1.0),
            ([-66, 1356, 90], [21, 20, 46], 0.72),
            ([-36, 1366, 105], [2, 21, 30], 0.54),
            ([-73, 1326, 77], [9, 24, 41], 0.58),
        ):
            spot = (pos - centre) / width
            colour += amount * np.exp(-0.5 * (spot * spot).sum(1))[:, None] * [0.194, 0.092, 0.011]
        for centre, width, amount in (
            ([62, 1082, 116], [15, 36, 32], 0.74),
            ([-81, 1097, 81], [15, 42, 32], 0.525),
        ):
            spot = (pos - centre) / width
            colour += amount * np.exp(-0.5 * (spot * spot).sum(1))[:, None] * [0.083, 0.042, 0.006]
    elif material == "Galon":
        colour = pigment * (0.44 + 0.79 * light)
    else:
        colour = pigment * (0.28 + 0.83 * light + 0.14 * fill)
        if material == "Noyer":
            colour *= 0.68
    colour += [0.005, 0.0027, 0.0047]
    preview = mesh.color_attributes.new(name="Studio", type="FLOAT_COLOR", domain="POINT")
    rgba.reshape(-1, 4)[:, :3] = np.clip(colour, 0, 1)
    preview.data.foreach_set("color", rgba)
    mesh.color_attributes.active_color = preview
    mesh.update()


def varnish(mat):
    """Fine longitudinal fissures in the translucent skin glaze, in object space."""
    nodes = mat.node_tree.nodes
    link = mat.node_tree.links.new
    seed = next(n for n in nodes if n.type == "TEX_COORD")
    grain = nodes["Glaze grain"]
    # Irregularities in a stretched cellular network disturb the long lines.
    warp = nodes.new("ShaderNodeTexNoise")
    warp.location = (-1100, -487)
    warp.inputs["Scale"].default_value = 123
    warp.inputs["Detail"].default_value = 2.32
    link(seed.outputs["Object"], warp.inputs["Vector"])
    offset = nodes.new("ShaderNodeVectorMath")
    offset.operation = "SCALE"
    offset.location = (-880, -595)
    offset.inputs["Scale"].default_value = 0.00173
    link(warp.outputs["Color"], offset.inputs[0])
    drift = nodes.new("ShaderNodeVectorMath")
    drift.operation = "ADD"
    drift.location = (-643, -557)
    link(seed.outputs["Object"], drift.inputs[0])
    link(offset.outputs[0], drift.inputs[1])
    stretch = nodes.new("ShaderNodeVectorMath")
    stretch.location = (-410, -555)
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (1, 0.24, 0.231)
    link(drift.outputs[0], stretch.inputs[0])
    flakes = nodes.new("ShaderNodeTexVoronoi")
    flakes.location = (-183, -547)
    flakes.feature = "DISTANCE_TO_EDGE"
    flakes.inputs["Scale"].default_value = 456
    flakes.inputs["Randomness"].default_value = 0.81
    link(stretch.outputs[0], flakes.inputs["Vector"])
    binder = nodes.new("ShaderNodeMapRange")
    binder.location = (19, -495)
    binder.inputs["From Max"].default_value = 0.038
    binder.inputs["To Min"].default_value = 0.464
    binder.inputs["To Max"].default_value = 1.038
    link(flakes.outputs["Distance"], binder.inputs[0])
    varnished = nodes.new("ShaderNodeMath")
    varnished.location = (228, -404)
    varnished.operation = "MULTIPLY"
    link(binder.outputs[0], varnished.inputs[0])
    link(grain.outputs[0], varnished.inputs[1])
    wash = next(n for n in nodes if n.type == "EMISSION")
    link(varnished.outputs[0], wash.inputs["Strength"])


def catchlight(mat):
    """A narrow reflection of the window on the curved iris."""
    nodes = mat.node_tree.nodes
    link = mat.node_tree.links.new
    eye = nodes.new("ShaderNodeTexCoord")
    eye.location = (-1140, -175)
    align = nodes.new("ShaderNodeVectorMath")
    align.operation = "DOT_PRODUCT"
    align.location = (-910, -178)
    align.inputs[1].default_value = unit(np.array([-0.317, -0.79, 0.557]))
    link(eye.outputs["Reflection"], align.inputs[0])
    spot = nodes.new("ShaderNodeMath")
    spot.operation = "POWER"
    spot.location = (-648, -181)
    spot.inputs[1].default_value = 280.0
    link(align.outputs["Value"], spot.inputs[0])
    light = nodes.new("ShaderNodeMath")
    light.operation = "MULTIPLY_ADD"
    light.location = (-427, -181)
    light.inputs[1].default_value = 1.84
    light.inputs[2].default_value = 0.935
    link(spot.outputs[0], light.inputs[0])
    wash = next(n for n in nodes if n.type == "EMISSION")
    link(light.outputs[0], wash.inputs["Strength"])


def studio_reflection():
    """A thin, lit glaze over the Principled material. The area lights are
    still active, and the fallback Workbench view shows the same pigments."""
    for obj in scene.objects:
        if obj.type == "MESH" and "Pigment" in obj.data.color_attributes:
            studio_colour(obj)
    for mat in PALETTE.values():
        if mat.name == "Voile":
            continue
        tree = mat.node_tree
        nodes, link = tree.nodes, tree.links.new
        base = nodes["Principled BSDF"]
        source = nodes.new("ShaderNodeVertexColor")
        source.layer_name = "Studio"
        source.location = (57, -112)
        wash = nodes.new("ShaderNodeEmission")
        wash.location = (295, -122)
        link(source.outputs["Color"], wash.inputs["Color"])
        if "Glaze grain" in nodes:
            link(nodes["Glaze grain"].outputs[0], wash.inputs["Strength"])
        mix = nodes.new("ShaderNodeMixShader")
        mix.location = (519, 136)
        strength = 0.84 if mat.name in {"Iris", "Sclera", "Chevelure"} else 0.65
        mix.inputs[0].default_value = strength
        link(base.outputs["BSDF"], mix.inputs[1])
        link(wash.outputs["Emission"], mix.inputs[2])
        output = nodes["Material Output"]
        output.location = (754, 113)
        link(mix.outputs[0], output.inputs["Surface"])


def save(label, model, description):
    studio()
    studio_finish()
    studio_reflection()
    varnish(PALETTE["Carnation"])
    catchlight(PALETTE["Iris"])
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
    if lower.overlap(surface("Manche • right")) or upper.overlap(surface("Manche • left")):
        raise ValueError("A hand breaks through the opposite sleeve")


def to_srgb(value):
    c = np.clip(value, 0.0, 1.0)
    return 255 * np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1.0 / 2.4) - 0.055)


def glaze_skin(p, colour, strokes):
    """Combine broad translucent washes in the same space as the sculpture.

    Centre and falloff are measured along three axes of the sitter in mm.
    The last three columns are signed changes to the underlying pigment.
    No lens, image coordinates or viewing direction enter this calculation.
    """
    correction = np.zeros_like(p)
    for stroke in strokes:
        center, sigma, shift = stroke.reshape(3, 3)
        d = (p - center) / sigma
        r2 = np.einsum("ij,ij->i", d, d)
        correction += np.exp(-0.5 * r2)[:, None] * shift
    return linear(to_srgb(colour) + correction)


def glaze_eyes(p, colour, iris):
    """Amber light reflected from the cheek and the shadow of the upper lid."""
    x, h, _ = p.T
    far = x < -30
    c = to_srgb(colour)
    if iris:
        wash = ease(np.where(far, 1280.5, 1279), np.where(far, 1274, 1271.5), h)
        edge = np.where(far, ease(-57, -62, x), ease(2, -4, x))
        c = (
            c * [0.61, 0.56, 0.51]
            + [30, 19, 9]
            + wash[:, None] * [8, 10, 1]
            + edge[:, None] * [28, 22, 7]
        )
        reflect = ease(np.where(far, 1281, 1279), np.where(far, 1275.2, 1273), h)
        side = np.where(far, ease(-55, -61, x), ease(5, -4, x))
        pupil = np.exp(
            -(((x - np.where(far, -56.4, 3.2)) / 1.72) ** 2)
            - ((h - np.where(far, 1279.6, 1278.1)) / 1.81) ** 2
        )
        reflected = np.exp(-(((h - np.where(far, 1278.1, 1277.1)) / 2.53) ** 2))
        c += reflect[:, None] * [7, 0, -3] + side[:, None] * [8, 6, 0] - pupil[:, None] * [10, 6, 2]
        c += reflected[:, None] * [6.5, 6.5, 3.5] + [0.4, 0, 1.2]
    else:
        side = np.where(far, ease(-49, -65, x), ease(11, -6, x))
        lower = ease(np.where(far, 1283, 1281), np.where(far, 1276, 1274), h)
        tint = np.where(far[:, None], [72, 66, 32], [101, 98, 40])
        c = (
            c * [0.21, 0.22, 0.14]
            + [60, 34, 14]
            + lower[:, None] * [24, 16, 6]
            + (side * (0.52 + 0.48 * lower))[:, None] * tint
        )
        light = ease(np.where(far, 1281.5, 1280.1), np.where(far, 1278, 1276.4), h)
        angle = np.where(far, ease(-54, -69, x), ease(10, -6, x))
        c += light[:, None] * [11, 10, 3] - (1 - angle)[:, None] * [2, 2, 0]
        c += [3, 0, 3] + np.where(far, 0, ease(1275, 1279, h) - 0.4)[:, None] * [10, 8, 4]
    return linear(c)


def pigment_regions():
    """Read once for the entire build. Each control is a 3D ellipsoid."""
    strokes = np.loadtxt(ROOT / "tools/glazes.csv", delimiter=",", ndmin=2)
    if (
        strokes.shape[1] != 10
        or not np.isfinite(strokes).all()
        or (strokes[:, 4:7] <= 0).any()
        or not np.isin(strokes[:, 0], [0, 1, 2]).all()
    ):
        raise ValueError("Invalid 3D pigment control")
    return {
        name: strokes[strokes[:, 0] == i, 1:]
        for i, name in enumerate(("Visage", "Main gauche", "Main droite"))
    }


def shade_study():
    """Bake short-range occlusion into the pigments with Blender's BVH."""
    if os.getenv("OUTRE_PREVIEW"):
        return
    regions = pigment_regions()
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
    hair = BVHTree.FromPolygons(
        [v.co for v in crown.vertices], [p.vertices[:] for p in crown.polygons]
    )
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
            if mesh.name.startswith("Main"):
                v *= 0.70
            if mesh.name.startswith(("Iris", "Sclère")):
                v *= 0.42
            if mesh.name.startswith("Lèvres"):
                v *= 0.24
            factors *= 1.0 - v[:, None] * absorption
        colors = mesh.color_attributes["Pigment"].data
        rgba = np.empty(nv * 4, np.float32)
        colors.foreach_get("color", rgba)
        if mesh.name.startswith("Visage"):
            factors = 1 - (1 - factors) * 0.49
        rgba.reshape(-1, 4)[:, :3] *= factors
        if mesh.name.startswith("Visage"):
            forehead = ease(1.253, 1.333, points[:, 2]) * ease(-0.046, -0.095, points[:, 1])
            brow = np.flatnonzero(forehead > 0)
            contact = np.array([hair.find_nearest(points[k])[3] for k in brow])
            soft_shadow = forehead[brow] * ease(0.019, 0.0, contact)
            rgba.reshape(-1, 4)[brow, :3] *= 1.0 - soft_shadow[:, None] * [0.36, 0.42, 0.45]
            # The broad window fills small creases. Soften the shading
            # normals along the facial surface while preserving silhouettes.
            smooth = normals.copy()
            for _ in range(20):
                avg = np.stack(
                    [np.bincount(ii, weights=c[jj], minlength=nv) / degree for c in smooth.T], 1
                )
                smooth = unit(0.32 * smooth + 0.68 * avg)
            detail = 0.11 + 0.095 * ease(1.236, 1.274, local) * ease(1.33, 1.285, local)
            # Retain a finer sculpted edge at the eye than at the chin.
            normal_field = unit(mix(smooth, normals, detail))
            mesh.normals_split_custom_set_from_vertices(normal_field.tolist())
        # Use metres in Blender and millimetres for the anatomical controls.
        millimetres = points[:, [0, 2, 1]] * [1000, 1000, -1000]
        colours = rgba.reshape(-1, 4)[:, :3]
        region = mesh.name.partition(" • ")[0]
        if region in regions:
            colours[:] = glaze_skin(millimetres, colours, regions[region])
        if mesh.name.startswith("Main"):
            # Keep the fingers round while retaining their separate silhouettes.
            soft = normals.copy()
            for _ in range(29):
                avg = np.stack(
                    [np.bincount(ii, weights=c[jj], minlength=nv) / degree for c in soft.T], 1
                )
                soft = unit(0.28 * soft + 0.72 * avg)
            mesh.normals_split_custom_set_from_vertices(unit(0.29 * normals + 0.71 * soft).tolist())
        if mesh.name.startswith(("Iris", "Sclère")):
            colours[:] = glaze_eyes(millimetres, colours, mesh.name.startswith("Iris"))
        colors.foreach_set("color", rgba)
        mesh.update()
