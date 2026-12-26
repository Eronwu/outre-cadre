# SPDX-License-Identifier: GPL-3.0-or-later
#
# This OutreCadre Blender script is free software. You can redistribute
# and/or modify it under version 3 of the GNU General Public License as
# published by the Free Software Foundation, or any later version.
# It is distributed without any warranty, including implied warranties
# of merchantability and fitness for a particular purpose.
# See ../docs/licenses/GPL-3.0.txt or https://www.gnu.org/licenses/.

"""Shared Blender studio and carved seat. Geometry uses metres, Z up."""
from pathlib import Path
import math
import json
import struct
import bpy

ROOT = Path(__file__).resolve().parents[1]
WORLD = ROOT / "public/world"
RELEASE = ROOT / "release"
RELEASE.mkdir(exist_ok=True)
PI = math.pi
sin, cos = math.sin, math.cos
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "OutreCadre • Studio"
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1
scene.render.fps = 24
scene.frame_start = 1
scene.frame_end = 481
scene.view_settings.view_transform = 'Standard'


def material(name, color, image=None):
    m = bpy.data.materials.new(name=name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    nt = m.node_tree
    base = nt.nodes.get('Principled BSDF')
    base.inputs['Base Color'].default_value = (*color, 1)
    if image:
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.image = bpy.data.images.load(str(WORLD/image), check_existing=True)
        tex.image.alpha_mode = 'NONE'
        tex.location = (-540, 130)
        nt.links.new(tex.outputs['Color'], base.inputs['Base Color'])
        # Preserve the painterly modelling in the studio preview.
        nt.links.new(tex.outputs['Color'], base.inputs['Emission Color'])
        base.inputs['Emission Strength'].default_value = .86
        base.inputs['Roughness'].default_value = 1.
    return m


WOOD = material("Walnut", (.12, .041, .016))
GOLD = material("Brass", (.56, .29, .073))
GOLD.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = .47


def smooth(a, b, val):
    t = max(0, min(1, (val-a)/(b-a)))
    return t*t*(3-2*t)


def seat():
    parts = []
    def object_at(kind,x,y,z,width,depth,height,mat):
        loc = (x,y,z)
        if kind=='box':
            bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
        elif kind=='post':
            bpy.ops.mesh.primitive_cylinder_add(vertices=18,radius=.5,depth=1,location=loc)
        else:
            bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=10,radius=.5,location=loc)
        o = bpy.context.object
        o.scale = (width,depth,height)
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        if kind=='box':
            bevel = o.modifiers.new(name='Hand rubbed edges',type='BEVEL')
            bevel.width = .004
            bevel.segments = 2
            bpy.ops.object.modifier_apply(modifier=bevel.name)
        o.data.materials.append(mat)
        parts.append(o)
    object_at('box',0,.02,.478,.545,.444,.041,WOOD)
    object_at('box',0,.024,.45,.51,.4,.02,WOOD)
    for s in [-1,1]:
        for d in [-.134,.193]:
            x = .216*s
            object_at('post',x,d,.227,.039,.039,.446,WOOD)
            for h,r,mat in [(.026,.049,WOOD),(.122,.046,WOOD),(.38,.05,WOOD),(.394,.049,GOLD)]:
                object_at('post',x,d,h,r,r,.013,mat)
        object_at('post',s*.217,.197,.658,.034,.034,.346,WOOD)
        object_at('post',s*.217,.197,.822,.043,.043,.012,GOLD)
        object_at('knob',s*.217,.197,.85,.049,.049,.057,WOOD)
        object_at('box',s*.216,.03,.13,.025,.337,.028,WOOD)
    for h in [.58,.744]:
        object_at('box',0,.198,h,.45,.034,.054,WOOD)
        object_at('box',0,.217,h,.423,.003,.004,GOLD)
    object_at('box',0,.193,.153,.444,.029,.035,WOOD)
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    bpy.context.object.name='Carved walnut chair'
    # Solid wood and brass use no maps. Removing the generated bevel UVs
    # also avoids sub-ULP chart differences across Blender worker threads.
    mesh = bpy.context.object.data
    while mesh.uv_layers:
        mesh.uv_layers.remove(mesh.uv_layers[0])


def studio():
    bpy.ops.object.camera_add(location=(0,-1.63,1.045),rotation=(PI/2,0,0))
    cam = bpy.context.object
    cam.name = 'Easel • 0.943 m field'
    cam.data.sensor_fit = 'VERTICAL'
    cam.data.sensor_height = 24.
    cam.data.lens = 24.*1.63/.943
    scene.camera = cam
    scene.render.resolution_x = 960
    scene.render.resolution_y = 1431
    scene.render.resolution_percentage = 100
    bpy.ops.object.light_add(type='AREA',location=(-1.4,-2.2,3.3),rotation=(.72,0,-.42))
    light = bpy.context.object
    light.name='Terrace light'
    light.data.energy=13.
    light.data.shape='DISK'
    light.data.size=3.
    scene.world = bpy.data.worlds.new('Umbra')
    scene.world.color = (.058,.035,.014)
    scene.cursor.location = (0,0,.87)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                v = area.spaces.active
                v.region_3d.view_location = (0,0,.76)
                v.region_3d.view_distance = 2.2
                v.region_3d.view_rotation = (math.cos(PI/4),math.sin(PI/4),0,0)
                v.shading.color_type = 'TEXTURE'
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
            if name not in ("Walnut","Brass"):
                continue
            a = doc["accessors"][primitive["indices"]]
            view = doc["bufferViews"][a["bufferView"]]
            assert primitive.get("mode",4)==4 and a["count"]%3==0
            fmt = {5123:"<HHH",5125:"<III"}[a["componentType"]]
            start = end + 8 + view.get("byteOffset",0) + a.get("byteOffset",0)
            stop = start + (a["count"]//3)*struct.calcsize(fmt)
            faces = sorted(struct.iter_unpack(fmt,data[start:stop]))
            data[start:stop] = b"".join(struct.pack(fmt,*face) for face in faces)
    path.write_bytes(data)


def export(stem, rigged=False):
    bpy.ops.export_scene.gltf(
        filepath=str(WORLD/(stem+'.glb')), export_format='GLB',
        export_animations=False, export_skins=rigged, export_morph=rigged,
        export_morph_normal=False, export_try_sparse_sk=True,
        export_materials='EXPORT', export_image_format='NONE',
        export_normals=True, export_texcoords=True, export_yup=True,
    )
    order_chair_triangles(WORLD/(stem+'.glb'))


def save(label, model, description):
    studio()
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = model
    scene.name = 'OutreCadre • '+label
    scene['Description'] = description
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.file.pack_all()
    for img in bpy.data.images:
        if img.packed_file:
            img.filepath_raw = '//textures/' + Path(img.filepath).name
    bpy.ops.wm.save_as_mainfile(filepath=str(RELEASE/(label+'.blend')),compress=True)
    print(label, len(model.data.vertices),'vertices, height',model.dimensions.z)


def finish_mesh(name, vtx, params, edges, ys, nf, nb, materials):
    top_rows = len(edges)
    count = nf+nb
    faces, polygon_uv, slots = [], [], []
    # Continuous velvet drapery. Model seated knees under the cloth, then
    # let each pleat widen and fall under gravity toward the floor.
    for row in range(1,24):
        u = row/23
        for j in range(count):
            a = PI*j/nf if j <= nf else PI+PI*(j-nf)/nb
            x,dep,h = vtx[(top_rows-1)*count+j]
            wave = (.013*sin(18*a + .78*u) + .006*cos(29*a-1.2*u)) * (1-.65*abs(cos(a)))
            knee = smooth(0,.35,u)
            flared = .249 + .041*knee+.044*u+wave
            side = -flared*cos(a)
            front = .515+.073*knee+.027*u + wave + .018*cos(5*a)
            behind = -.094+.12*knee
            depth = .5*(front+behind) + .5*(front-behind)*sin(a)
            mix = smooth(0,.28,u)
            vertical = (h-.017)*(1-u) + .017+.006*u*sin(13*a)
            vtx.append((x+(side-x)*mix, dep+(-depth-dep)*mix, vertical))
            params.append((0,1600,0))

    def uv(row,j,slot):
        if slot == 2:
            return (.06+.88*j/count, .269 - .257*(row-top_rows+1)/23)
        lower,upper,by,bl,bh = edges[row]
        if slot == 0:
            return ((lower+(upper-lower)*(.5-.5*cos(PI*j/nf)))/1024,1-ys[row]/1536)
        return ((bl+(bh-bl)*(.5-.5*cos(PI*(j-nf)/nb)))/1024,1-by/1536)

    for row in range(len(vtx)//count-1):
        for j in range(count):
            slot = 2 if row >= top_rows-1 else (0 if j < nf else 1)
            corners = [(row,j),(row+1,j),(row+1,j+1),(row,j+1)]
            faces.append([r*count+col%count for r,col in corners])
            slots.append(slot)
            polygon_uv.append([uv(r,col,slot) for r,col in corners])
    faces.extend([tuple(range(count)), tuple(reversed(range(len(vtx)-count,len(vtx))))])
    slots.extend([1,2])
    polygon_uv.extend([[(.5,.954)]*count,[(.5,.085)]*count])
    mesh = bpy.data.meshes.new('Seated figure')
    mesh.from_pydata(vtx,[],faces)
    mesh.update()
    obj = bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(obj)
    for mat in materials:
        mesh.materials.append(mat)
    mapping = mesh.uv_layers.new(name="Paint")
    for p,s,coords in zip(mesh.polygons,slots,polygon_uv):
        p.material_index = s
        p.use_smooth = True
        for j,coord in zip(p.loop_indices,coords):
            mapping.data[j].uv = coord

    return obj
